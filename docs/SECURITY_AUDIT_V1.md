# Audit Sécurité & Conformité V1 — Backend TchadElan

- **Date** : `2026-12-08`
- **Périmètre** : `backend/config/`, `accounts`, `profiles`, `knowledge`, `orientation`, `contacts`, `backoffice`, `chat`.
- **Référentiel** : OWASP Top 10 API + exigences protection des mineurs / LLM / neutralité du CDC v2.

## 1. Contrôles vérifiés

| Domaine | Contrôle en place | Preuve / Localisation |
|---|---|---|
| **Secrets & Env** | Aucun secret commité ; `.env` ignoré par `.gitignore` ; clé test isolée. | `backend/.gitignore`, `backend/.env.example` |
| **Auth & Brute-force** | JWT courts (30 min) + rotation + blacklist logout ; `ScopedRateThrottle` (`auth`: 10/min) ; anti-énumération sur `resend-verification`. | `config/settings/base.py`, `apps/accounts/views.py` |
| **RBAC & Anti-IDOR** | Permissions explicites (`IsStudent`, `IsContentEditor`, `IsAdminRole`, `IsSuperAdmin`) ; querysets filtrés par `request.user` sur profil, sessions RIASEC, demandes de contact et conversations ; blocage auto-rétrogradation `super_admin`. | `apps/accounts/permissions.py`, `apps/orientation/views.py`, `apps/contacts/views.py`, `apps/chat/views.py` |
| **Protection Mineurs** | Calcul `is_minor` depuis `birth_date` ; blocage strict (`400 parental_consent_required`) de transmission admin sans `ParentalConsent` validé (`GRANTED`, jeton SHA-256 + IP + TTL 7j). | `apps/contacts/services.py`, `test_contacts_api.py` |
| **Confidentialité LLM (0 PII)** | `to_anonymized_llm_context()` exclut nom/prénom/email/tél/ville/lycée/dob ; `strip_pii_from_text()` masque e-mails & téléphones dans les questions avant appel LLM et avant stockage `EF-23` ; `UnansweredQuestion` n'a aucune FK élève. | `apps/profiles/models.py`, `apps/chat/services.py`, `test_chat_api.py` |
| **RAG Strict & Injection** | Indexation limitée à `PUBLISHED` & `verified_at <= 18 mois` ; blocage prompt-injection dans `SYSTEM_PROMPT` (`<SOURCES_VERIFIEES>` vs `<QUESTION_ELEVE>`) ; citations vérifiées obligatoires ; refus + `EF-23` hors base ; plafond quotidien `429`. | `apps/chat/indexing.py`, `apps/chat/services.py`, `test_rag_eval_100.py` |
| **Neutralité** | Classement RIASEC et annuaire public/RAG strictement indépendants de `is_partner` et `PartnerContract`. | `apps/knowledge/views.py`, `apps/orientation/services.py`, `test_orientation_api.py` |
| **Prod Hardening** | `SECURE_SSL_REDIRECT`, `HSTS`, cookies sécurisés, `X-Content-Type-Options: nosniff`, logs JSON structurés avec `X-Request-ID` sans PII. | `config/settings/prod.py`, `config/logging.py` |

## 2. Points résiduels à finaliser avant mise en production publique
- `V1-OPS-02` / `V1-OPS-04` : valider avec un juriste le texte final des CGU / consentement parental (droit tchadien + RGPD Europe) et activer la facturation Pay-as-you-go Gemini (*Zero Data Training*) lors du passage pilote large.
- Configurer un fournisseur SMTP transactionnel gratuit (Brevo/Resend) dans les variables d'environnement de production.

**Verdict V1 Backend** : **0 constat bloquant / 0 constat majeur non mitigé**.
