# Guide Technique IA & RAG Strict — TchadElan

Ce guide explique le fonctionnement complet du conseiller d'orientation IA (`backend/apps/chat/`) et la procédure pas à pas pour activer votre clé gratuite **Google Gemini API**.

---

## 1. Architecture de la partie IA (`apps/chat/`)

Le conseiller ne répond **jamais « de mémoire »** : il fonctionne en **RAG strict** (*Retrieval-Augmented Generation*), réparti en 5 modules complémentaires.

```text
Fiche publiée (< 18 mois)
        │  [indexing.py]
        ▼
  KnowledgeChunk (PostgreSQL + pgvector 768 dims, index HNSW)
        ▲
        │  CosineDistance (neutre, 0 bonus partenaire)
        │
Question élève ─▶ [services.py]
   1. Quota quotidien (DailyChatUsage -> 429 si dépassé)
   2. Masquage e-mail/tél (strip_pii_from_text)
   3. Détection détresse -> redirection adulte de confiance
   4. Profil anonyme (to_anonymized_llm_context : 0 PII)
   5. Recherche pgvector (seuil RAG_SIMILARITY_THRESHOLD)
        ├── Aucun chunk >= seuil ─▶ Refus poli + file EF-23 (0 appel LLM)
        └── Chunks trouvés ───────▶ GeminiAIProvider (prompt cloisonné)
                                        └─▶ Citations obligatoires + SSE
```

### Rôle de chaque fichier

1. **[`apps/chat/models.py`](../apps/chat/models.py)** — Stockage PostgreSQL & `pgvector` :
   - `KnowledgeChunk` : segments de texte indexés avec leur vecteur de **768 dimensions** (`VectorField(dimensions=768)`) et l'index **HNSW cosine** créé dans [`0002_pgvector_hnsw.py`](../apps/chat/migrations/0002_pgvector_hnsw.py).
   - `ChatConversation` & `ChatMessage` : historique des échanges, `citations` JSON, drapeaux `is_refusal` / `flagged_distress`, tokens, coût estimé et latence.
   - `UnansweredQuestion` (`EF-23`) : questions sans réponse stockées **sans aucune PII ni clé étrangère vers l'élève**.
   - `DailyChatUsage` : plafond quotidien de messages par élève.

2. **[`apps/chat/providers.py`](../apps/chat/providers.py)** — Patron Adaptateur (`AIProvider`) :
   - Le code métier appelle 3 méthodes génériques : `embed()`, `generate()` et `generate_stream()`.
   - `GeminiAIProvider` : s'appuie sur le SDK officiel `google-genai` (`gemini-embedding-001` en 768 dims + `gemini-3.5-flash-lite` à `temperature=0.1`).
   - `MockAIProvider` : simulateur déterministe sans réseau utilisé par `pytest` et le harnais d'évaluation à 0 FCFA.

3. **[`apps/chat/indexing.py`](../apps/chat/indexing.py)** — Indexation gouvernée :
   - `reindex_knowledge_base()` parcourt `Program`, `Career` et `School`.
   - N'indexe **que** les fiches où `is_rag_eligible == True` (`published` **et** `verified_at` ≤ 18 mois).
   - Découpe chaque fiche (informations générales + un segment par zone `TCHAD`, `AFRICA`, `EUROPE`), calcule son embedding (`task_type="RETRIEVAL_DOCUMENT"`) et désactive automatiquement les fiches dépubliées ou expirées.

4. **[`apps/chat/services.py`](../apps/chat/services.py)** — Les 8 étapes d'une réponse RAG (`ask_counselor` / `ask_counselor_stream`) :
   1. Contrôle du quota quotidien (`429 daily_chat_quota_exceeded`).
   2. Masquage des e-mails et téléphones dans la question (`strip_pii_from_text`).
   3. Détection de détresse (`detect_distress`) avec redirection bienveillante sans appeler le LLM.
   4. Extraction du profil sans PII via `profile.to_anonymized_llm_context()` (uniquement classe, série, matières fortes, intérêts, budget max, mobilité).
   5. Recherche sémantique neutre (`CosineDistance` sur `pgvector` en prod/dev, cosine Python sur SQLite en tests).
   6. Porte anti-hallucination : si aucun extrait n'atteint `RAG_SIMILARITY_THRESHOLD`, le LLM n'est pas appelé → refus explicite + enregistrement dans `UnansweredQuestion` (`EF-23`).
   7. Prompt système cloisonné (`<PROFIL_ANONYME>`, `<SOURCES_VERIFIEES>`, `<QUESTION_ELEVE>`) bloquant les tentatives de prompt-injection.
   8. Vérification/ajout automatique du pied de citations (`_ensure_citations_footer`) et sauvegarde des métriques.

