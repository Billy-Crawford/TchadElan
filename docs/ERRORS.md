# Journal des Erreurs & Incidents

Tout bug non trivial, échec d'outil/build ou anomalie en production doit être consigné ici afin de ne jamais le reproduire deux fois.

## Gabarit d'entrée
```markdown
### ERR-XXX — Titre court (YYYY-MM-DD)
- **Zone** : `backend/...` | `mobile/...` | `web/...` | `infra`
- **Symptôme** : comportement observé / message d'erreur exact
- **Cause racine** : pourquoi cela s'est produit
- **Correctif** : modification appliquée
- **Non-régression** : test ou vérification ajouté(e)
```

---

## Entrées enregistrées

### ERR-001 — Redirection HTTPS 301 & `Invalid HTTP request` sous Uvicorn en local (2026-12-09)
- **Zone** : `backend/config/asgi.py`, `backend/config/wsgi.py`, `backend/manage.py`
- **Symptôme** : `GET /admin/ HTTP/1.1` → `301 Moved Permanently`, suivi de `WARNING: Invalid HTTP request received.` sur `uvicorn config.asgi:application --reload --port 8000`.
- **Cause racine** : `asgi.py` appelait `os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")` avant que `settings/base.py` ne lise `backend/.env`. Sous Uvicorn, `config.settings.prod` (`SECURE_SSL_REDIRECT = True` + `HSTS`) était donc chargé au lieu de `config.settings.dev`.
- **Correctif** : création de `config/env.py` (`load_project_dotenv()`) appelé dès l'entrée de `asgi.py`, `wsgi.py` et `manage.py` (sans écraser les variables shell existantes).
- **Non-régression** : `test_asgi_loads_dev_settings_without_https_redirect` dans `apps/accounts/tests/test_auth_api.py`.

### ERR-002 — Modèle `gemini-2.5-flash` obsolète (`404 NOT_FOUND`) & risque de fuite d'en-tête en page 500 Django (2026-12-09)
- **Zone** : `backend/apps/chat/providers.py`, `backend/apps/chat/views.py`, `backend/config/settings/base.py`, `backend/.env.example`
- **Symptôme** : lors du premier test réel sur `/api/v1/chat/conversations/{id}/ask/`, l'API Gemini a renvoyé `ClientError 404 NOT_FOUND` (`models/gemini-2.5-flash is no longer available to new users... use models/gemini-3.5-flash-lite`), provoquant une page 500 HTML Django susceptible d'afficher les variables locales HTTP (dont `x-goog-api-key`) lorsque `DEBUG=True`.
- **Cause racine** : modèle par défaut déprécié côté Google AI Studio et absence d'encapsulation `google.genai.errors.APIError` dans `GeminiAIProvider`.
- **Correctif** : passage du modèle par défaut à `gemini-3.5-flash-lite`, encapsulation de `errors.APIError` dans `AIProviderError` (HTTP `502`, `code="ai_provider_error"`) avec `raise ... from None` pour détacher la pile `httpx`, et capture propre dans le flux SSE (`/ask-stream/`) en `event: error`.
- **Non-régression** : `test_gemini_api_error_returns_safe_502_without_leaking_secrets` dans `apps/chat/tests/test_chat_api.py`.

### ERR-003 — HTTP 406 Not Acceptable sur `/ask-stream/` avec `Accept: text/event-stream` (2026-12-09)
- **Zone** : `backend/apps/chat/views.py`, `mobile/lib/features/chat/data/chat_repository.dart`
- **Symptôme** : l'app Flutter affiche `"L'en-tête Accept n'a pas pu être satisfaite"` lors de l'envoi d'une question sur `/api/v1/chat/conversations/{id}/ask-stream/`.
- **Cause racine** : DRF négocie le type MIME avant d'entrer dans `ChatAskStreamView.post()` ; par défaut seuls `JSONRenderer`/`BrowsableAPIRenderer` étaient déclarés, provoquant un rejet `406` lorsque le client envoyait `Accept: text/event-stream`.
- **Correctif** : ajout de `EventStreamRenderer` (`media_type = "text/event-stream"`) + `JSONRenderer` sur `ChatAskStreamView` et envoi côté mobile de `Accept: text/event-stream, application/json`.
- **Non-régression** : `test_ask_stream_accepts_text_event_stream_header_and_429_json` dans `apps/chat/tests/test_chat_api.py`.

