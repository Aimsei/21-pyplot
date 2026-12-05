# Frontend
- Commandes : `pnpm test`, `pnpm lint`, `pnpm build`
- Aucune logique de sécurité côté client : le backend revalide tout.
- L'UI s'adapte à la configuration Runtime publique reçue au démarrage
(`src/app/`) ; ne jamais compiler en dur une valeur de configuration.
- Une fonctionnalité = un dossier dans `src/features/`, miroir du module backend.