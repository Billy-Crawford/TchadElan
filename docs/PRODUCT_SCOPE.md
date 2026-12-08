# Périmètre Produit — V1 / V2 / V3 (Vivant)

> Statut : **Base de travail à co-valider** (issue du Cahier des charges v2 d'octobre 2026 + orientation multi-plateforme définie avec le porteur).

## 1. Répartition des plateformes (confirmée)
- **Application Mobile** : cœur produit pour les **élèves** (et potentiellement un espace **parents** selon arbitrages V1/V2).
- **Portail Web** : **Site vitrine public (SSR)**, **Back-office admin** (équipe/porteur) et **Espace Écoles Partenaires**.
- **Maquettes Stitch** (`stitch-project-2026-10-30/`) : croquis d'exploration visuelle couvrant V1+V2+V3 ; servent de référence UI mais **ne dictent pas le périmètre de la V1**.

## 2. Découpage cible par version (à affiner ensemble)

### V1 — Validation & Cœur produit
Objectif : prouver que les lycéens utilisent le conseiller IA, lui font confiance et demandent une mise en relation.
- **Mobile Élève** : inscription/connexion téléphone ou courriel (`EF-04`), profil évolutif Seconde→Terminale (`EF-10`, `EF-15`), test d'orientation (`EF-11`), fiches filières & métiers avec zone et niveau de confiance (`EF-12`, `EF-13`), chat Conseiller IA RAG strict avec citations + refus hors base (`EF-14`), demande de contact avec consentement explicite + consentement parental si mineur (`EF-16`). *Souhaitables* : guides dossier (`EF-17`), cache hors ligne des fiches ouvertes (`EF-18`).
- **Web Vitrine** (sans connexion) : présentation du projet et règles de neutralité (`EF-01`), annuaire des établissements partenaires ou non (`EF-02`). *Souhaitable* : actualités (`EF-03`).
- **Web Back-office Admin** : gestion éditoriale centralisée `brouillon → vérifié → publié` (`EF-20`), gestion établissements (`EF-21`, `EF-22`), file des questions sans réponse `EF-23`, tableau de bord stats (`EF-24`), journal des demandes de contact (`EF-25`), RBAC admin (`EF-26`).
- **Base de connaissances V1 (proposition CDC v2 à valider)** : 15–20 filières phares, ~60 métiers, Tchad (obligatoire) + 3–5 pays d'Afrique + 2–3 pays d'Europe. Transmission des demandes aux écoles gérée manuellement via le back-office en V1.

### V2 — Partenaires, Familles & Enseignants
- **Web Écoles Partenaires** : espace établissement (lecture/suivi des candidatures reçues, statut, calcul/suivi des commissions ; publication finale toujours validée par le porteur selon le CDC v2, ou à co-arbitrer).
- **Mobile / Espace Parent** : suivi du dossier de l'enfant et résumé partagé par l'élève (selon décision Mobile dédié vs vue intégrée).
- **Web Enseignants / Conseillers pédagogiques** : comptes enseignants et espaces de classe.
- **Services** : extension de la base de connaissances, relecture humaine des dossiers de candidature.

### V3 — Extension & Monétisation avancée
- **Offre Premium & Mentorat** : accompagnement personnalisé, mentorat pros/anciens élèves, paiement (notamment Mobile Money).
- **Institutionnel** : tableaux de bord consolidés pour le Ministère de l'Éducation et les ONG partenaires.

## 3. Décisions ouvertes à trancher avant de coder (CDC v2 §15 + écarts Stitch)
| # | Sujet | Options / Proposition | Statut |
|---|---|---|---|
| 1 | Stack Mobile | **Flutter** (`ADR-003`) | Validé (`ADR-003`) |
| 2 | Stack Web (Vitrine + Admin + Partenaires) | **Next.js + TypeScript + Tailwind CSS** (`ADR-003`) | Validé (`ADR-003`) |
| 3 | Stack Backend | **Django + DRF + PostgreSQL/pgvector + ASGI** (`ADR-003`) | Validé (`ADR-003`) |
| 4 | Place des Parents (V1 vs V2) | Consentement parental tracé en V1 ; espace Parent complet en V2 | Validé (`ADR-003`) |
| 5 | Espace Écoles Partenaires | **Option A (`ADR-004`)** : pas de portail en V1 (modèle DB prêt) ; portail V2 | Validé (`ADR-004`) |
| 6 | Auth V1 (`EF-04`) | Gratuite sans OTP SMS : e-mail activé + tél validé E.164 (`ADR-004`) | Validé (`ADR-004`) |
| 7 | Méthode du test d'orientation | **RIASEC court** (18–24 questions adaptées Tchad) | Validé (`ADR-004`) |
| 8 | Langues V1 | **Français seul** en V1 (Arabe en V2/V3) | Validé (`ADR-004`) |
| 9 | Fournisseur LLM & Embeddings | Google Gemini API (tier gratuit AI Studio) derrière adaptateur | Proposé (`ADR-004`) |
| 10 | Base de connaissances initiale | Liste exacte des 15–20 filières, 60 métiers, pays Afrique/Europe | À trancher |
| 11 | Responsable recherche & vérification base | Qui alimente et vérifie dès le mois 1 | À trancher |
| 12 | Modèle de commission & contrat | Taux, fait générateur, double confirmation, délais | À trancher |
| 13 | Conformité mineurs (juridique) | Validation texte légal consentement parental (Tchad + RGPD) | À trancher |
| 14 | Objectifs à 12 mois & budget LLM | Cibles CDC (3 000 élèves) et plafond quotidien messages | À trancher |
| 15 | Site vitrine (manquant dans Stitch) | Maquetter `EF-01`–`EF-03` avant dev Web | À trancher |
