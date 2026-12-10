# Registre des Décisions d'Architecture (ADR)

Toutes les décisions structurantes (stack, architecture, sécurité, périmètre) sont consignées ici avec leur contexte et leurs conséquences.

---

## ADR-001 — Socle d'agents économe en tokens (Progressive Disclosure + Napkin local)
- **Date** : `2026-12-08`
- **Statut** : Accepté
- **Contexte** : L'utilisateur souhaite bénéficier des bonnes pratiques de ~16 skills/outils (`ponytail`, `Napkin`, `claude-mem`, `awesome-design-md`, `skill-creator`, `superpowers`, `TDD`, `clean code`, `code reviewer`, `AI/ML`, `context7`, `python patterns`, `Frontend`, `Debugging`, `Security Auditor`) sans gaspiller de tokens ni charger des daemons ou instructions redondantes.
- **Décision** :
  1. Un seul fichier `AGENTS.md` concis (< 5 KB) toujours actif.
  2. **10 skills non redondants** sous `.agents/skills/` exploités via le chargement progressif natif d'Antigravity.
  3. Remplacement de `claude-mem` par une mémoire locale Markdown légère (`docs/NAPKIN.md` + `TASKS.md` + `CHANGELOG.md` + `ERRORS.md` + `DECISIONS.md`), sans daemon ni coût de résumé automatique.
  4. Ajout du MCP `context7` (`https://mcp.context7.com/mcp`) pour lire des documentations exactes à la demande.
- **Conséquences** : Empreinte contextuelle minimale au démarrage des sessions, traçabilité complète dans Git.

## ADR-002 — Répartition des plateformes (Mobile Élève/Parent + Web Partenaires/Admin/Vitrine)
- **Date** : `2026-12-08`
- **Statut** : Accepté (détails V1/V2/V3 à co-valider dans `docs/PRODUCT_SCOPE.md`)
- **Contexte** : Le CDC v2 proposait une PWA unique en Phase 1, tandis que le porteur souhaite explicitement une expérience **Mobile** pour les élèves (et potentiellement les parents) et un portail **Web** pour les écoles partenaires (en plus du back-office et de la vitrine). Les maquettes Stitch (`stitch-project-2026-10-30/`) couvrent déjà V1+V2+V3.
- **Décision** :
  1. Dédier `mobile/` à l'application Mobile (Élève en V1 ; Parent en V1/V2 selon cadrage).
  2. Dédier `web/` au site vitrine SSR, au back-office admin (V1) et à l'espace écoles partenaires (V2).
  3. Traiter les 30 écrans Stitch comme des croquis de vision et filtrer strictement chaque écran par version V1/V2/V3 avant implémentation.
- **Conséquences** : Nécessite de fixer rapidement la stack Mobile (Flutter vs React Native/Expo) et Web (ex. Next.js) via `ADR-003` tout en gardant un backend API unique (`monolithe modulaire`).

