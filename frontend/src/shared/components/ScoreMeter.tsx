import { HexGauge } from "./HexGauge";

interface ScoreMeterProps {
  /** Score exact du profil recommandé. */
  score: number;
  /** Score du meilleur profil (#1) pour la qualification relative (optionnel). */
  topScore?: number;
}

/** Alias sémantique de `HexGauge` pour l'indicateur qualitatif relatif au top résultat. */
export function ScoreMeter({ score, topScore }: ScoreMeterProps) {
  return <HexGauge score={score} label="" topScore={topScore} />;
}
