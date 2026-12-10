# Guide de Déploiement Gratuit — TchadElan Backend (Option A)

Architecture V1 à **0 €/mois** sans carte bancaire :
- **Base PostgreSQL + `pgvector`** : **NeonDB** (Free, région Europe / Frankfurt)
- **Serveur API ASGI + SSE** : **Render** (Web Service Free, région Frankfurt)
- **E-mails transactionnels (activation & accord parental `EF-16`)** : **Brevo API HTTPS v3** (Free 300 mails/jour)
- **Stockage fichiers & médias** : **Cloudinary** (Free 25 crédits/mois)

---

## Étape 1 — NeonDB (Base de données PostgreSQL + pgvector)
1. Créer un compte gratuit sur **neon.tech** et créer le projet **`tchadelan`**.
2. Choisir la région **Europe (Frankfurt — `aws-eu-central-1`)**.
3. Dans l'onglet **SQL Editor** de Neon, exécuter :
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
4. Copier la chaîne de connexion **Pooled** (`Connection string` avec `?sslmode=require`).

## Étape 2 — Cloudinary (Stockage médias)
1. Créer un compte gratuit sur **cloudinary.com**.
2. Sur le Dashboard, copier l'URL **`CLOUDINARY_URL`** (format `cloudinary://API_KEY:API_SECRET@CLOUD_NAME`).

## Étape 3 — Brevo API HTTPS v3 (E-mails gratuits, port 443)
*(Render Free bloque les ports SMTP `25`, `465` et `587` ; on utilise donc l'API HTTP transactionnelle Brevo sur HTTPS port `443`, avec le même quota gratuit de 300 mails/jour.)*
1. Créer un compte gratuit sur **brevo.com**.
2. Menu **Senders, Domains & Dedicated IPs** → ajouter et vérifier ton e-mail expéditeur (ex. `billy6joecobra@gmail.com`).
3. Menu **SMTP & API → onglet API Keys** *(pas l'onglet SMTP !)* → cliquer **Generate a new API key** et copier la clé (elle commence par `xkeysib-...`) :
   - `BREVO_API_KEY` = ta clé API (`xkeysib-...`)
   - `DEFAULT_FROM_EMAIL` = `TchadElan <ton-email-verifie@gmail.com>`

## Étape 4 — Render (Web Service Free)
1. Pousser d'abord les derniers commits de `backend/` sur GitHub (`Billy-Crawford/TchadElan`).
2. Sur **dashboard.render.com** → **New + → Blueprint** (ou **Web Service** connecté au dépôt `TchadElan`, branche `main`, région **Frankfurt**).
3. Renseigner les variables marquées `sync: false` dans `render.yaml` :
   - `DATABASE_URL` = URL Pooled NeonDB
   - `CLOUDINARY_URL` = URL Cloudinary
   - `GEMINI_API_KEY` = ta clé Google AI Studio
   - `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL` = clé API et expéditeur vérifié Brevo
   - `ALLOWED_HOSTS` = `.onrender.com`
   - `CORS_ALLOWED_ORIGINS` = `http://localhost:3000` (à compléter avec l'URL Next.js quand le Web sera déployé)
   - `CSRF_TRUSTED_ORIGINS` = `https://<ton-service>.onrender.com`
   - `FRONTEND_URL` = `https://<ton-service>.onrender.com`
4. Render lance automatiquement `./build.sh` (`collectstatic`, `migrate`, `seed_v1_catalog`), démarre `uvicorn` et vérifie `/api/health/`.

## Étape 5 — Initialisation unique de NeonDB depuis ton Mac (sans shell payant Render)
Le plan gratuit Render n'inclut pas de terminal interactif. Exécute une seule fois depuis `backend/` en ciblant `DATABASE_URL` de NeonDB :
```bash
DATABASE_URL="postgres://..." .venv/bin/python manage.py createsuperuser
DATABASE_URL="postgres://..." .venv/bin/python manage.py reindex_knowledge
```

## Étape 6 — Connecter l'app Flutter Mobile sans câble USB
Depuis `mobile/` (avec ton Samsung Note 9 sur réseau Wi-Fi ou 4G) :
```bash
flutter run --dart-define=API_BASE_URL=https://<ton-service>.onrender.com
```
*(Note : après 15 min sans trafic, le plan Render Free met ~45–55 s au premier appel pour se réveiller ; les timeouts mobiles ont été réglés à 60 s / 65 s.)*