5. **[`apps/chat/views.py`](../apps/chat/views.py)** — Endpoints API :
   - Élève : `POST /api/v1/chat/conversations/{id}/ask/` (JSON) et `/ask-stream/` (streaming progressif **SSE** : `event: delta` → `event: citations` → `event: done`).
   - Admin : `POST /api/v1/admin/chat/reindex/` et `GET/PATCH /api/v1/admin/unanswered-questions/` (`EF-23`).

---

## 2. Pas à pas : ajouter votre clé Gemini gratuite et tester en réel

> **Sécurité** : ne commitez **jamais** votre clé API dans Git et ne la partagez pas. Elle doit rester uniquement dans `backend/.env` (ignoré par `.gitignore`).

### Étape 1 — Créer une clé API gratuite (Google AI Studio)
1. Rendez-vous sur [Google AI Studio — API Keys](https://aistudio.google.com/apikey) avec votre compte Google.
2. Cliquez sur **Create API key** (créez un projet si demandé) sans renseigner de carte bancaire.
3. Copiez la clé générée (elle commence par `AIza...`).

### Étape 2 — Configurer `backend/.env`
Dans `backend/.env`, vérifiez ou ajoutez les variables suivantes :

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=COLLER_VOTRE_CLE_ICI
GEMINI_CHAT_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
RAG_SIMILARITY_THRESHOLD=0.66
CHAT_DAILY_MESSAGE_LIMIT=20
```

*(Conseil : avec les embeddings réels `gemini-embedding-001`, un seuil calibré à `0.66` filtre efficacement le hors-sujet en conditions réelles. Ajustez-le si besoin en observant `max_similarity` dans `ChatMessage`.)*

### Étape 3 — Appliquer les migrations PostgreSQL (`pgvector`)
Depuis `backend/` (avec Docker Desktop lancé et `docker compose up -d` actif) :

```bash
.venv/bin/python manage.py migrate
```

### Étape 4 — Démarrer le serveur ASGI local
```bash
.venv/bin/uvicorn config.asgi:application --reload --port 8000
```

### Étape 5 — Publier une fiche test et l'indexer dans `pgvector`
1. Ouvrez Django Admin (`http://localhost:8000/admin/`) et connectez-vous avec votre compte Super Admin.
2. Dans **Base de Connaissances → Programs → Ajouter**, créez par exemple *Génie Civil & BTP* avec :
   - `Status` : `published`
   - `Verified at` : cliquez sur *Maintenant*
   - `Sources` : `[{"label": "MESRI Tchad 2026", "type": "official"}]`
   - `Outlets by zone` : `{"tchad": ["Conducteur de travaux", "Ingénieur BTP"], "africa": ["Chef de chantier"]}`
3. Dans un autre terminal (depuis `backend/`), lancez l'indexation vectorielle :

```bash
.venv/bin/python manage.py reindex_knowledge
```

### Étape 6 — Tester dans Swagger (`http://localhost:8000/api/docs/`)
1. Créez un compte élève via `POST /api/v1/auth/register/`.
2. Récupérez le jeton d'activation dans **Mailpit** (`http://localhost:8025`) et validez sur `POST /api/v1/auth/verify-email/`.
3. Connectez-vous sur `POST /api/v1/auth/login/`, copiez `access` et cliquez sur **Authorize** (`Bearer <access_token>`).
4. Créez une conversation (`POST /api/v1/chat/conversations/`), puis testez sur `POST /api/v1/chat/conversations/{id}/ask/` :
   - **Question en base** : *"Quels sont les débouchés en Génie Civil au Tchad ?"* → réponse Gemini sourcée avec date de vérification.
   - **Question hors base** : *"Combien coûte un billet d'avion pour Tokyo ?"* → `is_refusal: true` et question enregistrée dans `UnansweredQuestion` (`EF-23`).
