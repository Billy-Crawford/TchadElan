# Changelog — Orientation Tchad

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Chaque évolution notable doit être ajoutée ici avec sa date (`YYYY-MM-DD`).

## [Unreleased] — Phase 0 (Cadrage & Socle d'ingénierie)

### Added — 2026-12-08
- Initialisation du dépôt Git et du fichier `.gitignore` à la racine du projet.
- Ajout de la charte toujours active [`AGENTS.md`](../AGENTS.md) (posture ingénieur, économie de tokens, règles RAG/sécurité/mineurs, protocole de traçabilité).
- Installation de 10 skills spécialisés dans `.agents/skills/` (chargement progressif à la demande) : `ponytail-token-saver`, `napkin-project-memory`, `superpowers-tdd-workflow`, `code-reviewer`, `systematic-debugging`, `security-auditor`, `ai-rag-engineer`, `python-backend-patterns`, `design-frontend-mobile`, `skill-creator`.
- Configuration du serveur MCP `context7` (`https://mcp.context7.com/mcp`) via `agy mcp add` pour consulter les documentations de bibliothèques à jour.
- Création du système de documentation vivante et journaux dans `docs/` : `TASKS.md`, `CHANGELOG.md`, `ERRORS.md`, `DECISIONS.md`, `NAPKIN.md`, `DESIGN.md`, `PRODUCT_SCOPE.md`, `ARCHITECTURE.md`.

### Changed — 2026-12-08
- Adoption de la stack technique (`ADR-003`) : **Django + DRF + `drf-spectacular` + PostgreSQL/`pgvector` + ASGI** (Backend), **Flutter** (Mobile), **Next.js + TypeScript + Tailwind CSS** (Web), avec séquence **Backend V1 complet avant Mobile** et **espace Parent complet en V2** (consentement seul en V1).
- Mise à jour de [`.agents/skills/python-backend-patterns/SKILL.md`](../.agents/skills/python-backend-patterns/SKILL.md) vers le pattern monolithe modulaire Django/DRF.
- Alignement de `docs/ARCHITECTURE.md`, `docs/PRODUCT_SCOPE.md`, `docs/TASKS.md` (4/36) et `docs/NAPKIN.md`.

### Added & Changed — 2026-12-08 (Périmètre V1 & Spec Backend)
- Enregistrement de `ADR-004` dans `docs/DECISIONS.md` : Écoles reportées en V2 (Option A, modèle DB prêt V1), Auth V1 gratuite sans OTP SMS (activation e-mail + téléphone E.164), Français seul + RIASEC court, stratégie LLM découplée (Gemini API gratuit proposé).
- Création de [`docs/BACKEND_V1_SPEC.md`](BACKEND_V1_SPEC.md) : arborescence `backend/`, modèle de données 7 apps Django (`pgvector` 768d), surface API `/api/v1/` et plan d'exécution en 5 jalons TDD (`B1` à `B5`).
- Mise à jour de `docs/PRODUCT_SCOPE.md`, `docs/TASKS.md` (`6 / 36` — 17 %) et `docs/NAPKIN.md`.