### ERR-004 — `500 TimeoutError` sur `/api/v1/auth/register/` en production Render Free (SMTP port 587 bloqué) (2026-12-10)
- **Zone** : `backend/config/email_backends.py`, `backend/config/settings/prod.py`, `backend/apps/accounts/services.py`, `backend/render.yaml`
- **Symptôme** : `POST /api/v1/auth/register/` échoue sur Render Free en HTTP 500 avec `TimeoutError: timed out` dans les logs ASGI lors de l'envoi du mail d'activation.
- **Cause racine** : les Web Services gratuits de Render bloquent tout trafic sortant sur les ports SMTP (`25`, `465`, `587`) pour lutter contre le spam ; `EmailBackend` SMTP vers `smtp-relay.brevo.com:587` expire jusqu'au timeout. De plus, `send_mail()` n'était pas encapsulé en `502` JSON propre.
- **Correctif** : implémentation de `BrevoApiEmailBackend` (`POST https://api.brevo.com/v3/smtp/email` en HTTPS port `443` via `BREVO_API_KEY`, sans nouvelle dépendance, avec `raise ... from None` sans fuite de clé ni PII), bascule prioritaire dans `prod.py` et `render.yaml`, et capture propre en `502 email_delivery_error` (rollback transactionnel atomique) dans `create_and_send_verification_token()` + ajout explicite du code d'activation mobile dans le mail.
- **Non-régression** : `test_brevo_api_email_backend_sends_https_and_hides_secret`, `test_prod_settings_prefers_brevo_api_over_smtp` (`apps/backoffice/tests/test_deploy_config.py`) et `test_register_email_delivery_failure_returns_502_and_rolls_back_user` (`apps/accounts/tests/test_auth_api.py`).

### ERR-005 — Message élève orphelin sans réponse IA & refus en prose non routé vers `EF-23` (2026-12-29)
- **Zone** : `backend/apps/chat/services.py`, `backend/apps/chat/views.py`, `mobile/lib/features/chat/presentation/chat_screen.dart`
- **Symptôme** : constaté lors des retours terrain v1 (`Retour_livrables_plateforme_orientation.pdf`) — une question apparaît dans le fil sans réponse après coupure ou échec SSE, et un refus rédigé en prose sans `[HORS_BASE]` peut suggérer une filière de substitution au lieu d'enregistrer en `EF-23`.
- **Cause racine** : `_prepare_rag_turn()` persistait le `ChatMessage(USER)` avant le calcul d'embedding et la réponse LLM ; `ChatAskStreamView` ne capturait que `APIException` ; les refus en prose sans `[HORS_BASE]` n'étaient pas interceptés ; côté mobile, un flux SSE vide ne basculait pas sur `/ask/`.
- **Correctif** : persistance atomique groupée `USER + ASSISTANT` uniquement après succès (`_persist_turn_messages`), interception `_looks_like_ungrounded_refusal()` en refus strict `EF-23` (`is_refusal=True`, `citations=[]`, `replace_content` SSE), capture `Exception` générique dans `ChatAskStreamView._event_stream()`, repli automatique `/ask/` et bouton `Réessayer` dans `ChatScreen`.
- **Non-régression** : `test_steven_feedback_chat_three_cases_and_stream_failure_safety` (`apps/chat/tests/test_chat_api.py`) et test repli/retry (`mobile/test/features/chat/chat_screen_test.dart`).
