# Design System — N'Djamena Horizon

Source d'origine : [turn-001-NDjamena_Horizon.md](../stitch-project-2026-10-30/Orientation_Lyce_Tchad_10575025213567724623/design-systems/turn-001-NDjamena_Horizon.md) (croquis Stitch *CapOrientation Tchad* / *TchadAvenir IA*).

## 1. Personnalité & Principes
- **Positionnement** : autorité académique rassurante + optimisme accessible pour les lycéens tchadiens (Seconde à Terminale).
- **Clarté avant densité** : priorité au scan rapide, cibles tactiles généreuses (≥ 48px), confort sur smartphones Android d'entrée de gamme.
- **Contraintes réseau (CDC v2)** : pages légères (< 3 s sur connexion mobile lente), streaming des réponses du chat, consultation hors ligne des fiches déjà ouvertes (`EF-18`).

## 2. Palette & Surfaces
| Rôle | Token / Valeur | Usage |
|---|---|---|
| Canvas / Fond (Niveau 0) | `#F8FAFC` | Arrière-plan des pages, groupes statiques |
| Surface Carte (Niveau 1) | `#FFFFFF` + bord `#F1F5F9` | Cartes filières, fiches, panneaux |
| Primaire (Confiance) | `#1E3A8A` (Indigo profond) / `#172554` (pressed) | CTA principaux, onglets actifs, en-têtes |
| Secondaire / Action | `#F59E0B` (Ambre solaire) / `#D97706` (pressed) | CTA clés (*Lancer mon test*), point d'onglet actif |
| Accent Focus / Lien | `#2563EB` (Bleu royal) | Bordure focus (2px), CTA secondaires |
| Texte principal / secondaire | `#1E293B` / `#64748B` / `#94A3B8` | Titres, descriptions, icônes neutres |
| Bordure neutre | `#E2E8F0` | Chips inactifs, séparateurs |
| Statut Admis / Éligible | `#047857` sur `#ECFDF5` | Pastille + point vert 6px |
| Statut En attente | `#B45309` sur `#FFFBEB` | En attente, analyse en cours |
| Statut Validé / Complet | `#1D4ED8` sur `#EFF6FF` | Dossier validé, complet |

## 3. Grilles & Breakpoints
- **Mobile (< 640px)** : 1 colonne, marge `16px`, espacement `16px` (`space-md`), hauteur tactile min `48px`.
- **Tablette (640px – 1024px)** : 2 colonnes (`gutter: 16px`, `margin: 24px`) ; chat avec panneau latéral de conversations.
- **Desktop (≥ 1024px)** : conteneur centré max `1140px` (ou rail de navigation vertical à gauche pour les portails Web Partenaires / Admin).

## 4. Élévations & Composants clés
- **Hiérarchie à 5 niveaux** : Niveau 0 plat (`#F8FAFC`), Niveau 1 carte (`#FFFFFF`, ombre légère `rgba(30,41,59,0.04)`), Niveau 2 carte active/survolée (ombre teintée indigo `rgba(30,58,138,0.06)`), Niveau 3 contrôles flottants & Bottom Tab Bar, Niveau 4 modales & bottom drawers.
- **Boutons** : forme pilule ou `rounded-2xl`, min-height `48px`, feedback `scale(0.98)` au clic. CTA urgent ambre (`#F59E0B`) avec texte `#1E293B` ; CTA primaire indigo (`#1E3A8A`) texte blanc.
- **Champs de saisie** : hauteur `48px`, `rounded-xl` (`12px`), fond `#F8FAFC` au repos → `#FFFFFF` avec contour `2px solid #2563EB` au focus.
- **Bottom Tab Bar Mobile (5 onglets)** : *Accueil*, *Chat IA*, *Débouchés*, *Dossiers*, *Profil* — texte `10px`, inactif `#94A3B8`, actif `#1E3A8A` + point ambre `#F59E0B` sous l'icône.
- **Cartes Filières** : badge série requise (*Série C / D*), titre `#1E293B`, résumé court, pied de carte (durée/niveau + indicateur de demande).
