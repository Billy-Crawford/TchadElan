# Architecture Technique (Vivante)

> Dernière mise à jour : `2026-12-08` — État : **Cadrage technique acté (`ADR-003`)** (dossiers `backend/` et `mobile/` prêts à être initialisés après verrouillage final du périmètre V1).

## 1. Vue d'ensemble cible
Architecture **monolithe modulaire** (CDC v2 §12) adaptée à une petite équipe, évolutive sans refonte de quelques centaines à quelques dizaines de milliers d'élèves :

```text
+--------------------+     +-----------------------------+
| App Mobile Flutter |     | Portail Web Next.js + TS    |
| (Élève V1,         |     | + Tailwind (Vitrine SSR,    |
|  Parent V2)        |     |  Admin V1, Partenaires V2)  |
+---------+----------+     +--------------+--------------+
          |      HTTPS / JSON / SSE       |
          +---------------+---------------+
                          v
        +-----------------------------------+
        |   Backend API (Django + DRF       |
        |   + drf-spectacular + ASGI)       |
        |  - accounts    - knowledge        |
        |  - profiles    - contacts         |
        |  - orientation - chat (RAG)       |
        |  - backoffice (stats, audit, RBAC)|
        +-----------------+-----------------+
                          |
          +---------------+---------------+
          v                               v
+-------------------+           +-------------------+
| PostgreSQL        |           | Fournisseur LLM   |
| + pgvector        |           | (API externe,     |
| (données + index) |           |  0 PII transmise) |
+-------------------+           +-------------------+
```

## 2. Arborescence & Séquence de livraison V1
- `AGENTS.md` : charte d'ingénierie toujours active.
- `.agents/skills/` : 10 skills spécialisés chargés à la demande.
- `docs/` : documentation vivante, tâches, décisions, erreurs et changelog.
- `backend/` : monolithe modulaire **Django + DRF + `drf-spectacular` + ASGI + PostgreSQL/`pgvector`** (`ADR-003`).
- `mobile/` : application mobile **Flutter** (Élève V1 ; Parent V2).
- `web/` *(à créer)* : **Next.js + TypeScript + Tailwind CSS** (site vitrine SSR, back-office admin V1, espace partenaires V2).
- `stitch-project-2026-10-30/` : maquettes HTML de référence et design system *N'Djamena Horizon*.

### Séquence d'exécution V1 (`ADR-003`)
1. **Backend Django V1 complet** : apps modulaires, tests `pytest-django`, audit sécurité, schéma OpenAPI (`drf-spectacular`) et évaluation RAG (≥ 100 questions) validés.
2. **Application Mobile Flutter (Élève)** : branchée sur le contrat OpenAPI vérifié.
3. **Portail Web Next.js** : site vitrine SSR + back-office admin.

## 3. Flux critique : Conseiller IA (RAG strict)
1. L'élève envoie une question via l'app mobile.
2. Le module `chat` vérifie le quota journalier élève et extrait **uniquement** les attributs non nominatifs du profil (`classe`, `serie`, `matieres_fortes`, `centres_interet`, `budget`, `mobilite`).
3. Recherche hybride/vectorielle dans `pgvector` sur les chunks de fiches `publié` et vérifiées depuis moins de 18 mois.
4. Si aucun passage ne dépasse le seuil de pertinence : réponse de refus explicite + insertion dans la file `EF-23` (sans appel LLM génératif de substitution).
5. Sinon : génération streaming avec prompt strict, contrôle post-génération de présence des citations (`fiche + date de vérification`), journalisation métriques (latence, tokens, coût, sans PII).

## 4. Flux critique : Gouvernance éditoriale (CDC v2 §9)
- Circuit unique des fiches : `brouillon → vérifié → publié` avec `verified_at`, `verifier_name`, `confidence_level` (`eleve` | `moyen` | `faible`) et `sources`.
- Revalidation requise tous les 12 mois ; alerte élève > 12 mois ; exclusion automatique du RAG > 18 mois.
