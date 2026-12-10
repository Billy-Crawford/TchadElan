# TchadElan — Backend API

API monolithe modulaire de la plateforme d'orientation scolaire et professionnelle des lycéens tchadiens (**Django 5.2 LTS + DRF + PostgreSQL/`pgvector` + ASGI**).

## Architecture des apps (`apps/`)
- `accounts` : inscription gratuite, validation téléphone E.164 (`+235`), activation e-mail par lien signé, JWT, RBAC, suivi CGU.
- `profiles` : profil élève évolutif (Seconde → Terminale), calcul `is_minor`, historique annuel (`ProfileSnapshot`), contexte anonymisé sans PII pour le RAG.
- `knowledge` : filières, métiers, établissements, workflow éditorial `draft → verified → published`, fraîcheur 12/18 mois, annuaire neutre.
- `orientation` : test RIASEC court (18 questions Tchad) et moteur de recommandation neutre.
- `contacts` : demandes de contact, consentement parental obligatoire pour mineurs, journal `EF-25`, double confirmation prête V2.
- `backoffice` : KPIs `EF-24`, gestion RBAC Super-Admin `EF-26`, journal `AuditLog` immuable.
- `chat` : conseiller IA RAG strict (`pgvector` 768d, adaptateur `GeminiAIProvider` + `MockAIProvider`, 0 PII, citations obligatoires, file `EF-23`, détection détresse, quotas, streaming SSE).

## Documentation
- Spécification Backend V1 : [`docs/BACKEND_V1_SPEC.md`](docs/BACKEND_V1_SPEC.md)
- Guide IA / RAG Strict & Clé Gemini : [`docs/AI_RAG_GUIDE.md`](docs/AI_RAG_GUIDE.md)
- Déploiement Render + NeonDB + Brevo + Cloudinary : [`docs/DEPLOY_RENDER_NEON.md`](docs/DEPLOY_RENDER_NEON.md)
- Audit Sécurité V1 : [`docs/SECURITY_AUDIT_V1.md`](docs/SECURITY_AUDIT_V1.md)
- Suivi des tâches & décisions : [`docs/TASKS.md`](docs/TASKS.md), [`docs/DECISIONS.md`](docs/DECISIONS.md)

## Démarrage local (100 % autonome dans `backend/`)

```bash
cd backend

# 1. Variables d'environnement
cp .env.example .env

# 2. PostgreSQL + pgvector et Mailpit (UI e-mails : http://localhost:8025)
docker compose up -d

# 3. Environnement Python (si pas déjà créé)
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 4. Migrations et serveur dev ASGI
.venv/bin/python manage.py migrate
.venv/bin/uvicorn config.asgi:application --reload --port 8000
```

## Endpoints clés
- Santé : `GET /api/health/`
- Schéma OpenAPI : `GET /api/schema/`
- Swagger UI : `GET /api/docs/`
- Auth & Profil : `/api/v1/auth/...`, `/api/v1/me/...`

## Tests & Qualité

```bash
cd backend
.venv/bin/ruff check .
.venv/bin/pytest -v
.venv/bin/python manage.py spectacular --settings=config.settings.test --validate --file /tmp/tchadelan-schema.yml
```