### Added — 2026-12-08 (Jalon B1 — Socle `backend/`, `accounts` & `profiles`)
- Création de `README.md` (`# TchadElan`), ajout de la règle Git dans `AGENTS.md` (proposer les commits sans jamais commit/push), et validation finale de `ADR-004` (Gemini API).
- Initialisation complète du socle [`backend/`](../backend/) : `pyproject.toml`, `docker-compose.yml` (`pgvector:pg16` + `mailpit`), `.env.example`, `config/` (settings `base/dev/test/prod`, ASGI, logs JSON avec `request_id`, gestionnaire d'erreurs `code`, `/api/health/`, `/api/schema/`, `/api/docs/`).
- Implémentation TDD de `apps.accounts` (`User` UUID + RBAC + suivi CGU, validation téléphone E.164 via `phonenumbers`, activation e-mail à usage unique par lien signé, JWT + blacklist logout, anti-énumération) et `apps.profiles` (`StudentProfile`, calcul `is_minor` & complétude, `ProfileSnapshot` annuel, `to_anonymized_llm_context()` sans PII).
- Ajout de `V1-OPS-04` (CGU, confidentialité mineurs, mentions légales, neutralité) dans `docs/TASKS.md` (`11 / 37` — 30 %).

### Changed — 2026-12-08 (Autonomie `backend/`)
- Déplacement du README vers [`backend/README.md`](../backend/README.md) et ajout de [`backend/.gitignore`](../backend/.gitignore) ; suppression de `README.md` à la racine pour que tout le backend soit autonome dans `backend/`.

### Added — 2026-12-08 (Jalon B2 — App `knowledge`)
- Implémentation complète de `backend/apps/knowledge/` : modèles `Program`, `Career`, `School`, `SchoolProgram`, `SchoolSubmission` (`EF-22`), `PartnerContract` (prêt V2), `GuideResource` (`EF-17`) et `Article` (`EF-03`) + migration `0001_initial`.
- Règles métier strictes : workflow `draft -> verified -> published`, source obligatoire, débouchés au Tchad obligatoires pour publier une filière, double source / source officielle pour les salaires, fraîcheur 12/18 mois (`is_stale_warning` & `is_rag_eligible`), neutralité de l'annuaire public.
- Endpoints publics (`/api/v1/public/`), guides (`/api/v1/guides/`) et back-office éditorial RBAC (`/api/v1/admin/`), validés par 4 nouveaux tests TDD (`10 passed` au total), `ruff` et `drf-spectacular --validate` (0 warning, 0 erreur).

### Added & Changed — 2026-12-08 (Option 1 `backend/docs/` & Jalon B3 `orientation`)
- Déplacement de `docs/` vers `backend/docs/` avec lien symbolique `docs -> backend/docs` à la racine pour versionner toute la documentation vivante dans `TchadElan.git` ; lien ajouté dans `backend/README.md`.
- Implémentation complète de `backend/apps/orientation/` (`V1-BE-04`) : modèles `OrientationQuestion` et `OrientationSession`, migration de peuplement `0002_seed_riasec_questions` (18 questions RIASEC Tchad) + commande `seed_riasec_questions`, moteur de scoring & recommandation strictement neutre (`recommend_programs_neutrally`), endpoints `/api/v1/orientation/questions/` et `/sessions/` avec anti-IDOR.
- Tests TDD (`12 passed`), `ruff` et `drf-spectacular --validate` (0 erreur, 0 warning) validés.

### Added — 2026-12-08 (Jalon B4 — Apps `contacts` & `backoffice`)
- Implémentation de `backend/apps/backoffice/` (`V1-BE-08`) : `AuditLog` immuable sans PII, KPIs globaux `EF-24` (`/api/v1/admin/stats/overview/`), journal d'audit (`/api/v1/admin/audit-logs/`), gestion RBAC `EF-26` réservée Super-Admin (`/api/v1/admin/users/<id>/role/`, blocage auto-rétrogradation).
- Implémentation de `backend/apps/contacts/` (`V1-BE-06`) : `ParentalConsent` (lien e-mail signé 7j + IP/horodatage), `ContactRequest` (double confirmation prête V2), blocage strict de transmission admin pour mineur sans accord parental, journal `EF-25` (`/api/v1/admin/contacts/`).
- Tests TDD (`16 passed`), `ruff` et `drf-spectacular --validate` (0 erreur, 0 warning) validés.

### Added — 2026-12-08 (Jalon B5 — App `chat`, Eval RAG 100 questions & Audit OWASP)
- Implémentation complète de `backend/apps/chat/` (`V1-BE-07`) : modèles `KnowledgeChunk` (`pgvector` 768d + migration `0002_pgvector_hnsw`), `ChatConversation`, `ChatMessage`, `UnansweredQuestion` (`EF-23` sans PII) et `DailyChatUsage`.
- Adaptateurs `GeminiAIProvider` (`google-genai` 3.8.0 : `gemini-2.5-flash` + `gemini-embedding-001` 768d) et `MockAIProvider` ; indexation filtrée (`published` & ≤ 18 mois) + commande `reindex_knowledge`.
- Pipeline RAG strict : 0 PII transmise (`to_anonymized_llm_context` + `strip_pii_from_text`), citations obligatoires, refus hors base → `EF-23`, détection de détresse, plafond quotidien (`429`), streaming SSE (`/ask-stream/`) et métriques IA dans `/api/v1/admin/stats/overview/`.
- Validation `V1-BE-09` : harnais d'évaluation de **100 questions** (`test_rag_eval_100.py`, ≥ 95 % fondé, 0 hallucination critique) et audit sécurité [`docs/SECURITY_AUDIT_V1.md`](SECURITY_AUDIT_V1.md) (0 constat bloquant).
- **Backend V1 achevé à 100 % (9 / 9)** : 20 tests `pytest`, `ruff` et `drf-spectacular --validate` passés sans erreur ni warning.

### Added — 2026-12-08 (Documentation IA & Guide Gemini)
- Création de [`docs/AI_RAG_GUIDE.md`](AI_RAG_GUIDE.md) détaillant l'architecture du pipeline RAG strict (`apps/chat/`) et le guide pas à pas de configuration de la clé Google Gemini API.
- Ajout du lien vers `docs/AI_RAG_GUIDE.md` dans `backend/README.md`.

### Fixed — 2026-12-09 (`ERR-001` — Chargement `.env` dans ASGI/WSGI/manage.py)
- Correction de `backend/config/asgi.py`, `wsgi.py` et `manage.py` via `config/env.py` (`load_project_dotenv()`) pour lire `backend/.env` avant `DJANGO_SETTINGS_MODULE`, évitant la redirection HTTPS `301` de `config.settings.prod` sous Uvicorn en local.
- Ajout du test de non-régression dans `apps/accounts/tests/test_auth_api.py` et journalisation `ERR-001` dans `docs/ERRORS.md`.

### Fixed — 2026-12-09 (`ERR-002` — Modèle Gemini 3.5 Flash-Lite & protection erreurs API)
- Mise à jour du modèle par défaut `GEMINI_CHAT_MODEL` vers `gemini-3.5-flash-lite` (`settings/base.py`, `providers.py`, `.env.example`, `docs/AI_RAG_GUIDE.md`).
- Encapsulation des exceptions `google.genai.errors.APIError` dans `AIProviderError` (HTTP `502`, `code="ai_provider_error"`, détaché via `from None`) pour éviter toute fuite d'en-tête ou clé API en traceback, plus gestion `event: error` sur `/ask-stream/`.
- Ajout de `test_gemini_api_error_returns_safe_502_without_leaking_secrets` et journalisation `ERR-002` dans `docs/ERRORS.md` et `docs/NAPKIN.md`.

### Changed — 2026-12-09 (Durcissement RAG live : seuil `0.66`, sentinelle `[HORS_BASE]` & détresse)
- Calibration de `RAG_SIMILARITY_THRESHOLD=0.66` pour `gemini-embedding-001` (`.env.example`, `docs/AI_RAG_GUIDE.md`) afin de bloquer le hors-sujet dès l'étape de récupération.
- Ajout d'une défense en profondeur `[HORS_BASE]` dans `apps/chat/services.py` (JSON & SSE sans fuite du jeton sentinelle) déclenchant le refus strict + file `EF-23` même si un chunk franchit le seuil.
- Élargissement de `detect_distress()` au désespoir/abandon personnel (sans faux positif sur changement de filière/série) et ajout de `test_distress_despair_detection_and_llm_refusal_sentinel_ef23`.

### Added — 2026-12-09 (Jalon M1 — Socle Flutter `mobile/` `V1-MOB-01`)
- Création du projet Flutter `mobile/` (`ADR-005`, `TchadElan-mobile.git`, Android `minSdk=23`, `usesCleartextTraffic` debug-only pour `adb reverse`).
- Implémentation du design system **N'Djamena Horizon** (`HorizonColors`, `buildHorizonTheme`, `HorizonCard`, `HorizonStatusBadge`, `HorizonBottomNav` 5 onglets à indicateur ambre).
- Implémentation réseau & offline `EF-18` : `SecureTokenStorage`, `createApiDio` avec `QueuedInterceptorsWrapper` (refresh JWT auto sur `401`), `ApiException`, et `SharedPrefsOfflineCacheStore`.
- Routage `go_router` (`StatefulShellRoute.indexedStack`, garde session Riverpod `AuthSessionNotifier`) et validation `flutter analyze` + `flutter test`.

### Added — 2026-12-09 (Journalisation `mobile/docs/` & Skills Design Apple HIG)
- Création de la documentation vivante autonome dans `mobile/docs/` (`TASKS`, `CHANGELOG`, `ERRORS`, `DECISIONS`, `NAPKIN`, `DESIGN_SYSTEM`) + `mobile/AGENTS.md` + `AppLogger` zéro PII (`mobile/lib/core/logging/app_logger.dart`).
- Installation de 3 skills d'artisanat UI façon Apple dans `.agents/skills/` (`apple-hig-craft`, `apple-motion-haptics`, `flutter-ui-qa-polish`) et liaison depuis `design-frontend-mobile`.
- Ajout de `HorizonPressable`, retour haptique sur `HorizonBottomNav` et tests `AppLogger` / viewport étroit `360×640` à `1.3x`.

### Added — 2026-12-09 (Jalon M2 — `V1-MOB-02` Auth & Orientation RIASEC Mobile)
- Implémentation complète dans `mobile/` de l'authentification gratuite `EF-04` (inscription `+235` + CGU, activation/renvoi e-mail, connexion + expiration JWT) et du parcours `EF-10`/`EF-11` (onboarding profil, test RIASEC 18 questions 4 états, résultats neutres) vérifiés sur `360×640` à `1.3x`.

### Added & Changed — 2026-12-09 (Jalons M3/M4 — Design 2.0, `V1-MOB-03` Dashboard & `V1-MOB-04` Chat SSE)
- Mise à niveau visuelle *N'Djamena Horizon 2.0* dans `mobile/` (palette tonale Stitch, cartes squircles, barre 5 onglets à pillule active) et contrôle explicite *Rester connecté* dans `LoginScreen`.
- Livraison du Dashboard Élève (`V1-MOB-03`) et du Chat Conseiller IA temps réel SSE avec citations cliquables (`V1-MOB-04`), validés par `flutter analyze` et 20 tests.

### Fixed — 2026-12-09 (`ERR-003` — Support `Accept: text/event-stream` sur `/ask-stream/`)
- Ajout de `EventStreamRenderer` dans `backend/apps/chat/views.py` (`ChatAskStreamView.renderer_classes = [EventStreamRenderer, JSONRenderer]`) pour éviter le rejet DRF `406 Not Acceptable`.
- Ajout de `test_ask_stream_accepts_text_event_stream_header_and_429_json` et journalisation `ERR-003` dans `docs/ERRORS.md` et `docs/NAPKIN.md`.

### Added — 2026-12-09 (Mobile V1 100 % — `V1-MOB-05`, `V1-MOB-06`, `V1-MOB-07`)
- Achèvement complet de l'application Flutter (`mobile/`) : Débouchés & cache hors-ligne (`EF-18`), Dossiers & consentement parental mineurs (`EF-16` / `EF-17`), Profil évolutif & historique (`EF-15`) — `flutter analyze` (`0` issue) et `27` tests verts.

### Added & Changed — 2026-12-10 (`V1-OPS-01` Catalogue V1 complet, indexation Guides & RAG intelligent)
- Commande idempotente [`seed_v1_catalog`](../backend/apps/knowledge/management/commands/seed_v1_catalog.py) : **20 filières**, **26 métiers**, **18 établissements neutres** (Tchad, Afrique, Europe), **48 offres `SchoolProgram`** et **8 guides `EF-17`**.
- Extension du RAG (`apps/chat/models.py` + migration `0003_alter_knowledgechunk_entity_type`, `apps/chat/indexing.py`) pour indexer les `GuideResource` publiés (`SourceEntityType.GUIDE`).
- Durcissement & fluidité du conseiller IA (`apps/chat/services.py`) : salutations/remerciements (`detect_smalltalk_or_meta`) sans blocage `EF-23`, `top_k=6`, `SYSTEM_PROMPT` enrichi synthétisant toutes sources vérifiées + profil anonyme tout en gardant `[HORS_BASE]` strict, seuil calibré à `0.56` (`25 passed` dont eval RAG 100 questions).

### Changed — 2026-12-10 (Refonte Mobile v3.0 — 100 % Apple HIG sans Stitch)
- Refonte visuelle intégrale de l'application Flutter (`mobile/`) avec abandon total de Stitch au profit d'un design Apple HIG (`MOB-ADR-003`) ancré sur les couleurs exactes du logo TchadÉlan (`#0B1F44`, `#F7A51C`, `#E13542`, `#F6F7FA`), nouvelles primitives (`HorizonSegmentedControl`, `HorizonGroupedSection`, `HorizonSimpleMarkdown`, `HorizonSheetHeader`) et reconstruction de tous les écrans.

### Added & Changed — 2026-12-10 (`ADR-006` Préparation Déploiement Render + NeonDB + Brevo + Cloudinary)
- Ajout de `whitenoise>=6.8` et `cloudinary>=1.41` dans `pyproject.toml` + backend média [`config/storage.py`](../backend/config/storage.py) (`CloudinaryMediaStorage`).
- Durcissement [`config/settings/base.py`](../backend/config/settings/base.py) & [`prod.py`](../backend/config/settings/prod.py) : `WhiteNoiseMiddleware`, `CONN_HEALTH_CHECKS=True` / `CONN_MAX_AGE=0` pour NeonDB, `SECURE_PROXY_SSL_HEADER`, `RENDER_EXTERNAL_HOSTNAME`, configuration complète Brevo SMTP et `CSRF_TRUSTED_ORIGINS`.
- Création du blueprint [`backend/render.yaml`](../backend/render.yaml), script [`backend/build.sh`](../backend/build.sh), mise à jour `.env.example` et guide pas-à-pas [`docs/DEPLOY_RENDER_NEON.md`](DEPLOY_RENDER_NEON.md).
- Ajout des tests [`apps/backoffice/tests/test_deploy_config.py`](../backend/apps/backoffice/tests/test_deploy_config.py) (`29 passed`, `ruff`, `collectstatic --dry-run` et OpenAPI validés).

### Fixed — 2026-12-10 (`ERR-004` — Contournement blocage SMTP Render Free via Brevo API HTTPS v3)
- Ajout de [`backend/config/email_backends.py`](../backend/config/email_backends.py) (`BrevoApiEmailBackend`, `POST https://api.brevo.com/v3/smtp/email` sur port `443` sans nouvelle dépendance ni fuite de secret).
- Priorisation de `BrevoApiEmailBackend` dans `config/settings/prod.py` et `render.yaml` dès que `BREVO_API_KEY` est défini (contourne le blocage des ports SMTP `25`/`465`/`587` sur Render Free).
- Encapsulation propre des erreurs d'envoi dans `apps/accounts/services.py` (`502 email_delivery_error`, rollback atomique) + ajout du code d'activation mobile explicite dans le mail ; verrouillage par 3 nouveaux tests (`test_brevo_api_email_backend_sends_https_and_hides_secret`, `test_prod_settings_prefers_brevo_api_over_smtp`, `test_register_email_delivery_failure_returns_502_and_rolls_back_user`).

### Changed — 2026-12-11 (Activation e-mail par code OTP à 6 chiffres)
- Remplacement du long jeton d'activation par un **code numérique à 6 chiffres** dans `apps/accounts/` (`EmailVerificationToken.failed_attempts` + migration `0002`, TTL de `15 min` via `EMAIL_VERIFICATION_TTL_MINUTES`, hash `HMAC-SHA256` salé par utilisateur et `hmac.compare_digest`, verrouillage automatique après `5` tentatives échouées hors transaction pour persister le compteur, e-mail texte + HTML épuré).
- Mise à jour de `VerifyEmailSerializer` (`email` + `code` 6 chiffres), `VerifyEmailView`, `ResendVerificationView`, `.env.example`, `render.yaml` et ajout des tests de non-régression (`test_verification_code_locks_after_five_failed_attempts`, `test_verification_code_rejects_invalid_format`).

### Fixed & Hardened — 2026-12-29 (`ERR-005` — Chantier 1 retours Application V1 sur `apps/chat`)
- Durcissement de [`apps/chat/services.py`](../backend/apps/chat/services.py) et [`views.py`](../backend/apps/chat/views.py) suite aux retours de Steven (`Retour_livrables_plateforme_orientation.pdf`) : suppression du risque de question élève orpheline en cas d'erreur/timeout LLM (`_persist_turn_messages` atomique), durcissement du prompt et détection `_looks_like_ungrounded_refusal()` routant tout refus hors base vers `EF-23` sans réponse de substitution, et capture propre de toute `Exception` dans `ChatAskStreamView`.
- Ajout de `test_steven_feedback_chat_three_cases_and_stream_failure_safety` couvrant les 3 cas exigés (base, hors-base `EF-23`, détresse) et la non-création de message orphelin sur erreur stream.

### Added & Changed — 2026-12-30 (Chantiers 2 & 3 — Cahier des charges v2.1 & Maquettes Phase 2 assainies)
- Production de [`Plateforme d'orientation des lycéens tchadiens — Cahier des charges v2.1.docx`](../../Plateforme%20d'orientation%20des%20lycéens%20tchadiens%20—%20Cahier%20des%20charges%20v2.1.docx) et [`.pdf`](../../Plateforme%20d'orientation%20des%20lycéens%20tchadiens%20—%20Cahier%20des%20charges%20v2.1.pdf) : ajout de la section **15. Budget prévisionnel, équipe et plan de financement (12–18 mois)**, explication de la convention par blocs (`EF-01–09`, `EF-10–19`, `EF-20–29`), mise en page propre des tableaux (`cantSplit`) et isolation de la section 16 sur sa propre page.
- Extraction et assainissement automatisé des 30 écrans Stitch dans [`phase2-maquettes-clean/`](../../phase2-maquettes-clean/README.md) avec bandeau exploratoire Phase 2/3 et retrait vérifié (`0` occurrence) des mentions institutionnelles non actives (`Ministère`, `ONECS`, `CAMES`, `BEAC`, `MESRS`), chiffres non sourcés et biais d'écoles.

### Changed — 2026-12-30 (`MOB-ADR-005` — Refonte Mobile Direction C « Atelier » + Thème Clair/Sombre)
- Sélection sur planches visuelles Flutter de la **Direction C — Atelier** : papier ivoire `#FAF8F4` (**mode Clair par défaut**) + ardoise nuit `#11161C` (mode Sombre), titres serif natifs (`Georgia` / `serif`), sélecteur `Clair / Sombre / Système` persisté dans `Mon Profil` (`themeModeProvider`).
- Remplacement de la barre à 5 onglets par le **dock Atelier** : bouton `Menu` ouvrant une feuille modale complète vers les 5 sections + pilule directe `Conseiller IA` / `Retour au carnet`.
- Épuration complète des pages d'accueil et d'authentification (zéro boîte lourde autour des formulaires, zéro pastille colorée ou forme géométrique IA), validée par `flutter analyze --no-pub` (`No issues found!`) et `flutter test --no-pub` (`31 passed`).

### Added — 2026-12-30 (Skills d'ingénierie Frontend Web Next.js & Atelier)
- Ajout de 2 skills dédiés au Web dans `.agents/skills/` : [`nextjs-web-architecture`](../../.agents/skills/nextjs-web-architecture/SKILL.md) (App Router, Server-First, faible débit Tchad, contrat API DRF, vérifications `lint`/`tsc`/`build`) et [`atelier-web-craft`](../../.agents/skills/atelier-web-craft/SKILL.md) (design système Direction C Atelier Clair par défaut + Sombre, zéro tic IA, WCAG AA).

### Added — 2026-12-30 (Jalon W1 Web — Vitrine SSR, Annuaire neutre, Consentement parental & Légal)
- Initialisation de [`web/`](../web/) (Next.js `16.5.3` App Router, React `19.3.1`, TypeScript strict, Tailwind CSS v4, Design System **Direction C — Atelier** clair `#FAF8F4` par défaut + sombre `#11161C` activable, zéro forme géométrique IA).
- Implémentation des routes publiques vérifiées : `/` (vitrine SSR/ISR 5 min), `/annuaire` (Filières, Métiers, Écoles + recherche, filtres zone, détail sourcé et 4 états UI), `/neutralite` (`EF-02`), `/parent-consent?token=...` (`EF-16` branché sur `POST /api/v1/contacts/consent/confirm/`), `/cgu`, `/confidentialite`, `/mentions-legales` (`V1-OPS-04`), et entrée `/admin`.
- Création de `web/README.md`, `web/AGENTS.md` et `web/docs/` (`TASKS.md`, `CHANGELOG.md`, `DECISIONS.md` `WEB-ADR-001`, `ERRORS.md`, `NAPKIN.md`). Validation complète : `npm run lint` (`0` erreur), `npx tsc --noEmit` (`0` erreur) et `npm run build` (`11/11` pages générées).

### Added — 2026-12-30 (Jalon W2 Web — Back-office d'administration `/admin` complet)
- Implémentation complète du back-office `/admin` (`V1-WEB-03` à `V1-WEB-05`) dans `web/src/components/admin/` et `web/src/lib/admin-api.ts` : authentification JWT + RBAC, tableau de bord KPIs & coûts IA (`EF-24`) + réindexation RAG, CRUD & workflow éditorial `draft → verified → published` (`EF-20`–`EF-22`), file des questions IA sans réponse (`EF-23`), journal des mises en relation & consentement parental (`EF-25`), et gestion des comptes RBAC + journal d'audit (`EF-26`).
- Validation complète (`npm run lint`, `npx tsc --noEmit`, `npm run build` verts) ; avancement global `31 / 37` (`84 %`, 100 % Backend + Mobile + Web V1).

### Security — 2026-12-30 (`V1-OPS-02` — Audit cybersécurité complet & Séparation stricte Public / Admin)
- **Backend** : ajout du verrouillage de compte anti brute-force (`failed_login_attempts`, `locked_until` 15 min après 5 échecs, migration `0003`) + audit log, **2FA obligatoire par code OTP 6 chiffres** pour les comptes admin (`/api/v1/auth/admin/login/` & `/api/v1/auth/admin/verify-2fa/`), masquage de `/api/docs/`, `/api/schema/` et Django `/admin/` en production (`ENABLE_API_DOCS`/`ENABLE_DJANGO_ADMIN=False`), `ACCESS_TOKEN_LIFETIME` réduit à `15 min`, rate-limit sur `token/refresh/`, et `_client_ip()` durci contre le spoofing `X-Forwarded-For` (`38` tests pytest + `ruff` verts).
- **Mobile** : durcissement Android (`android:allowBackup="false"`, `android:usesCleartextTraffic="false"`), activation R8/ProGuard (`isMinifyEnabled`, `isShrinkResources`) + support `key.properties` en release, et `SecureTokenStorage` durci (`resetOnError: true`, Keychain `first_unlock_this_device`) (`flutter analyze` + `31` tests verts).
- **Web** : séparation stricte **Portail Public** vs **Console Admin** via Route Groups isolés `(public)/` & `(admin)/` et `src/proxy.ts` (`APP_MODE=public` renvoie 404 sur `/admin*` ; `APP_MODE=admin` isole la console sans header public), authentification 2FA 2 étapes, session 100 % RAM volatile, verrouillage 15 min d'inactivité, CSP/HSTS/COOP/CORP/`Cache-Control: no-store`/`Referrer-Policy: no-referrer` + purge `?token=` sur `/parent-consent`.

### Added — 2026-12-30 (Mot de passe oublié sécurisé — tous profils : Backend, Mobile & Web)
- **Backend** : ajout de `PasswordResetToken` (migration `0004`), `POST /api/v1/auth/password-reset/request/` (anti-énumération strict, code OTP 6 chiffres HMAC-SHA256 valable 15 min) et `POST /api/v1/auth/password-reset/confirm/` (verrouillage à 5 essais, validation complexité Django, déverrouillage lockout, **révocation de tous les refresh tokens JWT actifs**, audit log admin — `39` tests pytest + `ruff` verts).
- **Mobile** : ajout de `ForgotPasswordScreen` (`/auth/forgot-password`), lien `Mot de passe oublié ?` dans `LoginScreen` et méthodes `AuthRepository` (`flutter analyze` + `31` tests verts).
- **Web** : flux `Mot de passe oublié ?` 2 étapes intégré dans `AdminShell.tsx` (`npm run lint`, `tsc --noEmit`, `npm run build` verts).
