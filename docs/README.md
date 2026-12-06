# Documentation du projet **Apix**

Guide de lecture rapide selon votre rôle.

## Documents de cadrage initiaux (source de vérité)
- [document_reference_complet.md](document_reference_complet.md) — Vision produit (*« Architecture de relations »*), règles métier, gouvernance 80/20, parcours utilisateurs, modèle de données, formule de scoring et feuille de route 3 phases.
- [architecture_code_repo.md](architecture_code_repo.md) — Structure exacte du monorepo, topologie Docker 4 conteneurs, double configuration *Build* / *Runtime* et responsabilités des 10 modules backend et 6 features frontend.

## Documents d'audit, de conception et de soutenance (post-MVP)
- [01_etat_de_lart_et_ecarts.md](01_etat_de_lart_et_ecarts.md) — **État des lieux complet du MVP** (inventaire Docker, 17 tables SQL, 10 modules backend, 40 routes, 6 écrans React) et **matrice des écarts** face aux documents de référence.
- [02_critique_technique_et_ameliorations.md](02_critique_technique_et_ameliorations.md) — **Critique approfondie sans complaisance** (produit, sécurité, algorithme, scalabilité, bugs réels ancrés aux numéros de ligne) et **plans d'implémentation priorisés `P0 → P3`**, incluant le protocole de benchmark *offline* des modèles d'embeddings.
- [03_design_ui_ux_apix.md](03_design_ui_ux_apix.md) — **Audit UI/UX & Direction Artistique complète d'Apix** (identité ruche/abeille sobre adaptée Défense/Industrie, logo SVG hexagonal, `tokens.css` prêt à injecter, polices locales *Air-Gapped*, wireframes des 6 écrans, RGAA 4.1 et plan en 5 sprints).
- [04_demo_et_pitch_apix.md](04_demo_et_pitch_apix.md) — **Scénario de démo live pas-à-pas** (100 % exécutable sur les comptes et requêtes validés du MVP) **+ Bible du pitch jury** (12 slides, 3 scripts minutés, modèle économique 80/20, concurrence, 16 Q&R difficiles).
- [05_securite_rssi_conformite_cse.md](05_securite_rssi_conformite_cse.md) — **Dossier Sécurité (RSSI), Souveraineté *Air-Gapped* & Conformité RGPD/CSE** (défense en profondeur 5 couches, modèle de menaces STRIDE sur le code réel, matrice RBAC/ABAC des 40 routes, pré-AIPD, 6 garanties CSE et checklist d'homologation).
- [06_features_wow_jury_apix.md](06_features_wow_jury_apix.md) — **Features & visualisations « Effet Waouh » Jury** (Ruche des Relations SVG + *Bus Factor*, Double Vue ACL *Split-Screen*, toggle *Avec/Sans Bouclier* + *waterfall*, Radar hexagonal anti-doublons, pastille *Mode Avion*, Certificat SHA-256, Pack Jury Express en ~3 jours).

## Parcours de lecture recommandés
- **Développeur / Architecte :** `architecture_code_repo.md` → `01_etat_de_lart_et_ecarts.md` → `02_critique_technique_et_ameliorations.md`
- **Designer / Frontend :** `03_design_ui_ux_apix.md` → `06_features_wow_jury_apix.md` → `01_etat_de_lart_et_ecarts.md` (§2.4)
- **Pitch / Business / Jury :** `04_demo_et_pitch_apix.md` → `06_features_wow_jury_apix.md` → `document_reference_complet.md`
- **RSSI / DPO / CSE :** `05_securite_rssi_conformite_cse.md` → `02_critique_technique_et_ameliorations.md` (§3 P0)
