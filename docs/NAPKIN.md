# Napkin — Mémoire Active du Projet (< 150 lignes)

> Lire ce fichier + `docs/TASKS.md` au début de chaque session. Ne jamais dépasser 150 lignes.

## 1. Identité & Vision du Projet
- **Nom** : **TchadElan** (`https://github.com/Billy-Crawford/TchadElan.git`, branche `main`).
- **Porteur** : Bebadem Guelnodji Steven DieuBeni (Lomé, Togo — diplômé Sup'Management Dakar).
- **Mission** : Aider les lycéens tchadiens (Seconde→Terminale) à choisir leur filière avec un test d'orientation + un chat IA **RAG strict** + des fiches vérifiées couvrant **Tchad, Afrique et Europe**, puis faciliter la mise en relation avec des écoles partenaires.
- **Modèle éco** : 100 % gratuit pour l'élève ; commission à la réussite sur inscription effective (preuve par double confirmation, 0 revenu attendu avant 12–18 mois) ; Premium famille en V3.

## 2. Préférences Utilisateur & Conventions
- **Rôle attendu de l'agent** : partenaire ingénieur proactif (challenger les choix, ne pas juste exécuter).
- **Stack validée (`ADR-003`)** : Backend **Django + DRF + `drf-spectacular` + PostgreSQL/`pgvector` + ASGI** ; Mobile **Flutter** ; Web **Next.js + TypeScript + Tailwind CSS**.
- **Séquence d'exécution (`ADR-003`)** : finir **100 % du Backend V1** (testé, documenté OpenAPI, RAG évalué) **avant** de développer l'application Flutter.
- **Parents & Écoles (`ADR-003` / `ADR-004`)** : consentement parental tracé en V1, espace Parent complet en V2 ; Option A pour les Écoles (pas de portail V1, modèle DB `School`/`PartnerContract`/`ContactRequest` prêt pour V2).
- **Auth, Langue & Test V1 (`ADR-004`)** : gratuit sans OTP SMS (activation e-mail signée + validation téléphone E.164 Tchad) ; Français seul ; test RIASEC court (18–24 questions).
- **LLM/Embeddings (`ADR-004`)** : adaptateur découplé (`MockProvider` en tests) ; recommandation V1 = Google Gemini API (AI Studio gratuit : `gemini-embedding-001` 768d + Gemini Flash).
- **Référentiel Backend** : voir [`docs/BACKEND_V1_SPEC.md`](./BACKEND_V1_SPEC.md) — tout le code Backend vit dans `backend/`.
- **Règle Git** : ne **jamais** exécuter `git commit` ni `git push` — proposer les commandes exactes à l'utilisateur.
- **CGU & Légal (`V1-OPS-04`)** : acceptation CGU déjà tracée sur `User` (`accepted_terms_at`/`version`), textes légaux complets à rédiger avant la mise en ligne.
- **Traçabilité obligatoire** : à chaque évolution → cocher `docs/TASKS.md`, logguer `docs/CHANGELOG.md`, et si bug/décision → `docs/ERRORS.md` / `docs/DECISIONS.md`.
- **Raccourci utilisateur « documenter »** : dès que l'utilisateur dit **« documenter »**, exécuter toute la paperasse complète (`TASKS.md`, `CHANGELOG.md`, `ERRORS.md`, `DECISIONS.md`, `NAPKIN.md`, `DESIGN_SYSTEM.md` / `ARCHITECTURE.md` côté racine et sous-projet concerné).
- **Économie de tokens** : lire ce fichier + `TASKS.md` en premier, ne pas relire les PDF/DOCX ni `stitch-*` sauf besoin visuel précis.

## 3. Règles Métier & Sécurité Non Négociables
1. **Zéro PII au LLM** : jamais de nom/tél/email envoyé au modèle ; uniquement série, matières fortes, intérêts, budget, mobilité.
2. **RAG strict** : réponse basée uniquement sur fiches `publié` (< 18 mois) + citation `(fiche + date vérif)`. Aucun résultat → refus poli + envoi en file `EF-23`.
3. **Neutralité** : les commissions/partenariats n'influencent jamais le classement ; partenaires et non-partenaires sont tous traités équitablement.
4. **Mineurs** : consentement explicite élève + parent/tuteur avant transmission de profil (`EF-16`).
5. **Terrain Tchad** : Android entrée de gamme, connexions lentes (< 3 s), cache hors-ligne des fiches ouvertes (`EF-18`).

## 4. Pièges & Écarts déjà repérés
- **macOS Unicode NFD** : les noms de fichiers du CDC (`lycéens`) et certains HTML Stitch (`cran_1...`) utilisent des caractères accentués décomposés (NFD) ou tronqués ; éviter les accents dans les noms de nouveaux fichiers code/scripts.
- **Écart CDC v2 vs Stitch (Site Vitrine)** : le site vitrine (`EF-01`–`EF-03`, obligatoire V1) n'a pas de maquette dans Stitch.
- **Écart CDC v2 vs Stitch (Écoles)** : Stitch montre un Kanban + édition de vitrine par l'école, alors que le CDC v2 impose un contrôle éditorial centralisé et un espace école en lecture seule (V2). À co-arbitrer lors du cadrage V1/V2/V3.
- **Environnement local** : `Python 3.12.12` + `backend/.venv` installé ; `backend/` dépôt Git autonome (`TchadElan.git`) incluant `backend/docs/` (symlink `docs/`) ; `mobile/` initialisé sous Flutter `3.41.8` (`TchadElan-mobile.git`, Samsung Note 9 cible USB). Docker PostgreSQL 16 (`pgvector`) + Mailpit actifs.
- **`ERR-001` (Uvicorn/ASGI)** : `asgi.py`/`wsgi.py`/`manage.py` doivent charger `.env` avant `setdefault("DJANGO_SETTINGS_MODULE", ...)` via `config.env.load_project_dotenv()`, sinon `prod` (`SECURE_SSL_REDIRECT`) s'active en local.
- **`ERR-002` (Gemini 3.5 Flash-Lite)** : `GEMINI_CHAT_MODEL` par défaut = `gemini-3.5-flash-lite` (`2.5-flash` déprécié 404) ; `GeminiAIProvider` convertit toute `errors.APIError` en `AIProviderError` `502` (`from None`) pour ne jamais exposer `x-goog-api-key` en traceback. Seuil calibré en réel `gemini-embedding-001` : `RAG_SIMILARITY_THRESHOLD=0.56`, `top_k=6`, `GuideResource` indexés + smalltalk court géré hors `EF-23`.
- **`ERR-003` (DRF 406 SSE)** : toute vue SSE DRF (`ChatAskStreamView`) doit déclarer `EventStreamRenderer` + `JSONRenderer` dans `renderer_classes`, sinon `Accept: text/event-stream` renvoie `406`.
- **`ERR-004` (Render Free bloque SMTP 25/465/587)** : en prod Render Free, utiliser l'API HTTPS Brevo v3 (`BrevoApiEmailBackend` + `BREVO_API_KEY` `xkeysib-...`, jamais la clé SMTP `xsmtpsib-...`) sur le port `443`, avec erreur `502 email_delivery_error` et rollback atomique si l'envoi échoue.
- **`ERR-005` (Chat SSE orphelin & refus en prose)** : ne jamais insérer `ChatMessage(USER)` avant le succès du LLM (`_persist_turn_messages` atomique) et intercepter tout refus en prose (`_looks_like_ungrounded_refusal`) vers `REFUSAL_TEMPLATE` + `EF-23`.

## 5. Prochaine étape immédiate
- **Backend V1 + Mobile V1 + Web V1 = 100 % développés et vérifiés (`31 / 37` — 84 %)** : Render (`tchadelan-api`) + NeonDB + Brevo + Cloudinary (`35` tests verts), Mobile Flutter Atelier (`31` tests verts), et Web Next.js 16 Atelier (Vitrine + Annuaire + Consentement parental `EF-16` + Légal + Back-office `/admin` complet, `lint`/`tsc`/`build` verts).
- **Prochaine étape** : Déployer `TchadElan-web` sur **Vercel**, mettre à jour `FRONTEND_URL` / `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` sur Render, puis finaliser `V1-OPS-02` (audit sécurité & conformité mineurs) avant le pilote terrain (`V1-OPS-03`).
