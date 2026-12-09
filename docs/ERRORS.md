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
