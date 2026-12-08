# Spécification Backend V1 — Monolithe Modulaire Django (`backend/`)

> Statut : **Référentiel d'implémentation Backend V1** (`ADR-003` + `ADR-004`). Tout le code Backend réside exclusivement dans `backend/`.

---

## 1. Arborescence du dossier `backend/`

```text
backend/
├── docker-compose.yml        # PostgreSQL 16 + pgvector + Mailpit (SMTP test gratuit)
├── pyproject.toml            # Dépendances, ruff, pytest, mypy
├── .env.example              # Variables d'environnement (0 secret commité)
├── manage.py
├── config/
│   ├── asgi.py               # Point d'entrée ASGI (streaming SSE chat IA)
│   ├── urls.py               # /api/v1/ + /api/schema/ + /api/docs/
│   └── settings/
│       ├── base.py
│       ├── dev.py
│       ├── test.py
│       └── prod.py
└── apps/
    ├── accounts/             # Auth (email/tél + mdp), activation email, JWT, RBAC
    ├── profiles/             # Profil élève évolutif, mineurs, snapshots annuels
    ├── orientation/          # Test RIASEC court (18-24 items) + scoring neutre
    ├── knowledge/            # Filières, métiers, écoles, flux draft->verified->published
    ├── contacts/             # Consentement parental + demandes de contact + double conf.
    ├── chat/                 # Chunks pgvector, RAG strict, citations, EF-23, quotas
    └── backoffice/           # KPIs EF-24, journal EF-25, AuditLog
```

---

## 2. Modèle de données PostgreSQL + `pgvector` (V1 + prêts V2)

| App | Modèles clés | Règles métier & champs critiques |
|---|---|---|
| `accounts` | `User`, `EmailVerificationToken` | `email` (unique, requis pour activation), `phone_e164` (unique nullable, validé via `phonenumbers`), `email_verified_at`, `phone_verified_at` (prêt OTP V2), `role` (`student`, `content_editor`, `admin`, `super_admin`, et rôles réservés V2 `parent`, `school_viewer`, `teacher`). |
| `profiles` | `StudentProfile`, `ProfileSnapshot` | `birth_date`, `is_minor` (calculé < 18 ans), `grade_level` (`2nde`/`1ere`/`Tle`), `series`, `strong_subjects`, `interests`, `budget_range_fcfa`, `mobility_preference` (`tchad`/`africa`/`europe`), contacts parent optionnels. Snapshot immuable à chaque changement annuel (`EF-15`). |
| `orientation` | `OrientationQuestion`, `OrientationSession` | 18–24 questions RIASEC adaptées au contexte tchadien. Calcul déterministe des scores `R/I/A/S/E/C`, top 2–3 codes et liste de filières compatibles **strictement neutre** (indépendante de `is_partner`). |
| `knowledge` | `Program`, `Career`, `School`, `SchoolProgram`, `SchoolSubmission`, `PartnerContract`, `GuideResource`, `Article` | `status` (`draft` \| `verified` \| `published`), `confidence_level` (`high` \| `medium` \| `low`), `sources` (JSONB non vide), `verified_at`, `verified_by`. **Règle bloquante** : un `Program` ne peut passer à `published` que si les débouchés `tchad` sont documentés et ≥ 1 source existe. Alertes fraîcheur > 12 mois, exclusion RAG > 18 mois. `PartnerContract` et `SchoolSubmission` (`EF-22`) modélisés dès V1. |
| `contacts` | `ParentalConsent`, `ContactRequest` | Si `is_minor=True`, la soumission d'une `ContactRequest` exige un `ParentalConsent` validé (token signé parent ou validation tracée horodatée + IP/preuve). Statuts `ContactRequest` : `pending_consent` → `submitted` → `transmitted_by_admin` → `in_review` → `accepted` → `enrolled`/`rejected`. Champs `student_confirmed_enrollment_at` et `school_confirmed_enrollment_at` prêts pour V2. |
| `chat` | `KnowledgeChunk`, `ChatConversation`, `ChatMessage`, `UnansweredQuestion`, `DailyChatUsage` | `KnowledgeChunk.embedding = VectorField(dimensions=768)` + index HNSW cosine + métadonnées (`program_id`/`career_id`, `zone`, `confidence_level`, `source_label`, `verified_at`, `is_active`). `ChatMessage` stocke `citations` (JSONB obligatoire si réponse factuelle), `is_refusal`, `flagged_distress`, `tokens_in/out`, `latency_ms`, `cost_usd_est`. `UnansweredQuestion` (`EF-23`) ne stocke **aucune PII**. |
| `backoffice` | `AuditLog` | Journal immuable (`actor`, `action`, `target_type`, `target_id`, `metadata`, `created_at`) pour validations éditoriales, transmissions de dossiers et changements RBAC — **0 PII / 0 secret**. |

