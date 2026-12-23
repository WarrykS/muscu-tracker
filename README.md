# Muscu Tracker

Application Mistral Studio pour générer des séances de musculation avec IA, suivre les séries et les records, exporter les séances vers Google Drive et recevoir des rappels Web Push sur iPhone.

## Fonctionnalités

- Profil d’entraînement : objectif, niveau, matériel, contraintes et fréquence.
- Génération d’une séance avec Mistral, avec révision avant enregistrement.
- Suivi des séries, répétitions, charges, historique, volume et records.
- Export Markdown d’une séance validée vers Google Drive, au nom de l’utilisateur connecté.
- Rappels Web Push quotidiens à 17 h (Europe/Paris), avec suppression des abonnements expirés.

## Développement local

```bash
bun run install-all
mistral dev
```

Vérifications :

```bash
bun run check
bun run test
bash tools/uv.sh run --all-packages pytest apps/api/tests/muscu_tests -v
cd apps/worker && bash ../../tools/uv.sh run --all-packages pytest tests -v --asyncio-mode=auto
```

Pour la génération IA en local, configure `MISTRAL_API_KEY` dans `.env`. En déploiement, le gateway fournit le jeton de l’utilisateur connecté.

## Secrets Studio

- `VAPID_PRIVATE_KEY` : clé privée VAPID au format PEM pour signer les notifications Web Push. Génère une paire de clés avec un outil VAPID, puis renseigne la clé privée dans **Studio → Secrets**. La clé publique est dérivée automatiquement par l’API.
- `MISTRAL_API_KEY` : uniquement nécessaire pour le développement local ou le travail de l’application en son nom propre.

Sur iPhone, ajoute l’application à l’écran d’accueil depuis Safari avant d’activer les rappels.

## Déploiement

```bash
mistral deploy --name muscu-tracker --yes
```

Le worker expose les workflows `google_drive_export` et `iphone_reminders`. Le schedule des rappels est créé à 17 h Europe/Paris après le déploiement.
