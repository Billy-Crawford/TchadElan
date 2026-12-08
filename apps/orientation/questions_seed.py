"""Jeu initial de 18 questions RIASEC en français simple adaptées au Tchad."""

RIASEC_DIMENSION_META: dict[str, dict[str, str]] = {
    "R": {
        "label": "Réaliste",
        "description": (
            "Activités concrètes, terrain, construction, mécanique, "
            "agriculture ou informatique matérielle."
        ),
    },
    "I": {
        "label": "Investigateur",
        "description": (
            "Observation, sciences, recherche, résolution de problèmes logiques et techniques."
        ),
    },
    "A": {
        "label": "Artistique",
        "description": (
            "Création visuelle, rédaction, architecture, design, médias et expression culturelle."
        ),
    },
    "S": {
        "label": "Social",
        "description": (
            "Accompagnement humain, santé, enseignement, travail social "
            "et développement communautaire."
        ),
    },
    "E": {
        "label": "Entreprenant",
        "description": (
            "Initiative, entrepreneuriat, commerce, management de projets et prise de décision."
        ),
    },
    "C": {
        "label": "Conventionnel",
        "description": (
            "Organisation, comptabilité, gestion administrative, droit, "
            "chiffres et rigueur méthodique."
        ),
    },
}

DEFAULT_RIASEC_QUESTIONS: tuple[tuple[int, str, str], ...] = (
    (
        1,
        "R",
        "J'aime réparer, monter ou comprendre comment fonctionnent des appareils ou machines.",
    ),
    (
        2,
        "R",
        "Je préfère travailler sur le terrain (chantier, agriculture, atelier, réseau) "
        "plutôt que rester assis toute la journée.",
    ),
    (
        3,
        "R",
        "J'aime concevoir ou réaliser des objets, bâtiments ou installations pratiques et utiles.",
    ),
    (
        4,
        "I",
        "J'aime analyser un problème complexe en maths, physique, biologie ou informatique "
        "jusqu'à trouver la solution.",
    ),
    (
        5,
        "I",
        "Je suis curieux(se) de comprendre les causes scientifiques ou techniques "
        "derrière ce que j'observe.",
    ),
    (
        6,
        "I",
        "J'aime mener des recherches, faire des expériences ou tester des hypothèses.",
    ),
    (
        7,
        "A",
        "J'aime imaginer de nouvelles idées, dessiner, concevoir des visuels ou des espaces.",
    ),
    (
        8,
        "A",
        "Je m'exprime facilement à travers l'écriture, les langues ou la création culturelle.",
    ),
    (
        9,
        "A",
        "Je préfère les tâches qui laissent de la place à la créativité plutôt qu'aux routines.",
    ),
    (
        10,
        "S",
        "J'aime expliquer des notions difficiles à mes camarades "
        "ou accompagner d'autres personnes.",
    ),
    (
        11,
        "S",
        "Je me sens utile quand j'aide concrètement les gens "
        "(santé, éducation, action sociale ou associative).",
    ),
    (
        12,
        "S",
        "Je sais écouter avec patience et travailler en équipe pour aider un groupe.",
    ),
    (
        13,
        "E",
        "J'aime prendre des initiatives, convaincre et organiser un projet ou une activité.",
    ),
    (
        14,
        "E",
        "Je suis motivé(e) par la gestion d'une équipe, l'entrepreneuriat ou la négociation.",
    ),
    (
        15,
        "E",
        "J'aime relever des défis ambitieux et assumer des responsabilités de coordination.",
    ),
    (
        16,
        "C",
        "J'aime classer, vérifier des chiffres, tenir des comptes "
        "ou suivre des procédures claires.",
    ),
    (
        17,
        "C",
        "Je suis rigoureux(se) dans la rédaction de documents, la gestion ou l'analyse juridique.",
    ),
    (
        18,
        "C",
        "Je travaille mieux lorsque les objectifs, les délais et l'organisation sont structurés.",
    ),
)