## ADR-003 — Stack technique & séquence d'implémentation (Backend-first)
- **Date** : `2026-12-08`
- **Statut** : Accepté
- **Contexte** : Le porteur a tranché la stack cible et la séquence de développement après validation de la V1 : terminer tout le backend avant d'entamer le mobile, cibler Android entrée de gamme en mobile dédié, et préparer le web pour la vitrine, l'admin et les futurs partenaires.
- **Décision** :
  1. **Backend (`backend/`)** : **Django** (monolithe modulaire d'apps Django) + **Django REST Framework (`DRF`)** + **`drf-spectacular`** (schéma OpenAPI) + **PostgreSQL / `pgvector`** + **ASGI** (pour le streaming SSE du chat IA). Vérifier la compatibilité Python 3.12/3.13 vs 3.14 lors de l'initialisation du venv.
  2. **Mobile (`mobile/`)** : **Flutter**, optimisé Android d'entrée de gamme et cache hors-ligne (`EF-18`).
  3. **Web (`web/`)** : **Next.js + TypeScript + Tailwind CSS** (site vitrine SSR, back-office admin V1, espace partenaires V2).
  4. **Parents en V1** : consentement parental tracé uniquement en V1 ; espace Famille/Parent complet reporté en V2.
  5. **Séquence d'exécution** : terminer et valider intégralement le **Backend V1** (tests, sécurité, schéma OpenAPI, évaluation RAG) avant de démarrer l'application Flutter.
- **Conséquences** : Le backend devient le contrat de vérité unique (via OpenAPI) pour Flutter et Next.js ; `.agents/skills/python-backend-patterns/SKILL.md` et `docs/ARCHITECTURE.md` sont alignés sur Django/DRF.

## ADR-004 — Périmètre V1 verrouillé, Auth gratuite et stratégie LLM/Embeddings
- **Date** : `2026-12-08`
- **Statut** : Accepté
- **Contexte** : Le porteur a validé l'absence d'espace Écoles en V1 (Option A), une authentification à coût nul en V1 avec e-mail vérifié par activation et numéro de téléphone validé, la langue française seule et un test RIASEC court en V1, ainsi que l'isolement complet du backend dans `backend/`.
- **Décision** :
  1. **Espace Écoles (Option A)** : reporté en V2 ; transmission manuelle par le back-office en V1 (`EF-25`), mais tables `School`, `PartnerContract` et `ContactRequest` (avec double confirmation) conçues dès le schéma V1 pour zéro migration cassante.
  2. **Auth gratuite V1 (`EF-04`)** : connexion par e-mail ou téléphone + mot de passe, sans OTP SMS payant. E-mail vérifié par lien d'activation signé (Mailpit en dev ; offre gratuite Brevo/Resend en prod). Téléphone validé au format réel E.164 (`+235` via `phonenumbers`) et unique, avec champ `phone_verified_at` prêt pour un futur OTP en V2.
  3. **Langue & Test V1** : Français seul en V1 ; test d'orientation **RIASEC court** (18–24 questions adaptées au contexte tchadien).
  4. **Stratégie LLM & Embeddings** : interfaces découplées `LLMProvider` / `EmbeddingProvider` + `MockProvider` pour tests CI hors-ligne. Fournisseur recommandé pour le lancement : **Google Gemini API (Google AI Studio — tier gratuit sans CB)** (`gemini-embedding-001` à 768 dims MRL + modèle Flash), compatible protection des mineurs car **0 PII élève transmise au LLM** (bascule Pay-as-you-go / Zero Data Training ou fallback Groq possible sans toucher au code métier).
  5. **Socle Backend isolé** : tout le code vit dans `backend/` (`Python 3.12.12`, `Django 5.2 LTS`, `DRF`, `drf-spectacular`, `psycopg[binary]`, `pgvector`, `ASGI`, `backend/docker-compose.yml` pour PostgreSQL+pgvector et Mailpit).
- **Conséquences** : Le développement du Backend V1 peut démarrer immédiatement sur un contrat clair (`docs/BACKEND_V1_SPEC.md`) et à coût d'infrastructure nul en phase pilote initiale.

## ADR-005 — Architecture Mobile Flutter V1 & Design System *N'Djamena Horizon*
- **Date** : `2026-12-09`
- **Statut** : Accepté
- **Contexte** : Le Backend V1 est 100 % complété, audité et validé en conditions réelles. Il faut amorcer `mobile/` pour un test physique sur Samsung Galaxy Note 9 et les smartphones Android d'entrée de gamme au Tchad (faible bande passante, stockage limité).
- **Décision** :
  1. **Dépôt autonome `mobile/`** : code Flutter isolé dans `mobile/` (dépôt GitHub dédié `TchadElan-mobile.git`), `minSdk = 23`.
  2. **Packages minimaux (YAGNI, APK léger)** : `flutter_riverpod` (état & DI), `go_router` (`StatefulShellRoute.indexedStack` 5 onglets + garde JWT), `dio` (refresh JWT `QueuedInterceptorsWrapper` + support futur SSE `ResponseType.stream`), `flutter_secure_storage` (jetons chiffrés Keystore/Keychain) et `shared_preferences` (cache JSON léger `EF-18`).
  3. **Design System *N'Djamena Horizon*** : implémenté dans `lib/core/theme/` et `lib/core/widgets/` (`#F8FAFC`, `#1E3A8A`, `#F59E0B`, cibles tactiles ≥ 48px, point indicateur ambre actif sur les 5 onglets).
- **Conséquences** : Socle modulaire (`lib/core/` + `lib/features/`) prêt pour le branchement incrémental de `V1-MOB-02` à `V1-MOB-07` sans dépendance lourde ni génération de code bloquante.

## ADR-006 — Hébergement gratuit V1 (Render + NeonDB + Brevo SMTP + Cloudinary)
- **Date** : `2026-12-10`
- **Statut** : Accepté
- **Contexte** : L'utilisateur souhaite tester l'app mobile sur son Samsung Note 9 sans câble USB et préparer le branchement du Web Next.js à coût nul, tout en évitant la suppression après 30 jours des bases PostgreSQL gratuites de Render.
- **Décision** :
  1. **Base PostgreSQL + `pgvector`** : **NeonDB** (tier gratuit persistant, région Europe/Frankfurt, `CONN_MAX_AGE=0`, `CONN_HEALTH_CHECKS=True`).
  2. **API ASGI + SSE** : **Render Web Service Free** (`render.yaml`, `build.sh`, `uvicorn --proxy-headers`, `WhiteNoise`, `SECURE_PROXY_SSL_HEADER`).
  3. **E-mails transactionnels** : **Brevo SMTP** (300 e-mails/jour gratuits sans CB pour l'activation et l'accord parental `EF-16`).
  4. **Médias & fichiers** : **Cloudinary** via `config.storage.CloudinaryMediaStorage` (HTTPS forcé, activé uniquement si `CLOUDINARY_URL` ou les clés sont renseignées).
  5. **Mobile** : relèvement des timeouts par défaut dans `AppConfig` (`60s` / `65s`) pour absorber le réveil Render Free (~50s après 15 min d'inactivité).
- **Conséquences** : Déploiement complet à 0 €/mois pour tests et démos ; bascule directe vers VPS Hetzner ou Render Starter possible dès le pilote lycées sans changer le code.
