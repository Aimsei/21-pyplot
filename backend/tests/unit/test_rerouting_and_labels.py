"""Tests unitaires des fonctions pures de rerouting, libellés et mode Focus."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config_runtime import RuntimeConfig
from app.core.errors import AppError, ForbiddenError
from app.modules.auth_acl.schemas import AuthenticatedUser
from app.modules.initiatives.services import _status_label
from app.modules.questions_rerouting import services as q_services
from app.modules.questions_rerouting.models import Question, QuestionVote
from app.modules.questions_rerouting.services import (
    compute_rerouting_adjustments,
    format_validity_label,
    vote_question,
)
from app.modules.search_matching.services import _acronym_boost
from app.modules.shield_fairness.services import validate_focus_window


def test_rerouting_adjustments_positive_bonus(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.9, ref, "resolved", [uuid.uuid4()])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert ref in out
    bonus, reasons = out[ref]
    assert bonus > 0
    assert reasons


def test_rerouting_adjustments_penalty_for_redirector(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    redirector = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.8, ref, "resolved", [redirector])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert redirector in out
    penalty, _ = out[redirector]
    assert penalty < 0


def test_rerouting_adjustments_below_threshold_ignored(runtime_config_dev: RuntimeConfig) -> None:
    ref = uuid.uuid4()
    inputs = [(uuid.uuid4(), 0.1, ref, "resolved", [])]
    out = compute_rerouting_adjustments(runtime_config_dev, inputs)
    assert out == {}


def test_format_validity_label_cases() -> None:
    now = datetime.now(UTC)
    assert (
        format_validity_label(is_temporary=False, is_expired=False, expires_at=None, now=now)
        == "Référence figée"
    )
    assert (
        format_validity_label(is_temporary=True, is_expired=True, expires_at=None, now=now)
        == "Temporaire (expirée)"
    )
    future = now + timedelta(days=10)
    label = format_validity_label(is_temporary=True, is_expired=False, expires_at=future, now=now)
    assert "valide jusqu'au" in label
    assert (
        format_validity_label(is_temporary=True, is_expired=False, expires_at=None, now=now)
        == "Temporaire"
    )


def test_acronym_boost_exact_synonym() -> None:
    score = _acronym_boost({"ml-kem"}, ["ML-KEM", "Kyber"], "Cryptographie post-quantique")
    assert score == 0.92


def test_acronym_boost_no_overlap() -> None:
    assert _acronym_boost({"zzzz"}, ["ML-KEM"], "Cryptographie") == 0.0


def test_status_label(runtime_config_dev: RuntimeConfig) -> None:
    assert _status_label(runtime_config_dev, "idea") == "Idée"
    assert _status_label(runtime_config_dev, "unknown_status") == "unknown_status"


def test_validate_focus_window_boundaries(runtime_config_dev: RuntimeConfig) -> None:
    now = datetime.now(UTC)
    assert (
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="open",
            focus_until=None,
            now=now,
        )
        is None
    )
    default_end = validate_focus_window(
        runtime_config_dev,
        role="intern",
        availability_status="focus",
        focus_until=None,
        now=now,
    )
    assert default_end is not None
    assert default_end > now
    assert (default_end - now).days <= 3

    with pytest.raises(AppError):
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="focus",
            focus_until=now - timedelta(days=1),
            now=now,
        )

    with pytest.raises(AppError):
        validate_focus_window(
            runtime_config_dev,
            role="expert",
            availability_status="focus",
            focus_until=now + timedelta(days=365),
            now=now,
        )

    ok = validate_focus_window(
        runtime_config_dev,
        role="expert",
        availability_status="focus",
        focus_until=now + timedelta(days=5),
        now=now,
    )
    assert ok is not None
    assert (ok - now).days == 5


async def test_vote_question_rejects_self_vote_and_toggles_repeat_vote(
    runtime_config_dev: RuntimeConfig,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    qid = uuid.uuid4()
    author_id = uuid.uuid4()
    voter_id = uuid.uuid4()
    dept_id = uuid.uuid4()
    question = Question(
        id=qid,
        author_id=author_id,
        question_text="Comment configurer un certificat ?",
        visibility="public",
        allowed_group_ids=[],
        usefulness_score=0,
    )
    votes: dict[tuple[uuid.UUID, uuid.UUID], QuestionVote] = {}

    class _FakeSession:
        async def get(self, model: type[object], pk: object) -> object | None:
            if model is Question:
                return question if pk == qid else None
            if model is QuestionVote and isinstance(pk, tuple):
                return votes.get(pk)
            return None

        def add(self, obj: object) -> None:
            if isinstance(obj, QuestionVote):
                votes[(obj.question_id, obj.user_id)] = obj

        async def delete(self, obj: object) -> None:
            if isinstance(obj, QuestionVote):
                votes.pop((obj.question_id, obj.user_id), None)

        async def commit(self) -> None:
            return None

    async def _fake_detail(
        _session: object,
        _rcfg: RuntimeConfig,
        user: AuthenticatedUser,
        _qid: uuid.UUID,
    ) -> dict[str, object]:
        v = votes.get((qid, user.id))
        return {
            "score": question.usefulness_score,
            "my_vote": v.is_useful if v is not None else None,
        }

    monkeypatch.setattr(q_services, "get_question_detail", _fake_detail)

    def _make_user(uid: uuid.UUID) -> AuthenticatedUser:
        return AuthenticatedUser(
            id=uid,
            email="u@demo.local",
            full_name="Test",
            role="employee",
            hierarchy_level=2,
            department_id=dept_id,
            department_name="Dept",
            job_title=None,
            group_ids=[],
            group_codes=[],
            is_manager_or_admin=False,
            is_admin=False,
        )

    fake_db = _FakeSession()

    # L'auteur ne peut pas voter sur sa propre question
    with pytest.raises(ForbiddenError):
        await vote_question(
            fake_db,  # type: ignore[arg-type]
            runtime_config_dev,
            _make_user(author_id),
            qid,
            is_useful=True,
        )

    voter = _make_user(voter_id)
    # 1er clic Utile -> +1, my_vote = True
    r1 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=True)  # type: ignore[arg-type]
    assert r1 == {"score": 1, "my_vote": True}
    # 2e clic Utile -> retire le vote (0, None)
    r2 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=True)  # type: ignore[arg-type]
    assert r2 == {"score": 0, "my_vote": None}
    # 1er clic Pas utile -> -1, my_vote = False
    r3 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=False)  # type: ignore[arg-type]
    assert r3 == {"score": -1, "my_vote": False}
    # Bascule vers Utile -> +1, my_vote = True
    r4 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=True)  # type: ignore[arg-type]
    assert r4 == {"score": 1, "my_vote": True}
    # Bascule vers Pas utile -> -1, my_vote = False, puis retrait -> 0, None
    r5 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=False)  # type: ignore[arg-type]
    assert r5 == {"score": -1, "my_vote": False}
    r6 = await vote_question(fake_db, runtime_config_dev, voter, qid, is_useful=False)  # type: ignore[arg-type]
    assert r6 == {"score": 0, "my_vote": None}