---

## 3. Surface API REST v1 (`/api/v1/`)

- **Documentation & santé** : `GET /api/health/`, `GET /api/schema/` (OpenAPI 3), `GET /api/docs/` (Swagger UI).
- **Public (`EF-01`–`EF-03`, sans auth)** : `GET /public/schools/`, `GET /public/schools/{slug}/`, `GET /public/programs/`, `GET /public/programs/{slug}/`, `GET /public/careers/`, `GET /public/careers/{slug}/`, `GET /public/articles/`.
- **Auth (`EF-04`)** : `POST /auth/register/`, `POST /auth/verify-email/`, `POST /auth/resend-verification/`, `POST /auth/login/` (email ou téléphone + mdp → JWT), `POST /auth/token/refresh/`, `POST /auth/logout/`.
- **Élève (`EF-10`–`EF-18`)** :
  - `GET/PATCH /me/profile/`, `GET /me/profile/snapshots/`
  - `GET /orientation/questions/`, `POST /orientation/sessions/`, `GET /orientation/sessions/`
  - `GET /guides/` (`EF-17`)
  - `POST /contacts/` (crée `ContactRequest` + déclenche consentement si mineur), `GET /contacts/`, `POST /contacts/consent/{token}/confirm/`
  - `GET/POST /chat/conversations/`, `GET /chat/conversations/{id}/messages/`, `POST /chat/conversations/{id}/ask/` (réponse JSON ou flux **SSE streaming** via ASGI)
- **Back-office Admin (`EF-20`–`EF-26`, RBAC strict)** :
  - `CRUD + /verify/ + /publish/` sur `admin/programs/`, `admin/careers/`, `admin/schools/`, `admin/submissions/`
  - `GET/PATCH /admin/unanswered-questions/` (`EF-23`)
  - `GET/PATCH /admin/contacts/` (`EF-25` — marquage transmis manuellement aux écoles)
  - `GET /admin/stats/overview/` (`EF-24` — inscriptions, tests, questions, demandes, coûts LLM)
  - `CRUD /admin/users/` (`EF-26` — gestion rôles administrateurs)

---

## 4. Plan d'exécution Backend V1 en 5 jalons TDD

1. **Jalon B1 — Socle & Identité** : `backend/` init (`Django 5.2 LTS`, `DRF`, `drf-spectacular`, `docker-compose` pgvector+Mailpit, `pytest-django`, `ruff`), apps `accounts` (register, activation e-mail signée, validation téléphone E.164, JWT, RBAC) + `profiles` (profil évolutif, `is_minor`, snapshots).
2. **Jalon B2 — Base de connaissances & Éditorial** : app `knowledge` (`Program`, `Career`, `School`, `SchoolSubmission`, `PartnerContract`, `GuideResource`, `Article`), règle publication Tchad obligatoire, alertes 12/18 mois, endpoints publics + admin.
3. **Jalon B3 — Test d'orientation RIASEC** : app `orientation` (seed 18–24 questions FR/Tchad, scoring neutre, recommandations filtrées par profil sans biais partenaire).
4. **Jalon B4 — Consentement, Contacts & Back-office** : apps `contacts` (consentement parental obligatoire si mineur, cycle `ContactRequest`) + `backoffice` (`EF-24` KPIs, `EF-25` journal, `AuditLog`).
5. **Jalon B5 — Conseiller IA RAG strict & Sécurité** : app `chat` (chunking + `pgvector`, adaptateurs `GeminiProvider` + `MockProvider`, anonymisation stricte 0 PII, citations obligatoires, seuil + `EF-23`, détection détresse, quotas quotidiens, SSE streaming), harnais d'évaluation ≥ 100 questions (≥ 95 % fondé, 0 % invention critique) + audit sécurité OWASP.
