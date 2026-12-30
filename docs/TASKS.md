# Liste des Tâches — Orientation Tchad

**Avancement global : 32 / 37 tâches terminées (86 %)**

> Règle : cocher `[x]` dès qu'une tâche est implémentée et **vérifiée**, et mettre à jour le compteur ci-dessus.

---

## Phase 0 — Socle d'ingénierie & Cadrage (8 / 8)
- [x] `P0-01` Parcourir et analyser la note de présentation, le CDC v2 et les maquettes Stitch
- [x] `P0-02` Initialiser Git, `.gitignore`, `AGENTS.md`, les 10 skills `.agents/skills/` et le MCP `context7`
- [x] `P0-03` Mettre en place la documentation vivante (`TASKS`, `CHANGELOG`, `ERRORS`, `DECISIONS`, `NAPKIN`, `DESIGN`, `PRODUCT_SCOPE`, `ARCHITECTURE`)
- [x] `P0-04` Co-valider le périmètre exact V1 / V2 / V3 et le statut de l'espace Écoles en V1 (`ADR-004` : Option A)
- [x] `P0-05` Arbitrer la stack technique (`Django + PostgreSQL/pgvector`, `Flutter`, `Next.js + TS + Tailwind`) et créer `ADR-003`
- [x] `P0-06` Confirmer le fournisseur LLM gratuit (`Gemini API`) et verrouiller les choix V1 (`ADR-004`)
- [x] `P0-07` Concevoir le modèle de données PostgreSQL + pgvector et le contrat API v1 (`docs/BACKEND_V1_SPEC.md`)
- [x] `P0-08` Structurer le socle `backend/` (Django 5.2 LTS, Docker pgvector+Mailpit, `pytest-django`, `ruff`, `.env.example`)

## V1 — Backend Monolithe Modulaire (9 / 9)
> **Priorité 1 (`ADR-003`)** : terminer et valider intégralement tout le Backend V1 (tests, sécurité, OpenAPI, eval RAG) **avant** de démarrer l'application Mobile Flutter et le Web Next.js.

- [x] `V1-BE-01` Socle Django + DRF + `drf-spectacular` + PostgreSQL/`pgvector` + ASGI + logs JSON structurés + `pytest-django`
- [x] `V1-BE-02` Module `accounts` (`EF-04`, `EF-26`) : inscription e-mail/tél + mdp, activation e-mail gratuite, validation E.164, JWT, RBAC, CGU
- [x] `V1-BE-03` Module `profiles` (`EF-10`, `EF-15`) : profil élève évolutif, snapshots annuels, statut mineur & contexte LLM sans PII
- [x] `V1-BE-04` Module `orientation_test` (`EF-11`) : questionnaire (ex. RIASEC adapté) et moteur de recommandation neutre
- [x] `V1-BE-05` Module `knowledge` (`EF-02`, `EF-12`, `EF-13`, `EF-20`, `EF-21`, `EF-22`) : fiches filières/métiers/établissements, workflow `brouillon→vérifié→publié`, niveaux de confiance & fraîcheur 12/18 mois
- [x] `V1-BE-06` Module `contacts` (`EF-16`, `EF-25`) : demande de contact, preuve de consentement élève/parent, journal admin
- [x] `V1-BE-07` Module `chat` (`EF-14`, `EF-23`) : indexation pgvector, RAG strict sans PII, citations obligatoires, refus + file `EF-23`, plafond quotidien & suivi coûts
- [x] `V1-BE-08` Module `admin` (`EF-24`, `EF-26`) : KPIs (inscriptions, tests, questions, demandes de contact), revue hebdo conversations
- [x] `V1-BE-09` Harnais d'évaluation RAG ≥ 100 questions (seuil ≥ 95 % fondé, 0 % invention critique) + audit sécurité OWASP

## V1 — Application Mobile Élève (7 / 7)
- [x] `V1-MOB-01` Socle Mobile + Design System **Atelier** (Clair par défaut + Sombre, titres serif) + dock `Menu` modal & pilule Conseiller IA
- [x] `V1-MOB-02` Écrans Auth (`EF-04`) & Onboarding / Test d'orientation (`EF-10`, `EF-11`)
- [x] `V1-MOB-03` Dashboard Élève (progression profil, accès Chat IA, filières recommandées)
- [x] `V1-MOB-04` Chat Conseiller IA (streaming, suggestions, affichage sources + date vérif, gestion refus/quota)
- [x] `V1-MOB-05` Annuaire & Fiches Filières/Métiers/Établissements (`EF-12`, `EF-13`) + cache hors-ligne (`EF-18`)
- [x] `V1-MOB-06` Demandes de contact avec consentement explicite (`EF-16`), suivi des demandes et guides dossier (`EF-17`)
- [x] `V1-MOB-07` Profil élève évolutif, historique d'orientation (`EF-15`), sélecteur Clair/Sombre/Système & tests `360×640` (`31` tests verts)

## V1 — Web (Site Vitrine & Back-office Admin) (5 / 5)
- [x] `V1-WEB-01` Socle Web SSR (pages légères, SEO, accessibilité)
- [x] `V1-WEB-02` Site Vitrine public (`EF-01`–`EF-03`) : présentation, règles de neutralité, annuaire public établissements, actualités + validation parentale `EF-16` (`/parent-consent`)
- [x] `V1-WEB-03` Back-office Admin : éditeur & validation des fiches (`EF-20`–`EF-22`) et gestion des établissements
- [x] `V1-WEB-04` Back-office Admin : file des questions sans réponse (`EF-23`) et journal des demandes de contact (`EF-25`)
- [x] `V1-WEB-05` Back-office Admin : tableau de bord métriques (`EF-24`), coûts LLM et gestion des comptes admin (`EF-26`)

## V1 — Contenu, Sécurité & Pilote (3 / 4)
- [x] `V1-OPS-01` Constitution et vérification de la base initiale (20 filières, 26 métiers, 18 écoles, 8 guides — Tchad + Afrique + Europe) via `seed_v1_catalog`
- [x] `V1-OPS-02` Audit sécurité complet + revue conformité données mineurs (Tchad + RGPD) + déploiement cloud/test
- [ ] `V1-OPS-03` Pilote terrain dans 3 à 5 lycées de N'Djamena (2–3 mois) et mesure des indicateurs
- [x] `V1-OPS-04` Rédiger et publier les CGU, Politique de confidentialité (mineurs), Mentions légales et Charte de neutralité

## V2 & V3 — Roadmap ultérieure (0 / 4)
- [ ] `V2-01` Portail Web Écoles Partenaires (suivi candidatures, statut, commissions ; règles éditoriales à valider)
- [ ] `V2-02` Espace Famille / Parent (suivi dossiers, consentement, synthèse financière) & Espaces Enseignants/Classes
- [ ] `V3-01` Offre Premium & Mentorat (paiement Mobile Money)
- [ ] `V3-02` Tableaux de bord institutionnels (Ministère de l'Éducation & ONG)
