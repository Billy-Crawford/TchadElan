"""Peuplement idempotent du catalogue V1 TchadElan (filières, métiers, écoles, guides)."""

from __future__ import annotations

from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.knowledge.models import (
    Career,
    ConfidenceLevel,
    EditorialStatus,
    GeographicZone,
    GuideCategory,
    GuideResource,
    Program,
    School,
    SchoolProgram,
)


def _programs_seed() -> list[dict[str, object]]:
    return [
        {
            "slug": "medecine-generale",
            "title": "Médecine Générale",
            "level": "Doctorat d'État (7 ans)",
            "duration_years": 7,
            "summary": (
                "Formation médicale complète : anatomie, physiologie, sémiologie, "
                "pathologies, stages hospitaliers au CHU et médecine de santé publique."
            ),
            "admission_requirements": (
                "Baccalauréat série D ou C avec mention et concours/sélection sur dossier "
                "(excellentes notes en SVT, Chimie et Physique)."
            ),
            "compatible_series": ["D", "C"],
            "key_subjects": ["SVT", "Chimie", "Physique", "Français"],
            "riasec_codes": ["I", "S"],
            "indicative_cost_min_fcfa": 100000,
            "indicative_cost_max_fcfa": 1800000,
            "outlets_by_zone": {
                "tchad": [
                    "Médecin généraliste en CHU ou hôpital provincial",
                    "Médecin chef de district sanitaire",
                    "Médecin de santé publique / ONG humanitaires",
                ],
                "africa": [
                    "Praticien hospitalier",
                    "Spécialisation DES (pédiatrie, gynécologie, chirurgie)",
                ],
                "europe": [
                    "Praticien via équivalence (EVC) ou master recherche biomédicale",
                ],
            },
            "market_tension_by_zone": {
                "tchad": "Très forte demande (besoin national critique en médecins)",
                "africa": "Forte demande en zone rurale et spécialités",
                "europe": "Forte demande sous réserve de procédure d'équivalence",
            },
            "sources": [
                {
                    "label": "Référentiel FSSH Université de N'Djamena & Ministère de la Santé",
                    "type": "official",
                }
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "pharmacie",
            "title": "Pharmacie & Sciences Biomédicales",
            "level": "Doctorat d'État / Licence-Master",
            "duration_years": 6,
            "summary": (
                "Étude du médicament, chimie thérapeutique, pharmacologie, biologie "
                "médicale, contrôle qualité et gestion d'officine."
            ),
            "admission_requirements": (
                "Baccalauréat D ou C solide en Chimie, SVT et Physique ; sélection sur "
                "dossier ou concours d'entrée en faculté des sciences de la santé."
            ),
            "compatible_series": ["D", "C"],
            "key_subjects": ["Chimie", "SVT", "Physique", "Mathématiques"],
            "riasec_codes": ["I", "C", "S"],
            "indicative_cost_min_fcfa": 150000,
            "indicative_cost_max_fcfa": 2000000,
            "outlets_by_zone": {
                "tchad": [
                    "Pharmacien d'officine",
                    "Pharmacien inspecteur / Centrale Pharmaceutique",
                    "Responsable laboratoire d'analyses biomédicales",
                ],
                "africa": [
                    "Cadre industrie pharmaceutique (Sénégal, Maroc, Côte d'Ivoire)",
                    "Pharmacien hospitalier",
                ],
                "europe": ["Chercheur ou cadre réglementaire pharmaceutique"],
            },
            "market_tension_by_zone": {
                "tchad": "Forte demande en officines et contrôle qualité",
                "africa": "Demande régulière dans les pôles pharmaceutiques régionaux",
                "europe": "Débouchés en R&D et industrie sous équivalence",
            },
            "sources": [
                {"label": "Référentiel MESRI Tchad & CAMES Pharmacie 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "sciences-infirmieres",
            "title": "Sciences Infirmières & Sage-Femme",
            "level": "Licence professionnelle (3 ans)",
            "duration_years": 3,
            "summary": (
                "Soins infirmiers généraux, santé maternelle et néonatale, urgences, "
                "vaccination et gestion des centres de santé."
            ),
            "admission_requirements": (
                "Baccalauréat D, C ou A4 (selon école) avec concours national ou "
                "sélection sur dossier et entretien."
            ),
            "compatible_series": ["D", "C", "A4"],
            "key_subjects": ["SVT", "Français", "Chimie"],
            "riasec_codes": ["S", "R", "C"],
            "indicative_cost_min_fcfa": 120000,
            "indicative_cost_max_fcfa": 750000,
            "outlets_by_zone": {
                "tchad": [
                    "Infirmier(ère) Diplômé(e) d'État (IDE)",
                    "Sage-femme d'État",
                    "Coordinateur santé communautaire (ONG / OMS / UNICEF)",
                ],
                "africa": ["Cadre de santé hospitalier", "Infirmier spécialisé"],
                "europe": ["Infirmier en santé publique (après validation d'acquis)"],
            },
            "market_tension_by_zone": {
                "tchad": "Insertion rapide dans le public, privé et ONG",
                "africa": "Forte demande en soins primaires",
                "europe": "Pénurie forte mais procédure d'équivalence requise",
            },
            "sources": [
                {"label": "Ministère de la Santé Publique Tchad & ENASS 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "genie-civil-btp",
            "title": "Génie Civil & BTP",
            "level": "Licence / Diplôme d'Ingénieur (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Conception et réalisation d'ouvrages : bâtiments, routes, ponts, "
                "hydraulique urbaine, béton armé, topographie et gestion de chantier."
            ),
            "admission_requirements": (
                "Baccalauréat scientifique C, D ou technique E avec de solides bases en "
                "Mathématiques et Physique."
            ),
            "compatible_series": ["C", "D", "E"],
            "key_subjects": ["Mathématiques", "Physique", "Dessin technique"],
            "riasec_codes": ["R", "I", "E"],
            "indicative_cost_min_fcfa": 250000,
            "indicative_cost_max_fcfa": 1900000,
            "outlets_by_zone": {
                "tchad": [
                    "Conducteur de travaux BTP",
                    "Ingénieur génie civil et infrastructures routières",
                    "Ingénieur hydraulicien",
                ],
                "africa": [
                    "Chef de projet ouvrages d'art (2iE / Afrique de l'Ouest et Centrale)",
                    "Ingénieur contrôle qualité matériaux",
                ],
                "europe": ["Ingénieur structure BIM", "Ingénieur travaux publics"],
            },
            "market_tension_by_zone": {
                "tchad": "Forte demande sur les projets d'infrastructures et d'eau",
                "africa": "Marché très actif dans la construction et l'énergie",
                "europe": "Forte tension de recrutement en BIM et génie urbain",
            },
            "sources": [{"label": "Référentiel TchadElan MESRI & 2iE 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "ingenierie-informatique",
            "title": "Ingénierie Informatique & Réseaux",
            "level": "Licence / Master / Ingénieur (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Algorithmique, développement logiciel web et mobile, bases de données, "
                "administration systèmes Linux et architectures réseaux télécoms."
            ),
            "admission_requirements": (
                "Baccalauréat C, D, E ou G2 (selon établissement). Concours d'entrée "
                "exigé pour l'ENASTIC."
            ),
            "compatible_series": ["C", "D", "E", "G"],
            "key_subjects": ["Mathématiques", "Informatique", "Physique", "Anglais"],
            "riasec_codes": ["I", "R", "C"],
            "indicative_cost_min_fcfa": 150000,
            "indicative_cost_max_fcfa": 1600000,
            "outlets_by_zone": {
                "tchad": [
                    "Développeur logiciel et applications mobiles",
                    "Administrateur systèmes et réseaux (banques, télécoms, ONG)",
                    "Ingénieur télécommunications",
                ],
                "africa": [
                    "Développeur full-stack / fintech",
                    "Architecte cloud et réseaux",
                ],
                "europe": ["Ingénieur logiciel", "Ingénieur DevOps / Cloud"],
            },
            "market_tension_by_zone": {
                "tchad": "Forte croissance dans les banques, télécoms et services publics",
                "africa": "Marché dynamique dans les hubs tech (Dakar, Abidjan, Kigali)",
                "europe": "Forte demande sur profils expérimentés",
            },
            "sources": [
                {"label": "ENASTIC N'Djamena & Enquête Numérique Tchad 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "data-ia-cybersecurite",
            "title": "Data Science, IA & Cybersécurité",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Statistiques appliquées, analyse de données massives, apprentissage "
                "automatique, sécurité des systèmes d'information et audit cyber."
            ),
            "admission_requirements": (
                "Baccalauréat C, D ou E avec excellent niveau en Mathématiques et "
                "logique algorithmique."
            ),
            "compatible_series": ["C", "D", "E"],
            "key_subjects": ["Mathématiques", "Informatique", "Anglais"],
            "riasec_codes": ["I", "C"],
            "indicative_cost_min_fcfa": 350000,
            "indicative_cost_max_fcfa": 2500000,
            "outlets_by_zone": {
                "tchad": [
                    "Analyste sécurité SI (banques et opérateurs télécoms)",
                    "Data analyst pour projets santé / ONG / finance",
                ],
                "africa": [
                    "Ingénieur cybersécurité SOC",
                    "Data scientist dans les fintechs et télécoms",
                ],
                "europe": ["Ingénieur IA / MLOps", "Consultant cybersécurité"],
            },
            "market_tension_by_zone": {
                "tchad": "Niche à haute valeur dans le secteur bancaire et télécoms",
                "africa": "Très forte tension sur les compétences cybersécurité",
                "europe": "Marché très porteur en IA et sécurité",
            },
            "sources": [
                {"label": "ENASTIC & Référentiel CAMES Numérique 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "energies-renouvelables",
            "title": "Énergies Renouvelables & Électricité",
            "level": "Licence / Ingénieur (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Électrotechnique, dimensionnement photovoltaïque solaire, mini-réseaux "
                "ruraux, efficacité énergétique et maintenance industrielle."
            ),
            "admission_requirements": (
                "Baccalauréat C, D ou E avec maîtrise de la Physique et des Mathématiques."
            ),
            "compatible_series": ["C", "D", "E"],
            "key_subjects": ["Physique", "Mathématiques", "Électrotechnique"],
            "riasec_codes": ["R", "I"],
            "indicative_cost_min_fcfa": 200000,
            "indicative_cost_max_fcfa": 1850000,
            "outlets_by_zone": {
                "tchad": [
                    "Ingénieur ou technicien supérieur solaire photovoltaïque",
                    "Responsable exploitation réseaux électriques / mini-grids",
                ],
                "africa": [
                    "Chef de centrale solaire",
                    "Ingénieur électrification rurale",
                ],
                "europe": ["Ingénieur efficacité énergétique", "Chef de projet smart grid"],
            },
            "market_tension_by_zone": {
                "tchad": "Priorité nationale stratégique (très fort potentiel solaire)",
                "africa": "Forte demande via bailleurs et projets d'électrification",
                "europe": "Croissance soutenue liée à la transition énergétique",
            },
            "sources": [
                {"label": "Stratégie Énergie Tchad & Institut 2iE 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "genie-petrolier-mines",
            "title": "Génie Pétrolier, Géologie & Mines",
            "level": "Licence / Ingénieur (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Géosciences, forage, exploitation des hydrocarbures et ressources "
                "minières, raffinage, sécurité industrielle et impact environnemental."
            ),
            "admission_requirements": (
                "Baccalauréat C, D ou E avec de très bons résultats en Physique, Chimie, "
                "SVT (géologie) et Mathématiques."
            ),
            "compatible_series": ["C", "D", "E"],
            "key_subjects": ["Physique", "Chimie", "SVT", "Mathématiques", "Anglais"],
            "riasec_codes": ["R", "I"],
            "indicative_cost_min_fcfa": 150000,
            "indicative_cost_max_fcfa": 2200000,
            "outlets_by_zone": {
                "tchad": [
                    "Ingénieur forage / production pétrolière (Bassin de Doba, Bongor)",
                    "Géologue d'exploration minière et hydrogéologue",
                    "Responsable HSE (Hygiène, Sécurité, Environnement)",
                ],
                "africa": ["Ingénieur réservoir", "Géophysicien"],
                "europe": ["Ingénieur géothermie et stockage souterrain"],
            },
            "market_tension_by_zone": {
                "tchad": "Secteur clé mais recrutement sélectif et cyclique",
                "africa": "Débouchés en Afrique centrale et de l'Ouest",
                "europe": "Reconversion vers géothermie et transition bas-carbone",
            },
            "sources": [
                {
                    "label": "Institut National Supérieur du Pétrole de Mao & MESRI",
                    "type": "official",
                }
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "architecture-urbanisme",
            "title": "Architecture & Urbanisme Durable",
            "level": "Master d'État / Licence-Master (5 ans)",
            "duration_years": 5,
            "summary": (
                "Conception architecturale bioclimatique adaptée au climat sahélien, "
                "planification urbaine, dessin CAO/DAO et gestion de l'habitat."
            ),
            "admission_requirements": (
                "Baccalauréat C, D, E ou A4 (selon école) avec portfolio ou test de "
                "dessin et perception spatiale."
            ),
            "compatible_series": ["C", "D", "E", "A4"],
            "key_subjects": ["Mathématiques", "Dessin", "Physique", "Histoire-Géo"],
            "riasec_codes": ["A", "R", "I"],
            "indicative_cost_min_fcfa": 400000,
            "indicative_cost_max_fcfa": 2400000,
            "outlets_by_zone": {
                "tchad": [
                    "Architecte maître d'œuvre",
                    "Urbaniste en collectivité territoriale",
                ],
                "africa": [
                    "Architecte bioclimatique (EAMAU Lomé, écoles du Maghreb/Sénégal)",
                ],
                "europe": ["Architecte d'État (ENSA)", "Urbaniste aménagement"],
            },
            "market_tension_by_zone": {
                "tchad": "Demande en croissance avec l'urbanisation rapide de N'Djamena",
                "africa": "Forte valorisation des profils formés en construction durable",
                "europe": "Marché concurrentiel, portfolio déterminant",
            },
            "sources": [
                {"label": "EAMAU Lomé & Référentiel Architecture Afrique 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "agronomie-elevage",
            "title": "Agronomie & Développement Rural",
            "level": "Licence / Ingénieur agronome (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Production végétale sahélienne, maîtrise de l'eau agricole, agro-écologie, "
                "transformation agroalimentaire et gestion des filières rurales."
            ),
            "admission_requirements": (
                "Baccalauréat D ou C ; sélection sur dossier ou concours des instituts "
                "agronomiques (Sarh, Abéché, Moundou)."
            ),
            "compatible_series": ["D", "C"],
            "key_subjects": ["SVT", "Chimie", "Mathématiques"],
            "riasec_codes": ["R", "I", "S"],
            "indicative_cost_min_fcfa": 100000,
            "indicative_cost_max_fcfa": 850000,
            "outlets_by_zone": {
                "tchad": [
                    "Ingénieur agronome et sécurité alimentaire (FAO, PAM, ONG)",
                    "Responsable projet irrigation et résilience climatique",
                    "Entrepreneur agro-industriel (gomme arabique, sésame, karité)",
                ],
                "africa": ["Expert chaînes de valeur agricoles"],
                "europe": ["Ingénieur agro-alimentaire ou recherche agronomique"],
            },
            "market_tension_by_zone": {
                "tchad": "Pilier économique national avec forts besoins en expertise",
                "africa": "Forte demande dans l'agrobusiness et les ONG",
                "europe": "Débouchés en agro-écologie et qualité alimentaire",
            },
            "sources": [
                {
                    "label": "IUSTA Abéché, Université de Sarh & ONAPE Tchad 2026",
                    "type": "official",
                }
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "medecine-veterinaire",
            "title": "Médecine Vétérinaire & Élevage Pastoral",
            "level": "Doctorat Vétérinaire (5 à 6 ans)",
            "duration_years": 6,
            "summary": (
                "Santé animale, prophylaxie des grands troupeaux, zootechnie, hygiène "
                "des denrées animales et valorisation des filières cuir et viande."
            ),
            "admission_requirements": (
                "Baccalauréat D ou C avec d'excellentes notes en SVT et Chimie."
            ),
            "compatible_series": ["D", "C"],
            "key_subjects": ["SVT", "Chimie", "Physique"],
            "riasec_codes": ["I", "R", "S"],
            "indicative_cost_min_fcfa": 120000,
            "indicative_cost_max_fcfa": 1400000,
            "outlets_by_zone": {
                "tchad": [
                    "Docteur vétérinaire (IRED, abattoirs, secteur pastoral)",
                    "Inspecteur sanitaire des produits animaux",
                    "Expert élevage pour programmes internationaux",
                ],
                "africa": ["Vétérinaire chercheur (EISMV Dakar)"],
                "europe": ["Vétérinaire sanitaire ou recherche (sous équivalence)"],
            },
            "market_tension_by_zone": {
                "tchad": "Secteur stratégique (2e richesse exportatrice du pays)",
                "africa": "Forte demande régionale en santé animale",
                "europe": "Pénurie de vétérinaires ruraux (équivalence exigée)",
            },
            "sources": [{"label": "IUSTA Abéché & EISMV Dakar 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "droit-affaires-fiscalite",
            "title": "Droit des Affaires & Fiscalité",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Droit commercial OHADA, droit des sociétés, fiscalité d'entreprise, "
                "droit bancaire, contrats internationaux et contentieux."
            ),
            "admission_requirements": (
                "Baccalauréat A4, G, D ou C avec excellente maîtrise du Français "
                "et esprit d'analyse juridique."
            ),
            "compatible_series": ["A4", "G", "D", "C"],
            "key_subjects": ["Français", "Histoire-Géographie", "Économie"],
            "riasec_codes": ["E", "C", "I"],
            "indicative_cost_min_fcfa": 100000,
            "indicative_cost_max_fcfa": 1100000,
            "outlets_by_zone": {
                "tchad": [
                    "Juriste d'entreprise et conformité OHADA",
                    "Conseiller fiscal et juridique",
                    "Avocat d'affaires (après CAPA) / Magistrat (ENAM)",
                ],
                "africa": ["Juriste espace OHADA / CEMAC / UEMOA"],
                "europe": ["Juriste contrats internationaux", "Compliance officer"],
            },
            "market_tension_by_zone": {
                "tchad": "Demande stable en banques, télécoms et cabinets",
                "africa": "Forte demande en droit OHADA et conformité",
                "europe": "Concurrence élevée, spécialisation Master 2 requise",
            },
            "sources": [
                {"label": "FSJP Université de N'Djamena & ERSUMA OHADA 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "droit-public-administration",
            "title": "Droit Public & Administration Publique",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Droit constitutionnel, droit administratif, finances publiques, marchés "
                "publics, décentralisation et gouvernance des collectivités."
            ),
            "admission_requirements": (
                "Baccalauréat A4, G, D ou C avec solides qualités rédactionnelles."
            ),
            "compatible_series": ["A4", "G", "D", "C"],
            "key_subjects": ["Français", "Histoire-Géographie", "Philosophie"],
            "riasec_codes": ["C", "E", "S"],
            "indicative_cost_min_fcfa": 80000,
            "indicative_cost_max_fcfa": 700000,
            "outlets_by_zone": {
                "tchad": [
                    "Administrateur civil / Inspecteur du Trésor ou des Impôts (concours ENAM)",
                    "Spécialiste passation des marchés publics",
                    "Chargé de programmes ONG / collectivités",
                ],
                "africa": ["Juriste des organisations régionales (CEMAC, UA)"],
                "europe": ["Master politiques publiques ou droit européen"],
            },
            "market_tension_by_zone": {
                "tchad": "Accès principal via concours de la fonction publique et ONG",
                "africa": "Débouchés en institutions panafricaines",
                "europe": "Débouchés en administration et secteur associatif",
            },
            "sources": [{"label": "Université de N'Djamena & ENAM Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "comptabilite-audit-finance",
            "title": "Comptabilité, Audit & Contrôle de Gestion",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Comptabilité générale et analytique SYSCOHADA révisé, audit légal et "
                "interne, contrôle budgétaire, fiscalité et gestion financière."
            ),
            "admission_requirements": (
                "Baccalauréat G2, G3, C ou D avec rigueur chiffrée et goût pour "
                "l'analyse financière."
            ),
            "compatible_series": ["G", "C", "D"],
            "key_subjects": ["Mathématiques", "Comptabilité", "Économie"],
            "riasec_codes": ["C", "E"],
            "indicative_cost_min_fcfa": 150000,
            "indicative_cost_max_fcfa": 1100000,
            "outlets_by_zone": {
                "tchad": [
                    "Auditeur financier junior en cabinet",
                    "Contrôleur de gestion / Chef comptable",
                    "Responsable administratif et financier (RAF) en ONG ou entreprise",
                ],
                "africa": ["Expert-comptable DECOFI", "Auditeur interne groupe"],
                "europe": ["Auditeur financier (DSCG)", "Contrôleur financier"],
            },
            "market_tension_by_zone": {
                "tchad": "Forte employabilité dans les ONG, banques et PME",
                "africa": "Demande constante sur profils certifiés OHADA",
                "europe": "Tension forte dans les cabinets d'audit",
            },
            "sources": [{"label": "HEC-Tchad, FSEG & Ordre ONECCA Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "banque-microfinance-economie",
            "title": "Banque, Microfinance & Sciences Économiques",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Macroéconomie, économie du développement, analyse du risque crédit, "
                "produits bancaires, inclusion financière et finance digitale mobile."
            ),
            "admission_requirements": (
                "Baccalauréat G, C, D ou A4 (option économie) avec aisance en "
                "Mathématiques appliquées et Économie."
            ),
            "compatible_series": ["G", "C", "D", "A4"],
            "key_subjects": ["Mathématiques", "Économie", "Français"],
            "riasec_codes": ["C", "E", "I"],
            "indicative_cost_min_fcfa": 120000,
            "indicative_cost_max_fcfa": 1200000,
            "outlets_by_zone": {
                "tchad": [
                    "Analyste crédit banque / microfinance",
                    "Chargé de clientèle entreprise",
                    "Économiste analyste de projets de développement",
                ],
                "africa": ["Cadre banque centrale BEAC / BCEAO", "Analyste financier"],
                "europe": ["Analyste risques bancaires", "Économiste du développement"],
            },
            "market_tension_by_zone": {
                "tchad": "Secteur bancaire et mobile money très actifs",
                "africa": "Forte demande en finance digitale et microfinance",
                "europe": "Accès concurrentiel en banque d'investissement",
            },
            "sources": [
                {"label": "FSEG Université de N'Djamena & COBAC CEMAC 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "management-entrepreneuriat",
            "title": "Management, Marketing & Entrepreneuriat",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Stratégie d'entreprise, marketing commercial et digital, gestion des "
                "ressources humaines, montage de business plan et création d'entreprise."
            ),
            "admission_requirements": (
                "Toutes séries du Baccalauréat (G, A4, D, C, E) avec motivation entrepreneuriale."
            ),
            "compatible_series": ["G", "A4", "D", "C", "E"],
            "key_subjects": ["Économie", "Français", "Mathématiques", "Anglais"],
            "riasec_codes": ["E", "S"],
            "indicative_cost_min_fcfa": 200000,
            "indicative_cost_max_fcfa": 1400000,
            "outlets_by_zone": {
                "tchad": [
                    "Chef de projet ou responsable commercial",
                    "Fondateur de PME / startup",
                    "Chargé des ressources humaines",
                ],
                "africa": ["Business developer régional", "Product manager"],
                "europe": ["Chef de produit marketing", "Consultant en management"],
            },
            "market_tension_by_zone": {
                "tchad": "Filière très demandée mais nécessité de se différencier par des stages",
                "africa": "Forte concurrence, prime aux compétences digitales",
                "europe": "Large offre de masters et alternances",
            },
            "sources": [
                {"label": "HEC-Tchad & Chambre de Commerce Tchad 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "transport-logistique-douanes",
            "title": "Transport, Logistique & Douanes",
            "level": "Licence professionnelle / Master (3 ans)",
            "duration_years": 3,
            "summary": (
                "Chaîne logistique internationale, transit corridor Douala-N'Djamena, "
                "réglementation douanière CEMAC, gestion des stocks et logistique humanitaire."
            ),
            "admission_requirements": (
                "Baccalauréat G, A4, D ou C avec organisation et goût pour le commerce "
                "international."
            ),
            "compatible_series": ["G", "A4", "D", "C"],
            "key_subjects": ["Géographie", "Économie", "Mathématiques", "Anglais"],
            "riasec_codes": ["E", "C", "R"],
            "indicative_cost_min_fcfa": 250000,
            "indicative_cost_max_fcfa": 1150000,
            "outlets_by_zone": {
                "tchad": [
                    "Logisticien humanitaire (ONG / Nations Unies)",
                    "Déclarant en douane / Agent de transit international",
                    "Responsable entrepôt et supply chain",
                ],
                "africa": ["Coordinateur corridor portuaire (Douala, Kribi, Dakar)"],
                "europe": ["Supply chain manager", "Responsable achats internationaux"],
            },
            "market_tension_by_zone": {
                "tchad": "Très forte demande due à l'enclavement et aux ONG",
                "africa": "Secteur portuaire et logistique en pleine expansion",
                "europe": "Forte demande en supply chain et e-commerce",
            },
            "sources": [
                {"label": "Référentiel TchadElan & Secteur Transit Tchad 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "communication-journalisme-digital",
            "title": "Communication, Journalisme & Médias Digitaux",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 3,
            "summary": (
                "Techniques rédactionnelles, journalisme multimédia, communication "
                "institutionnelle, community management et production audiovisuelle."
            ),
            "admission_requirements": (
                "Baccalauréat A4 ou G avec excellente expression écrite et orale "
                "en Français (et Anglais ou Arabe appréciés)."
            ),
            "compatible_series": ["A4", "G", "D"],
            "key_subjects": ["Français", "Histoire-Géographie", "Anglais", "Philosophie"],
            "riasec_codes": ["A", "S", "E"],
            "indicative_cost_min_fcfa": 120000,
            "indicative_cost_max_fcfa": 1000000,
            "outlets_by_zone": {
                "tchad": [
                    "Chargé de communication d'entreprise ou ONG",
                    "Journaliste presse / radio / web",
                    "Community manager et créateur de contenus digitaux",
                ],
                "africa": ["Consultant communication digitale", "Journaliste multimédia"],
                "europe": ["Chargé de communication corporate", "Chef de projet éditorial"],
            },
            "market_tension_by_zone": {
                "tchad": "Forte demande en communication institutionnelle et ONG",
                "africa": "Essor rapide des médias numériques",
                "europe": "Marché exigeant un solide portfolio pratique",
            },
            "sources": [
                {"label": "Université de N'Djamena (FLSH) & ENASTIC 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "sciences-education-enseignement",
            "title": "Sciences de l'Éducation & Enseignement",
            "level": "Licence / CAPES / Professorat (3 à 4 ans)",
            "duration_years": 3,
            "summary": (
                "Pédagogie, didactique des disciplines (Maths, Sciences, Lettres), "
                "psychologie de l'apprentissage et ingénierie de formation."
            ),
            "admission_requirements": (
                "Baccalauréat A4, C, D ou E selon la discipline d'enseignement visée ; "
                "concours d'entrée à l'ENS."
            ),
            "compatible_series": ["A4", "C", "D", "E", "G"],
            "key_subjects": ["Français", "Philosophie", "Mathématiques", "SVT"],
            "riasec_codes": ["S", "A"],
            "indicative_cost_min_fcfa": 60000,
            "indicative_cost_max_fcfa": 500000,
            "outlets_by_zone": {
                "tchad": [
                    "Professeur de lycée et collège (public / privé)",
                    "Spécialiste éducation en ONG (UNICEF, UNESCO)",
                    "Conseiller pédagogique",
                ],
                "africa": ["Formateur professionnel", "Concepteur pédagogique numérique"],
                "europe": ["Professeur des écoles / collèges (concours Master MEEF)"],
            },
            "market_tension_by_zone": {
                "tchad": "Besoins massifs en enseignants scientifiques et littéraires",
                "africa": "Forte demande en formation technique et edtech",
                "europe": "Pénurie importante dans le second degré",
            },
            "sources": [
                {"label": "École Normale Supérieure (ENS) N'Djamena & MENPC", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "relations-internationales-diplomatie",
            "title": "Relations Internationales, Diplomatie & Projets",
            "level": "Licence / Master (3 à 5 ans)",
            "duration_years": 5,
            "summary": (
                "Géopolitique africaine, droit international humanitaire, gestion de "
                "projets de développement, coopération multilatérale et négociation."
            ),
            "admission_requirements": (
                "Baccalauréat A4, D, C ou G avec solide culture générale, maîtrise du "
                "Français et bon niveau d'Anglais."
            ),
            "compatible_series": ["A4", "D", "C", "G"],
            "key_subjects": ["Histoire-Géographie", "Français", "Anglais", "Philosophie"],
            "riasec_codes": ["E", "S", "I"],
            "indicative_cost_min_fcfa": 180000,
            "indicative_cost_max_fcfa": 1600000,
            "outlets_by_zone": {
                "tchad": [
                    "Chargé de projets ONG internationales (UNHCR, Croix-Rouge, PAM)",
                    "Diplomate / Attaché d'ambassade (concours)",
                    "Spécialiste suivi-évaluation (MEAL)",
                ],
                "africa": ["Analyste géopolitique", "Coordinateur humanitaire régional"],
                "europe": ["Chargé de coopération internationale", "Analyste ONG"],
            },
            "market_tension_by_zone": {
                "tchad": "Très forte présence d'organisations internationales",
                "africa": "Accès compétitif exigeant bilinguisme FR/EN et stages",
                "europe": "Marché sélectif à bac+5",
            },
            "sources": [
                {"label": "IRIC Yaoundé & Université de N'Djamena 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
    ]


def _careers_seed() -> list[dict[str, object]]:
    return [
        {
            "slug": "medecin-generaliste",
            "title": "Médecin Généraliste",
            "description": (
                "Assure le diagnostic, les soins de première ligne, la prévention et "
                "le suivi médical des populations en hôpital ou centre de santé."
            ),
            "required_skills": [
                "Diagnostic clinique",
                "Gestion des urgences",
                "Écoute et éthique médicale",
                "Santé communautaire",
            ],
            "typical_employers": [
                "CHU de N'Djamena et hôpitaux provinciaux",
                "ONG médicales (MSF, Croix-Rouge)",
                "Cliniques privées",
            ],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 200 000 FCFA/mois selon statut (public/ONG/privé)",
                "africa": "500 000 à 1 800 000 FCFA/mois",
                "europe": "3 500 à 7 000 EUR/mois brut après équivalence",
            },
            "evolution_prospects": (
                "Spécialisation DES, médecin chef de district ou direction hospitalière."
            ),
            "programs": ["medecine-generale"],
            "sources": [{"label": "Ministère de la Santé Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "pharmacien-officine-industrie",
            "title": "Pharmacien",
            "description": (
                "Délivre les médicaments, contrôle leur qualité, conseille les patients "
                "et gère les laboratoires d'analyses ou dépôts pharmaceutiques."
            ),
            "required_skills": [
                "Pharmacologie et chimie",
                "Rigueur réglementaire",
                "Gestion de stocks médicaux",
            ],
            "typical_employers": [
                "Officines privées",
                "Centrale Pharmaceutique d'Achat",
                "Laboratoires et ONG",
            ],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 100 000 FCFA/mois (salarié) ; variable en officine propre",
                "africa": "500 000 à 1 600 000 FCFA/mois",
                "europe": "3 200 à 5 500 EUR/mois brut",
            },
            "evolution_prospects": "Titulaire d'officine, biologiste médical ou cadre industrie.",
            "programs": ["pharmacie"],
            "sources": [{"label": "Ordre des Pharmaciens & MESRI 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "infirmier-sage-femme",
            "title": "Infirmier(ère) / Sage-Femme d'État",
            "description": (
                "Dispense les soins quotidiens, accompagne les accouchements, gère les "
                "programmes de vaccination et assure le suivi maternel et infantile."
            ),
            "required_skills": [
                "Soins techniques infirmiers",
                "Obstétrique / santé maternelle",
                "Sang-froid et empathie",
            ],
            "typical_employers": [
                "Hôpitaux publics et centres de santé",
                "ONG humanitaires (OMS, UNICEF, ALIMA)",
                "Cliniques privées",
            ],
            "salary_ranges_by_zone": {
                "tchad": "150 000 à 550 000 FCFA/mois (plus élevé en ONG)",
                "africa": "200 000 à 600 000 FCFA/mois",
                "europe": "2 200 à 3 200 EUR/mois brut (après équivalence)",
            },
            "evolution_prospects": (
                "Surveillant de service, cadre de santé ou coordinateur projet santé."
            ),
            "programs": ["sciences-infirmieres"],
            "sources": [{"label": "Ministère de la Santé Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "ingenieur-genie-civil",
            "title": "Ingénieur Génie Civil & BTP",
            "description": (
                "Conçoit les plans de structure, calcule la résistance des matériaux et "
                "pilote la construction de routes, ponts et bâtiments."
            ),
            "required_skills": [
                "Calcul de structures (béton, acier)",
                "Logiciels CAO/DAO (AutoCAD, Revit)",
                "Gestion de chantier et budget",
            ],
            "typical_employers": [
                "Entreprises de BTP",
                "Bureaux d'études et de contrôle",
                "Ministère des Infrastructures",
            ],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 300 000 FCFA/mois",
                "africa": "500 000 à 1 800 000 FCFA/mois",
                "europe": "3 200 à 5 200 EUR/mois brut",
            },
            "evolution_prospects": "Directeur technique BTP ou fondateur de bureau d'études.",
            "programs": ["genie-civil-btp", "architecture-urbanisme"],
            "sources": [{"label": "Référentiel BTP Tchad & 2iE 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "conducteur-travaux-btp",
            "title": "Conducteur de Travaux BTP",
            "description": (
                "Organise au quotidien les équipes, les matériaux et les délais sur le "
                "chantier jusqu'à la livraison conforme de l'ouvrage."
            ),
            "required_skills": [
                "Lecture de plans",
                "Management d'équipes terrain",
                "Suivi des coûts et sécurité HSE",
            ],
            "typical_employers": ["Entreprises BTP", "Sociétés de génie rural"],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 750 000 FCFA/mois",
                "africa": "350 000 à 950 000 FCFA/mois",
                "europe": "2 800 à 4 300 EUR/mois brut",
            },
            "evolution_prospects": "Chef de chantier principal puis directeur de travaux.",
            "programs": ["genie-civil-btp"],
            "sources": [{"label": "Enquête BTP Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "developpeur-logiciel-tchad",
            "title": "Développeur Logiciel & Mobile",
            "description": (
                "Conçoit, code et maintient des applications web, mobiles et des API "
                "pour les banques, télécoms, startups et administrations."
            ),
            "required_skills": [
                "Python / Java / Dart / TypeScript",
                "Bases de données SQL",
                "Architecture API REST et sécurité",
            ],
            "typical_employers": [
                "Banques et fintechs",
                "Opérateurs télécoms (Airtel, Moov Africa)",
                "Startups tech et ESN en télétravail",
            ],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 950 000 FCFA/mois",
                "africa": "400 000 à 1 500 000 FCFA/mois",
                "europe": "3 200 à 5 500 EUR/mois brut",
            },
            "evolution_prospects": "Tech lead, architecte logiciel ou CTO.",
            "programs": ["ingenierie-informatique", "data-ia-cybersecurite"],
            "sources": [{"label": "Enquête emploi numérique Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "administrateur-reseaux-telecoms",
            "title": "Administrateur Systèmes & Réseaux",
            "description": (
                "Déploie et sécurise les serveurs, la connectivité fibre/VSAT et les "
                "infrastructures informatiques des organisations."
            ),
            "required_skills": [
                "Réseaux IP / Routage (Cisco, MikroTik)",
                "Administration Linux & Windows Server",
                "Cybersécurité de base",
            ],
            "typical_employers": [
                "Opérateurs télécoms et FAI",
                "Banques et ministères",
                "ONG internationales",
            ],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 850 000 FCFA/mois",
                "africa": "400 000 à 1 300 000 FCFA/mois",
                "europe": "2 900 à 4 600 EUR/mois brut",
            },
            "evolution_prospects": "Ingénieur infrastructure cloud ou responsable cybersécurité.",
            "programs": ["ingenierie-informatique"],
            "sources": [{"label": "ENASTIC & ADETIC Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "analyste-cybersecurite-data",
            "title": "Analyste Cybersécurité & Data",
            "description": (
                "Protège les systèmes contre les cyberattaques ou exploite les données "
                "pour orienter les décisions stratégiques."
            ),
            "required_skills": [
                "Python & statistiques",
                "Sécurité réseau & audit de vulnérabilités",
                "Visualisation de données",
            ],
            "typical_employers": ["Banques", "Télécoms", "Cabinets conseil", "ONG santé"],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 200 000 FCFA/mois",
                "africa": "550 000 à 1 900 000 FCFA/mois",
                "europe": "3 500 à 6 000 EUR/mois brut",
            },
            "evolution_prospects": "RSSI (Responsable Sécurité SI) ou Lead Data Scientist.",
            "programs": ["data-ia-cybersecurite", "ingenierie-informatique"],
            "sources": [{"label": "Référentiel CAMES & ENASTIC 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "ingenieur-energies-solaires",
            "title": "Ingénieur Énergies Renouvelables & Solaire",
            "description": (
                "Dimensionne et supervise des centrales photovoltaïques, des systèmes "
                "de pompage solaire et des mini-réseaux hybrides."
            ),
            "required_skills": [
                "Dimensionnement PV (PVsyst)",
                "Électrotechnique et stockage batterie",
                "Gestion de projet terrain",
            ],
            "typical_employers": [
                "SNE et opérateurs énergie",
                "Entreprises solaires privées",
                "ONG et bailleurs (BAD, Banque Mondiale)",
            ],
            "salary_ranges_by_zone": {
                "tchad": "300 000 à 1 100 000 FCFA/mois",
                "africa": "450 000 à 1 500 000 FCFA/mois",
                "europe": "3 100 à 4 800 EUR/mois brut",
            },
            "evolution_prospects": (
                "Directeur technique énergie ou fondateur d'installateur solaire."
            ),
            "programs": ["energies-renouvelables"],
            "sources": [{"label": "Référentiel 2iE & Énergie Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "ingenieur-petrolier-hse",
            "title": "Ingénieur Pétrolier / Mines & HSE",
            "description": (
                "Optimise l'extraction des ressources, analyse le sous-sol et veille au "
                "respect strict des normes de sécurité industrielle et environnementale."
            ),
            "required_skills": [
                "Géologie et mécanique des fluides",
                "Normes HSE",
                "Anglais technique",
            ],
            "typical_employers": [
                "Compagnies pétrolières et de raffinage",
                "Sociétés minières",
                "Bureaux d'audit environnemental",
            ],
            "salary_ranges_by_zone": {
                "tchad": "500 000 à 2 000 000 FCFA/mois",
                "africa": "700 000 à 2 500 000 FCFA/mois",
                "europe": "3 600 à 6 200 EUR/mois brut",
            },
            "evolution_prospects": (
                "Superviseur de site, expert géosciences ou consultant HSE international."
            ),
            "programs": ["genie-petrolier-mines"],
            "sources": [{"label": "INSP Mao & Secteur Extractif Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "architecte-urbaniste",
            "title": "Architecte / Urbaniste",
            "description": (
                "Dessine des bâtiments durables adaptés au climat chaud et conçoit "
                "l'aménagement des quartiers et équipements publics."
            ),
            "required_skills": [
                "Conception bioclimatique",
                "Logiciels ArchiCAD / Revit / SketchUp",
                "Réglementation urbaine",
            ],
            "typical_employers": [
                "Cabinets d'architecture",
                "Ministère de l'Aménagement",
                "Exercice libéral",
            ],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 400 000 FCFA/mois",
                "africa": "500 000 à 1 700 000 FCFA/mois",
                "europe": "2 800 à 4 800 EUR/mois brut",
            },
            "evolution_prospects": "Associé de cabinet ou urbaniste conseil international.",
            "programs": ["architecture-urbanisme"],
            "sources": [{"label": "EAMAU Lomé & Ordre Architectes 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "ingenieur-agronome",
            "title": "Ingénieur Agronome & Sécurité Alimentaire",
            "description": (
                "Améliore les rendements agricoles, conçoit des périmètres irrigués et "
                "accompagne les coopératives contre les aléas climatiques."
            ),
            "required_skills": [
                "Agronomie tropicale et sols",
                "Gestion de projets ruraux",
                "Analyse filières agroalimentaires",
            ],
            "typical_employers": [
                "Agences UN (FAO, PAM)",
                "ONG de développement rural",
                "Instituts de recherche (ITRAD) & agrobusiness",
            ],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 950 000 FCFA/mois",
                "africa": "400 000 à 1 300 000 FCFA/mois",
                "europe": "2 800 à 4 400 EUR/mois brut",
            },
            "evolution_prospects": (
                "Chef de programme sécurité alimentaire ou entrepreneur agricole."
            ),
            "programs": ["agronomie-elevage"],
            "sources": [{"label": "ITRAD & ONAPE Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "docteur-veterinaire",
            "title": "Docteur Vétérinaire",
            "description": (
                "Soigne et vaccine les cheptels bovins, ovins et camelins, contrôle "
                "l'hygiène alimentaire et appuie la filière élevage."
            ),
            "required_skills": [
                "Médecine et chirurgie animale",
                "Épidémiologie",
                "Vulgarisation pastorale",
            ],
            "typical_employers": [
                "Services vétérinaires de l'État",
                "IRED / Laboratoires",
                "ONG et cliniques vétérinaires privées",
            ],
            "salary_ranges_by_zone": {
                "tchad": "300 000 à 1 000 000 FCFA/mois",
                "africa": "450 000 à 1 400 000 FCFA/mois",
                "europe": "3 200 à 5 500 EUR/mois brut",
            },
            "evolution_prospects": "Expert santé animale FAO/OIE ou responsable laboratoire.",
            "programs": ["medecine-veterinaire"],
            "sources": [{"label": "IUSTA & EISMV Dakar 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "juriste-ohada-fiscaliste",
            "title": "Juriste d'Affaires & Fiscaliste OHADA",
            "description": (
                "Rédige les contrats commerciaux, sécurise la conformité juridique des "
                "entreprises et conseille sur la fiscalité CEMAC."
            ),
            "required_skills": [
                "Droit des sociétés OHADA",
                "Droit fiscal et social",
                "Rédaction et négociation",
            ],
            "typical_employers": [
                "Banques et compagnies d'assurance",
                "Cabinets juridiques et fiscaux",
                "Groupes télécoms et pétroliers",
            ],
            "salary_ranges_by_zone": {
                "tchad": "280 000 à 1 100 000 FCFA/mois",
                "africa": "450 000 à 1 600 000 FCFA/mois",
                "europe": "3 100 à 5 200 EUR/mois brut",
            },
            "evolution_prospects": "Directeur juridique ou avocat associé.",
            "programs": ["droit-affaires-fiscalite"],
            "sources": [{"label": "Barreau du Tchad & OHADA 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "magistrat-administrateur-public",
            "title": "Administrateur Civil / Magistrat",
            "description": (
                "Exerce des fonctions d'encadrement administratif, financier ou judiciaire "
                "au sein de l'État ou des collectivités."
            ),
            "required_skills": [
                "Droit public et finances publiques",
                "Intégrité et rigueur",
                "Rédaction administrative",
            ],
            "typical_employers": [
                "Ministères et préfectures",
                "Juridictions nationales (via ENAM)",
                "Collectivités locales",
            ],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 850 000 FCFA/mois selon grade et indemnités",
                "africa": "350 000 à 1 200 000 FCFA/mois",
                "europe": "2 800 à 4 800 EUR/mois brut",
            },
            "evolution_prospects": "Haute fonction publique ou juriste d'organisation régionale.",
            "programs": ["droit-public-administration", "droit-affaires-fiscalite"],
            "sources": [
                {"label": "ENAM Tchad & Statut Fonction Publique 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "auditeur-controleur-gestion",
            "title": "Auditeur Financier & Contrôleur de Gestion",
            "description": (
                "Vérifie la sincérité des comptes, pilote les budgets et optimise la "
                "rentabilité ou la transparence financière des projets."
            ),
            "required_skills": [
                "Normes SYSCOHADA & IFRS",
                "Excel avancé et ERP",
                "Analyse budgétaire",
            ],
            "typical_employers": [
                "Cabinets d'audit (KPMG, Deloitte, locaux)",
                "ONG internationales",
                "Grandes entreprises et banques",
            ],
            "salary_ranges_by_zone": {
                "tchad": "280 000 à 1 050 000 FCFA/mois",
                "africa": "450 000 à 1 600 000 FCFA/mois",
                "europe": "3 000 à 5 000 EUR/mois brut",
            },
            "evolution_prospects": (
                "Directeur administratif et financier (DAF) ou expert-comptable."
            ),
            "programs": ["comptabilite-audit-finance"],
            "sources": [{"label": "ONECCA Tchad & HEC-Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "analyste-credit-banquier",
            "title": "Analyste Crédit & Cadre Bancaire",
            "description": (
                "Évalue la solvabilité des PME et particuliers, monte les dossiers de "
                "financement et gère les portefeuilles clients."
            ),
            "required_skills": [
                "Analyse financière",
                "Gestion du risque",
                "Relation client et éthique bancaire",
            ],
            "typical_employers": [
                "Banques commerciales (Ecobank, CBT, SGT, Orabank)",
                "Établissements de microfinance",
                "FinTechs / Mobile Money",
            ],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 900 000 FCFA/mois",
                "africa": "400 000 à 1 400 000 FCFA/mois",
                "europe": "2 900 à 4 800 EUR/mois brut",
            },
            "evolution_prospects": "Directeur d'agence ou responsable engagements crédit.",
            "programs": ["banque-microfinance-economie", "comptabilite-audit-finance"],
            "sources": [{"label": "APBEF Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "entrepreneur-chef-projet",
            "title": "Chef de Projet / Entrepreneur",
            "description": (
                "Pilote le développement d'une activité commerciale ou d'un projet "
                "d'entreprise de l'étude de marché jusqu'à la rentabilité."
            ),
            "required_skills": [
                "Marketing et vente",
                "Gestion financière de PME",
                "Leadership et négociation",
            ],
            "typical_employers": [
                "Propre entreprise / startup",
                "PME commerciales",
                "Incubateurs et ONG d'appui",
            ],
            "salary_ranges_by_zone": {
                "tchad": "200 000 à 800 000 FCFA/mois (salarié) ; variable en indépendant",
                "africa": "350 000 à 1 200 000 FCFA/mois",
                "europe": "2 700 à 4 500 EUR/mois brut",
            },
            "evolution_prospects": "Dirigeant de PME ou directeur commercial.",
            "programs": ["management-entrepreneuriat"],
            "sources": [{"label": "Maison de la PME & HEC-Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "logisticien-humanitaire-transit",
            "title": "Logisticien Humanitaire & Transit Douane",
            "description": (
                "Organise l'acheminement, le dédouanement et le stockage des marchandises "
                "ou aides d'urgence sur les corridors régionaux."
            ),
            "required_skills": [
                "Procédures douanières CEMAC",
                "Gestion des stocks et flottes",
                "Anglais logistique",
            ],
            "typical_employers": [
                "ONG (PAM, HCR, MSF)",
                "Transitaires et transporteurs",
                "Groupes industriels",
            ],
            "salary_ranges_by_zone": {
                "tchad": "300 000 à 1 100 000 FCFA/mois (élevé en ONG)",
                "africa": "450 000 à 1 400 000 FCFA/mois",
                "europe": "2 800 à 4 500 EUR/mois brut",
            },
            "evolution_prospects": "Coordinateur logistique pays ou directeur supply chain.",
            "programs": ["transport-logistique-douanes"],
            "sources": [{"label": "Référentiel Transit & ONG Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "charge-communication-journaliste",
            "title": "Chargé de Communication / Journaliste",
            "description": (
                "Conçoit la stratégie éditoriale, rédige articles ou communiqués et "
                "anime la présence digitale des institutions et médias."
            ),
            "required_skills": [
                "Rédaction claire et vérifiée",
                "Stratégie digitale & vidéo",
                "Prise de parole en public",
            ],
            "typical_employers": [
                "Médias presse / radio / TV",
                "ONG et agences UN",
                "Grandes entreprises et agences",
            ],
            "salary_ranges_by_zone": {
                "tchad": "180 000 à 750 000 FCFA/mois",
                "africa": "300 000 à 1 000 000 FCFA/mois",
                "europe": "2 400 à 3 900 EUR/mois brut",
            },
            "evolution_prospects": "Directeur de la communication ou rédacteur en chef.",
            "programs": ["communication-journalisme-digital"],
            "sources": [{"label": "HAMA & FLSH N'Djamena 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "professeur-lycee-college",
            "title": "Professeur de Lycée / Collège",
            "description": (
                "Enseigne sa discipline (Maths, Physique, SVT, Lettres, Histoire), "
                "prépare les élèves au Baccalauréat et accompagne leur progression."
            ),
            "required_skills": [
                "Maîtrise disciplinaire",
                "Pédagogie active",
                "Patience et communication",
            ],
            "typical_employers": [
                "Ministère de l'Éducation Nationale",
                "Lycées privés",
                "Programmes éducatifs ONG",
            ],
            "salary_ranges_by_zone": {
                "tchad": "150 000 à 450 000 FCFA/mois",
                "africa": "200 000 à 600 000 FCFA/mois",
                "europe": "2 100 à 3 200 EUR/mois brut",
            },
            "evolution_prospects": "Inspecteur pédagogique, proviseur ou spécialiste edtech.",
            "programs": ["sciences-education-enseignement"],
            "sources": [{"label": "ENS N'Djamena & MENPC 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "charge-projets-coop-internationale",
            "title": "Chargé de Projets Coopération / ONG",
            "description": (
                "Conçoit, coordonne et évalue les programmes humanitaires ou de "
                "développement auprès des communautés et partenaires financiers."
            ),
            "required_skills": [
                "Gestion de cycle de projet & MEAL",
                "Bilinguisme Français / Anglais",
                "Rédaction de rapports bailleurs",
            ],
            "typical_employers": [
                "Nations Unies (PNUD, UNICEF, HCR)",
                "ONG internationales et ambassades",
            ],
            "salary_ranges_by_zone": {
                "tchad": "400 000 à 1 400 000 FCFA/mois",
                "africa": "550 000 à 1 800 000 FCFA/mois",
                "europe": "2 600 à 4 200 EUR/mois brut",
            },
            "evolution_prospects": "Chef de mission ONG ou diplomate de carrière.",
            "programs": ["relations-internationales-diplomatie", "droit-public-administration"],
            "sources": [
                {"label": "Référentiel Secteur Coopération Tchad 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "economiste-developpement",
            "title": "Économiste du Développement & Suivi-Évaluation",
            "description": (
                "Analyse les indicateurs socio-économiques, évalue l'impact des "
                "politiques publiques et conçoit des enquêtes statistiques."
            ),
            "required_skills": [
                "Économétrie et statistiques (Stata, R, Python)",
                "Analyse de données d'enquête",
                "Rédaction d'études économiques",
            ],
            "typical_employers": ["INSEED", "Banque Mondiale / BAD", "Ministères et ONG"],
            "salary_ranges_by_zone": {
                "tchad": "300 000 à 1 200 000 FCFA/mois",
                "africa": "500 000 à 1 800 000 FCFA/mois",
                "europe": "3 000 à 4 900 EUR/mois brut",
            },
            "evolution_prospects": "Économiste senior ou consultant international.",
            "programs": ["banque-microfinance-economie", "data-ia-cybersecurite"],
            "sources": [{"label": "INSEED Tchad & FSEG 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "responsable-rh",
            "title": "Responsable Ressources Humaines",
            "description": (
                "Recrute les talents, gère la paie selon le Code du travail tchadien "
                "et développe les compétences des équipes."
            ),
            "required_skills": [
                "Droit du travail tchadien & OHADA",
                "Gestion de la paie et recrutement",
                "Médiation sociale",
            ],
            "typical_employers": ["Grandes entreprises", "ONG internationales", "Banques"],
            "salary_ranges_by_zone": {
                "tchad": "250 000 à 900 000 FCFA/mois",
                "africa": "400 000 à 1 300 000 FCFA/mois",
                "europe": "2 800 à 4 600 EUR/mois brut",
            },
            "evolution_prospects": "Directeur des Ressources Humaines (DRH).",
            "programs": ["management-entrepreneuriat", "droit-affaires-fiscalite"],
            "sources": [{"label": "ONAPE & Inspection du Travail Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
        {
            "slug": "ingenieur-hydraulique",
            "title": "Ingénieur Hydraulique & Assainissement",
            "description": (
                "Conçoit les réseaux d'eau potable, forages ruraux, barrages et "
                "systèmes d'assainissement urbain."
            ),
            "required_skills": [
                "Hydrologie et mécanique des fluides",
                "SIG et modélisation réseau eau",
                "Gestion de projets WASH",
            ],
            "typical_employers": ["STE", "ONG WASH (UNICEF, Solidarités)", "Bureaux d'études"],
            "salary_ranges_by_zone": {
                "tchad": "350 000 à 1 200 000 FCFA/mois",
                "africa": "500 000 à 1 600 000 FCFA/mois",
                "europe": "3 100 à 4 800 EUR/mois brut",
            },
            "evolution_prospects": "Expert WASH international ou directeur technique hydraulique.",
            "programs": ["genie-civil-btp", "agronomie-elevage"],
            "sources": [{"label": "Ministère de l'Eau Tchad & 2iE 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
        },
        {
            "slug": "community-manager-marketing-digital",
            "title": "Spécialiste Marketing Digital",
            "description": (
                "Développe la visibilité en ligne, gère les campagnes publicitaires et "
                "anime les communautés numériques des marques."
            ),
            "required_skills": [
                "Réseaux sociaux & publicité digitale",
                "Création visuelle et copywriting",
                "Analyse d'audience",
            ],
            "typical_employers": ["Entreprises commerciales", "Télécoms", "Agences web"],
            "salary_ranges_by_zone": {
                "tchad": "150 000 à 550 000 FCFA/mois",
                "africa": "280 000 à 900 000 FCFA/mois",
                "europe": "2 400 à 3 800 EUR/mois brut",
            },
            "evolution_prospects": "Responsable marketing digital ou consultant indépendant.",
            "programs": ["communication-journalisme-digital", "management-entrepreneuriat"],
            "sources": [{"label": "Enquête Numérique Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
        },
    ]


def _schools_seed() -> list[dict[str, object]]:
    return [
        {
            "slug": "universite-ndjamena",
            "name": "Université de N'Djamena",
            "country": "Tchad",
            "city": "N'Djamena",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Première université publique du Tchad regroupant les facultés de "
                "Médecine (FSSH), Sciences Exactes (FSEA), Droit (FSJP), Économie (FSEG) "
                "et Lettres (FLSH)."
            ),
            "website": "https://www.univ-ndjamena.td",
            "admission_deadlines": (
                "Inscriptions administratives de septembre à novembre après le Bac."
            ),
            "sources": [{"label": "Annuaire officiel MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("medecine-generale", 75000, "Concours / sélection FSSH très sélective."),
                ("pharmacie", 75000, "Sélection sur dossier scientifique."),
                ("droit-affaires-fiscalite", 50000, "Inscription directe avec Bac A4/G/D/C."),
                ("droit-public-administration", 50000, "Inscription directe avec Baccalauréat."),
                ("banque-microfinance-economie", 50000, "Faculté des Sciences Économiques (FSEG)."),
                (
                    "communication-journalisme-digital",
                    50000,
                    "Faculté des Lettres et Sciences Humaines.",
                ),
            ],
        },
        {
            "slug": "enastic-ndjamena",
            "name": "ENASTIC (École Nationale Supérieure des TIC)",
            "country": "Tchad",
            "city": "N'Djamena",
            "zone": GeographicZone.TCHAD,
            "is_partner": True,
            "description": (
                "Établissement public de référence au Tchad pour l'informatique, les "
                "télécommunications, la cybersécurité et les médias numériques (campus "
                "N'Djamena et Sarh)."
            ),
            "website": "https://www.enastic.td",
            "contact_email": "admissions@enastic.td",
            "admission_deadlines": "Concours national annuel organisé entre août et octobre.",
            "sources": [{"label": "ENASTIC & MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("ingenierie-informatique", 150000, "Admission sur concours national."),
                ("data-ia-cybersecurite", 250000, "Accessible en Licence/Master après concours."),
                (
                    "communication-journalisme-digital",
                    150000,
                    "Filière multimédia & communication digitale.",
                ),
            ],
        },
        {
            "slug": "universite-adam-barka-abeche",
            "name": "Université Adam Barka d'Abéché",
            "country": "Tchad",
            "city": "Abéché",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Université publique de l'Est du Tchad reconnue pour la santé humaine, "
                "les sciences exactes, l'énergie solaire et les humanités."
            ),
            "website": "https://www.unaba.td",
            "admission_deadlines": "Ouverture des préinscriptions chaque rentrée d'octobre.",
            "sources": [{"label": "Annuaire MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("medecine-generale", 75000, "Faculté de médecine d'Abéché."),
                ("energies-renouvelables", 75000, "Pôle sciences et énergies solaires."),
                ("droit-public-administration", 50000, "Filière juridique publique."),
            ],
        },
        {
            "slug": "universite-moundou",
            "name": "Université de Moundou",
            "country": "Tchad",
            "city": "Moundou",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Pôle universitaire public du Sud-Ouest formant en sciences de gestion, "
                "droit, génie industriel et agronomie."
            ),
            "website": "https://www.univ-moundou.td",
            "admission_deadlines": "Dossiers et inscriptions de septembre à novembre.",
            "sources": [{"label": "Annuaire MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("comptabilite-audit-finance", 60000, "IUT / FSEG de Moundou."),
                ("banque-microfinance-economie", 55000, "Sciences économiques et gestion."),
                ("agronomie-elevage", 60000, "Sciences agronomiques et développement."),
            ],
        },
        {
            "slug": "universite-sarh",
            "name": "Université de Sarh",
            "country": "Tchad",
            "city": "Sarh",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Université publique du Moyen-Chari offrant des formations en "
                "agronomie, génie rural, sciences de la santé et lettres."
            ),
            "website": "https://www.univ-sarh.td",
            "admission_deadlines": (
                "Inscriptions en octobre après proclamation des résultats du Bac."
            ),
            "sources": [{"label": "Annuaire MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("agronomie-elevage", 60000, "Institut universitaire des sciences agronomiques."),
                ("sciences-infirmieres", 80000, "Filière sciences de la santé."),
            ],
        },
        {
            "slug": "iusta-abeche",
            "name": "IUSTA (Institut Universitaire des Sciences et Techniques d'Abéché)",
            "country": "Tchad",
            "city": "Abéché",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Institut public d'excellence spécialisé en élevage, médecine "
                "vétérinaire, agronomie sahélienne et génie mécanique/énergétique."
            ),
            "admission_deadlines": "Concours d'entrée chaque année en septembre.",
            "sources": [{"label": "MESRI & IUSTA Abéché 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("medecine-veterinaire", 90000, "Filière phare de santé animale et élevage."),
                ("agronomie-elevage", 90000, "Ingénierie agronomique en zone sahélienne."),
                ("energies-renouvelables", 90000, "Génie énergétique et froid."),
            ],
        },
        {
            "slug": "ens-ndjamena",
            "name": "École Normale Supérieure de N'Djamena (ENS)",
            "country": "Tchad",
            "city": "N'Djamena",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Grande école publique dédiée à la formation initiale des professeurs "
                "de lycées et collèges et des conseillers pédagogiques."
            ),
            "admission_deadlines": "Concours national organisé avant la rentrée universitaire.",
            "sources": [{"label": "MENPC & MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                (
                    "sciences-education-enseignement",
                    50000,
                    "Concours d'accès après Bac ou Licence.",
                ),
            ],
        },
        {
            "slug": "hec-tchad-ndjamena",
            "name": "HEC-Tchad (Institut Privé de Hautes Études Commerciales)",
            "country": "Tchad",
            "city": "N'Djamena",
            "zone": GeographicZone.TCHAD,
            "is_partner": True,
            "description": (
                "Établissement privé agréé MESRI reconnu pour la comptabilité, "
                "le management, la logistique et l'informatique de gestion."
            ),
            "contact_email": "orientation@hec-tchad.td",
            "admission_deadlines": (
                "Inscriptions ouvertes de juillet à novembre (sessions modulaires)."
            ),
            "sources": [
                {"label": "Liste des établissements agréés MESRI Tchad 2026", "type": "official"}
            ],
            "confidence_level": ConfidenceLevel.MEDIUM,
            "programs": [
                ("comptabilite-audit-finance", 550000, "Programme aligné SYSCOHADA."),
                ("management-entrepreneuriat", 500000, "Licence et Master professionnels."),
                ("transport-logistique-douanes", 550000, "Filière transit, corridor et douanes."),
                ("droit-affaires-fiscalite", 500000, "Droit privé des affaires."),
            ],
        },
        {
            "slug": "injs-insp-tchad",
            "name": "INSP (Institut National Supérieur du Pétrole de Mao)",
            "country": "Tchad",
            "city": "Mao",
            "zone": GeographicZone.TCHAD,
            "is_partner": False,
            "description": (
                "Institut public dédié aux métiers des hydrocarbures, de la géologie "
                "et des mines au Tchad."
            ),
            "admission_deadlines": "Concours national sélectif après Bac C, D ou E.",
            "sources": [{"label": "Annuaire MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("genie-petrolier-mines", 100000, "Recrutement sur concours national."),
            ],
        },
        {
            "slug": "2ie-ouagadougou",
            "name": "Institut International d'Ingénierie de l'Eau et de l'Environnement (2iE)",
            "country": "Burkina Faso",
            "city": "Ouagadougou",
            "zone": GeographicZone.AFRICA,
            "is_partner": True,
            "description": (
                "Grande école panafricaine accréditée CTI/CAMES formant les ingénieurs "
                "en génie civil, eau, énergie solaire et environnement, avec forte "
                "communauté d'étudiants tchadiens."
            ),
            "website": "https://www.2ie-edu.org",
            "contact_email": "admissions@2ie-edu.org",
            "admission_deadlines": (
                "Dossiers en ligne de février à juillet ; bourses d'excellence possibles."
            ),
            "sources": [{"label": "Portail officiel 2iE & CAMES 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("genie-civil-btp", 1600000, "Filière Bachelor & Ingénieur accréditée CTI."),
                ("energies-renouvelables", 1600000, "Spécialité énergie électrique et solaire."),
            ],
        },
        {
            "slug": "ucad-dakar",
            "name": "Université Cheikh Anta Diop (UCAD)",
            "country": "Sénégal",
            "city": "Dakar",
            "zone": GeographicZone.AFRICA,
            "is_partner": False,
            "description": (
                "Grande université publique d'Afrique de l'Ouest reconnue pour la "
                "médecine, la pharmacie, l'École Supérieure Polytechnique et le droit."
            ),
            "website": "https://www.ucad.sn",
            "admission_deadlines": "Candidatures étudiants étrangers de mars à juin.",
            "sources": [{"label": "Portail UCAD & CAMES 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                (
                    "medecine-generale",
                    800000,
                    "Tarif étudiants étrangers hors UEMOA à vérifier selon convention.",
                ),
                ("pharmacie", 800000, "Faculté de Médecine, Pharmacie et Odontostomatologie."),
                ("genie-civil-btp", 650000, "École Supérieure Polytechnique (ESP) sur dossier."),
                ("ingenierie-informatique", 650000, "ESP Dakar - Département Génie Informatique."),
            ],
        },
        {
            "slug": "eismv-dakar",
            "name": "EISMV de Dakar (École Inter-États des Sciences et Médecine Vétérinaires)",
            "country": "Sénégal",
            "city": "Dakar",
            "zone": GeographicZone.AFRICA,
            "is_partner": False,
            "description": (
                "Institution inter-États dont le Tchad est membre fondateur, dédiée à la "
                "formation des docteurs vétérinaires d'Afrique francophone."
            ),
            "website": "https://www.eismv.org",
            "admission_deadlines": (
                "Sélection via le MESRI / bourses nationales d'État au printemps."
            ),
            "sources": [{"label": "EISMV Dakar & MESRI Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                (
                    "medecine-veterinaire",
                    1200000,
                    "Places souvent soutenues par bourses d'État tchadiennes.",
                ),
            ],
        },
        {
            "slug": "polytechnique-yaounde",
            "name": "École Nationale Supérieure Polytechnique de Yaoundé (ENSPY)",
            "country": "Cameroun",
            "city": "Yaoundé",
            "zone": GeographicZone.AFRICA,
            "is_partner": False,
            "description": (
                "Grande école d'ingénieurs CEMAC proche du Tchad offrant génie civil, "
                "informatique, télécoms et génie industriel."
            ),
            "admission_deadlines": "Concours CEMAC / dossiers étrangers de mai à juillet.",
            "sources": [{"label": "ENSPY Yaoundé & CAMES 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
            "programs": [
                ("genie-civil-btp", 900000, "Accès sur concours ou étude de dossier zone CEMAC."),
                ("ingenierie-informatique", 900000, "Filière génie informatique."),
                ("data-ia-cybersecurite", 1000000, "Cycle ingénieur sciences des données."),
            ],
        },
        {
            "slug": "inp-hb-yamoussoukro",
            "name": "INP-HB (Institut National Polytechnique Félix Houphouët-Boigny)",
            "country": "Côte d'Ivoire",
            "city": "Yamoussoukro",
            "zone": GeographicZone.AFRICA,
            "is_partner": False,
            "description": (
                "Pôle d'excellence polytechnique africain en agronomie, mines, pétrole, "
                "génie civil, statistique et commerce."
            ),
            "website": "https://www.inphb.ci",
            "admission_deadlines": (
                "Concours internationaux et bourses d'excellence entre avril et juillet."
            ),
            "sources": [{"label": "INP-HB Yamoussoukro 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
            "programs": [
                ("genie-petrolier-mines", 1300000, "École Supérieure des Mines et Géologie."),
                ("agronomie-elevage", 1200000, "École Supérieure d'Agronomie."),
                (
                    "comptabilite-audit-finance",
                    1200000,
                    "École Supérieure de Commerce et d'Administration.",
                ),
            ],
        },
        {
            "slug": "universite-mohammed-v-rabat",
            "name": "Université Mohammed V de Rabat (via AMCI)",
            "country": "Maroc",
            "city": "Rabat",
            "zone": GeographicZone.AFRICA,
            "is_partner": False,
            "description": (
                "Grande université publique marocaine accueillant de nombreux boursiers "
                "tchadiens via la coopération bilatérale AMCI (sciences, droit, médecine, "
                "ingénierie)."
            ),
            "website": "https://www.um5.ac.ma",
            "admission_deadlines": (
                "Dépôt de dossier auprès du MESRI Tchad / AMCI entre mai et août."
            ),
            "sources": [{"label": "AMCI Maroc & MESRI Coopération Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("medecine-generale", 300000, "Accès via quota coopération boursière AMCI."),
                ("ingenierie-informatique", 300000, "Filières sciences et génie (ENSIAS/FSR)."),
                (
                    "architecture-urbanisme",
                    400000,
                    "Écoles Nationales d'Architecture via quota AMCI.",
                ),
            ],
        },
        {
            "slug": "sup-management-dakar",
            "name": "Sup'Management Dakar / Réseau CAMES",
            "country": "Sénégal",
            "city": "Dakar",
            "zone": GeographicZone.AFRICA,
            "is_partner": True,
            "description": (
                "École de management et d'ingénierie informatique accréditée CAMES "
                "accueillant des étudiants d'Afrique centrale et de l'Ouest."
            ),
            "contact_email": "admissions@supmanagement-africa.org",
            "admission_deadlines": "Admissions sur dossier de mars à octobre.",
            "sources": [{"label": "Répertoire CAMES 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.MEDIUM,
            "programs": [
                ("management-entrepreneuriat", 1200000, "Licence & MBA management."),
                ("transport-logistique-douanes", 1200000, "Bachelor & Master Supply Chain."),
                ("banque-microfinance-economie", 1200000, "Finance d'entreprise et banque."),
            ],
        },
        {
            "slug": "universites-publiques-france-campus-france",
            "name": "Universités Publiques Françaises (Campus France Tchad)",
            "country": "France",
            "city": "Multi-villes (Lyon, Toulouse, Lille, Bordeaux...)",
            "zone": GeographicZone.EUROPE,
            "is_partner": False,
            "description": (
                "Réseau des universités publiques françaises accessibles aux bacheliers "
                "tchadiens via la procédure obligatoire Études en France (DAP Blanc)."
            ),
            "website": "https://www.tchad.campusfrance.org",
            "admission_deadlines": (
                "Dossier Campus France ouvert d'octobre à décembre pour la rentrée suivante."
            ),
            "sources": [{"label": "Campus France Tchad & MESRI France 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                (
                    "ingenierie-informatique",
                    1850000,
                    "Droits différenciés Licence (2 850 EUR/an hors exonération).",
                ),
                ("droit-affaires-fiscalite", 1850000, "Licence Droit puis Master spécialisé."),
                ("banque-microfinance-economie", 1850000, "Licence Économie-Gestion."),
                (
                    "relations-internationales-diplomatie",
                    1850000,
                    "Licence Science Politique / LEA.",
                ),
            ],
        },
        {
            "slug": "iut-but-france-campus-france",
            "name": "IUT de France — Bachelor Universitaire de Technologie (BUT)",
            "country": "France",
            "city": "Multi-villes",
            "zone": GeographicZone.EUROPE,
            "is_partner": False,
            "description": (
                "Formations publiques professionnalisantes en 3 ans (Génie Civil, "
                "Informatique, GEA, Réseaux) avec stages longs en entreprise."
            ),
            "website": "https://www.tchad.campusfrance.org",
            "admission_deadlines": "Candidatures Études en France entre novembre et janvier.",
            "sources": [{"label": "Campus France Tchad 2026", "type": "official"}],
            "confidence_level": ConfidenceLevel.HIGH,
            "programs": [
                ("genie-civil-btp", 1850000, "BUT Génie Civil - Construction Durable."),
                ("ingenierie-informatique", 1850000, "BUT Informatique / Réseaux & Télécoms."),
                (
                    "comptabilite-audit-finance",
                    1850000,
                    "BUT Gestion des Entreprises et des Administrations.",
                ),
            ],
        },
    ]


def _guides_seed() -> list[dict[str, object]]:
    return [
        {
            "slug": "guide-orientation-bac-c-d",
            "title": "Que faire après un Bac C ou D au Tchad ?",
            "category": GuideCategory.GENERAL,
            "summary": (
                "Panorama des filières adaptées aux bacheliers scientifiques (Santé, "
                "Ingénierie, Informatique, Agronomie, Finance) au Tchad et à l'étranger."
            ),
            "content_markdown": (
                "### Les grands pôles après un Bac C ou D\n\n"
                "- **Santé (Bac D / C)** : Médecine Générale (7 ans), Pharmacie (6 ans), "
                "Sciences Infirmières & Sage-Femme (3 ans) à l'Université de N'Djamena, Abéché ou "
                "Dakar."
                "- **Ingénierie & Numérique (Bac C / D)** : Génie Civil & BTP, Ingénierie "
                "Informatique"
                "(ENASTIC sur concours), Énergies Renouvelables (2iE, UNABA), Data & "
                "Cybersécurité."
                "- **Agronomie & Élevage (Bac D / C)** : Agronomie et Médecine Vétérinaire (IUSTA "
                "Abéché,"
                "Sarh, EISMV Dakar), secteurs porteurs pour la sécurité alimentaire au Tchad.\n"
                "- **Gestion & Économie** : Comptabilité Audit SYSCOHADA, Banque & Finance.\n\n"
                "### Conseil clé\n"
                "Ne choisis pas uniquement selon la note du Bac : croise tes résultats en "
                "Maths/SVT/Physique"
                "avec ton profil RIASEC, le coût annuel réaliste pour ta famille et les débouchés "
                "réels."
            ),
        },
        {
            "slug": "guide-orientation-bac-a4-g",
            "title": "Que faire après un Bac A4 ou G ?",
            "category": GuideCategory.GENERAL,
            "summary": (
                "Les meilleures options pour les séries littéraires (A4) et gestion (G2/G3) : "
                "Droit, Comptabilité, Logistique, Communication, Éducation et Relations "
                "Internationales."
            ),
            "content_markdown": (
                "### Après un Bac A4 (Littéraire)\n\n"
                "- **Droit & Administration** : Droit des Affaires (OHADA), Droit Public (prépare "
                "les"
                "concours ENAM / Douanes / Trésor).\n"
                "- **Communication & Médias** : Communication, Journalisme et Médias Digitaux.\n"
                "- **Coopération & Enseignement** : Relations Internationales (bilinguisme FR/EN "
                "recommandé)"
                "et Sciences de l'Éducation (ENS N'Djamena).\n\n"
                "### Après un Bac G (G2 / G3 Gestion & Commerce)\n\n"
                "- **Comptabilité, Audit & Contrôle de Gestion (SYSCOHADA)**.\n"
                "- **Transport, Logistique & Douanes** : très demandé au Tchad (ONG et transit).\n"
                "- **Banque, Microfinance et Management** : fort potentiel si tu renforces "
                "l'Anglais et Excel."
            ),
        },
        {
            "slug": "guide-choisir-sa-filiere",
            "title": "Méthode en 4 étapes pour bien choisir sa filière",
            "category": GuideCategory.GENERAL,
            "summary": (
                "Comment arbitrer entre passion, notes scolaires, budget familial et "
                "débouchés professionnels réels sans subir la pression sociale."
            ),
            "content_markdown": (
                "### 1. Connaître tes forces (RIASEC + Matières)\n"
                "Appuie-toi sur ton profil d'intérêts RIASEC et tes 2 matières les plus solides "
                "en Terminale."
                "### 2. Vérifier la réalité du budget sur 3 à 5 ans\n"
                "Additionne frais de scolarité + transport + logement + fournitures. Une "
                "université publique"
                "(N'Djamena, Abéché, Moundou, Sarh, ENASTIC) coûte entre 50 000 et 250 000 "
                "FCFA/an, contre"
                "450 000 à 1 200 000 FCFA/an dans le privé.\n\n"
                "### 3. Vérifier la reconnaissance des diplômes\n"
                "Avant toute inscription dans un établissement privé ou à l'étranger, vérifie "
                "l'agrément"
                "officiel du **MESRI Tchad** ou l'accréditation **CAMES / CTI**.\n\n"
                "### 4. Préparer un Plan A et un Plan B\n"
                "Ne mise jamais tout sur un seul concours ou une seule demande à l'étranger."
            ),
        },
        {
            "slug": "guide-bourses-etudes-tchad-afrique-europe",
            "title": "Bourses d'études : Tchad, Maroc, Sénégal et Europe",
            "category": GuideCategory.GENERAL,
            "summary": (
                "Comment fonctionnent les principales bourses accessibles aux bacheliers "
                "tchadiens et les erreurs à éviter face aux arnaques."
            ),
            "content_markdown": (
                "### Principales voies officielles de bourses\n\n"
                "1. **Bourses nationales et bilatérales du Tchad (MESRI / DOBP)** : attributions "
                "vers"
                "le Maroc (AMCI), l'Algérie, la Tunisie, l'Égypte ou des écoles inter-États "
                "(EISMV Dakar, 2iE)"
                "selon la moyenne au Baccalauréat et l'âge.\n"
                "2. **Bourses d'excellence 2iE / UEMOA / BADEA** : sur dossier académique très "
                "solide"
                "en séries C, D et E.\n"
                "3. **France (Exonérations et Bourses Eiffel/Ambassade)** : la majorité des "
                "bourses françaises"
                "concernent plutôt le niveau **Master** ; après le Bac, certaines universités "
                "accordent une"
                "exonération partielle des frais différenciés sur critères sociaux ou "
                "d'excellence."
                "### Vigilance anti-arnaque\n"
                "Une vraie bourse officielle **ne demande jamais de frais de dossier par "
                "transfert mobile**"
                "à un intermédiaire privé. Passe uniquement par le MESRI ou Campus France."
            ),
        },
        {
            "slug": "guide-dossier-candidature-tchad",
            "title": "Pièces à préparer pour un dossier post-Bac au Tchad",
            "category": GuideCategory.CHECKLIST,
            "summary": (
                "Liste officielle des pièces administratives à anticiper dès les résultats "
                "du Baccalauréat pour l'université ou un concours."
            ),
            "content_markdown": (
                "### Checklist administrative post-Bac\n\n"
                "- **Acte de naissance** (copie intégrale récente et légalisée)\n"
                "- **Attestation de réussite ou relevé de notes du Baccalauréat** (original + 3 "
                "copies légalisées)"
                "- **Bulletins scolaires de Seconde, Première et Terminale** (indispensables pour "
                "les dossiers sélectifs)"
                "- **Certificat de nationalité tchadienne** et carte nationale d'identité (NNI)\n"
                "- **4 à 6 photos d'identité récentes** sur fond blanc\n"
                "- **Certificat médical d'aptitude** (exigé pour les écoles de santé, ENS et "
                "concours)"
                "- **Autorisation parentale** si tu as moins de 18 ans lors de l'inscription"
            ),
        },
        {
            "slug": "guide-procedure-campus-france",
            "title": "Réussir la procédure Campus France Tchad (DAP)",
            "category": GuideCategory.CHECKLIST,
            "summary": (
                "Calendrier réel, coût TCF/frais, choix des vœux et entretien pédagogique "
                "à l'Espace Campus France de N'Djamena."
            ),
            "content_markdown": (
                "### Calendrier type (à anticiper dès la Terminale)\n\n"
                "- **Octobre – Décembre** : Création du dossier sur *Études en France*, saisie "
                "des bulletins"
                "de 1ère et Terminale et choix de 3 vœux de Licence 1 (DAP) ou vœux BUT/IUT.\n"
                "- **Janvier – Mars** : Paiement des frais d'étude de dossier et **entretien "
                "pédagogique** à"
                "N'Djamena pour expliquer la cohérence de ton projet.\n"
                "- **Avril – Mai** : Réponses des universités françaises.\n"
                "- **Juin – Août** : Attestation de virement irrévocable (AVI / justificatif de "
                "ressources"
                "d'environ 615 EUR/mois exigé pour le visa) et demande de visa étudiant.\n\n"
                "**Point d'attention budget** : prévoir les frais différenciés en Licence (2 850 "
                "EUR/an soit"
                "~1 870 000 FCFA/an, sauf exonération accordée par l'université)."
            ),
        },
        {
            "slug": "guide-lettre-motivation",
            "title": "Modèle de lettre de motivation pour une école",
            "category": GuideCategory.MOTIVATION,
            "summary": (
                "Structure claire en 3 paragraphes (Moi / La formation / Nous) adaptée aux "
                "admissions tchadiennes, africaines et européennes."
            ),
            "content_markdown": (
                "### Structure gagnante en 3 paragraphes (1 page maximum)\n\n"
                "1. **VOUS (Pourquoi cette école et cette filière ?)** : montre que tu connais le "
                "programme"
                "précis (ex. Licence Génie Civil, spécialité hydraulique) sans flatterie "
                "excessive."
                "2. **MOI (Ton parcours et tes preuves)** : cite ta série du Bac, tes matières "
                "fortes,"
                "un projet scolaire, stage ou engagement associatif concret.\n"
                "3. **NOUS (Ton projet professionnel)** : explique quel métier tu vises (au Tchad "
                "ou à"
                "l'international) après la formation et sollicite un entretien.\n\n"
                "Évite absolument les lettres génériques copiées-collées sur internet."
            ),
        },
        {
            "slug": "guide-cv-lyceen",
            "title": "Rédiger son premier CV de lycéen / bachelier",
            "category": GuideCategory.CV,
            "summary": (
                "Comment valoriser son parcours scolaire, ses compétences numériques, "
                "langues et engagements associatifs sans expérience professionnelle longue."
            ),
            "content_markdown": (
                "### Rubriques essentielles d'un CV post-Bac (1 page)\n\n"
                "- **En-tête sobre** : Nom, ville, téléphone (+235), e-mail professionnel "
                "(prenom.nom@...)."
                "- **Objectif en 2 lignes** : filière visée et année de Bac.\n"
                "- **Formation** : Baccalauréat (série, lycée, ville, mention éventuelle).\n"
                "- **Expériences & Engagements** : délégué de classe, club "
                "scientifique/informatique,"
                "tutorat de cadets, stage d'observation ou petit job d'été.\n"
                "- **Compétences & Langues** : bureautique (Word, Excel), programmation "
                "éventuelle,"
                "Français, Arabe, Anglais (niveau réel)."
            ),
        },
    ]


class Command(BaseCommand):
    help = (
        "Peuple de façon idempotente le catalogue V1 TchadElan (filières, métiers, écoles, guides)."
    )

    @transaction.atomic
    def handle(self, *args: object, **options: object) -> None:
        now = timezone.now()
        programs_by_slug: dict[str, Program] = {}

        for row in _programs_seed():
            slug = str(row["slug"])
            defaults = {k: v for k, v in row.items() if k != "slug"}
            defaults.update(
                {
                    "status": EditorialStatus.PUBLISHED,
                    "verified_at": now,
                    "published_at": now,
                }
            )
            program, _ = Program.objects.update_or_create(slug=slug, defaults=defaults)
            programs_by_slug[slug] = program

        careers_count = 0
        for row in _careers_seed():
            slug = str(row["slug"])
            program_slugs = list(row["programs"])  # type: ignore[arg-type]
            defaults = {k: v for k, v in row.items() if k not in {"slug", "programs"}}
            defaults.update(
                {
                    "status": EditorialStatus.PUBLISHED,
                    "verified_at": now,
                    "published_at": now,
                }
            )
            career, _ = Career.objects.update_or_create(slug=slug, defaults=defaults)
            linked = [programs_by_slug[s] for s in program_slugs if s in programs_by_slug]
            career.programs.set(linked)
            careers_count += 1

        schools_count = 0
        links_count = 0
        default_deadline = date(now.year + (1 if now.month >= 9 else 0), 9, 15)
        for row in _schools_seed():
            slug = str(row["slug"])
            offered = list(row["programs"])  # type: ignore[arg-type]
            defaults = {k: v for k, v in row.items() if k not in {"slug", "programs"}}
            defaults.update(
                {
                    "status": EditorialStatus.PUBLISHED,
                    "verified_at": now,
                    "published_at": now,
                }
            )
            school, _ = School.objects.update_or_create(slug=slug, defaults=defaults)
            schools_count += 1
            for prog_slug, tuition, notes in offered:
                prog = programs_by_slug.get(prog_slug)
                if prog is None:
                    continue
                SchoolProgram.objects.update_or_create(
                    school=school,
                    program=prog,
                    defaults={
                        "tuition_fcfa": tuition,
                        "admission_notes": notes,
                        "application_deadline": default_deadline,
                    },
                )
                links_count += 1

        guides_count = 0
        for row in _guides_seed():
            slug = str(row["slug"])
            defaults = {k: v for k, v in row.items() if k != "slug"}
            defaults["is_published"] = True
            GuideResource.objects.update_or_create(slug=slug, defaults=defaults)
            guides_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Catalogue V1 peuplé : {len(programs_by_slug)} filières, "
                f"{careers_count} métiers, {schools_count} écoles ({links_count} offres), "
                f"{guides_count} guides (EF-17)."
            )
        )
