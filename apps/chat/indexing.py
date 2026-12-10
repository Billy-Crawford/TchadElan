"""Découpage et indexation vectorielle des fiches publiées (< 18 mois)."""

from __future__ import annotations

from django.db import transaction

from apps.chat.models import KnowledgeChunk, SourceEntityType
from apps.chat.providers import AIProvider, get_ai_provider
from apps.knowledge.models import Career, ConfidenceLevel, GuideResource, Program, School


def _first_source_label(sources: list | None, fallback: str) -> str:
    if isinstance(sources, list) and sources:
        label = str(sources[0].get("label", "")).strip()
        if label:
            return label[:255]
    return fallback[:255]


def _format_outlets(outlets_by_zone: dict | None) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    for zone in ("tchad", "africa", "europe"):
        val = (outlets_by_zone or {}).get(zone)
        if val:
            text_val = ", ".join(val) if isinstance(val, list) else str(val)
            chunks.append((zone, text_val))
    return chunks


def _build_program_chunks(program: Program) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    series = ", ".join(program.compatible_series or []) or "Toutes séries"
    subjects = ", ".join(program.key_subjects or []) or "Non précisées"
    cost = ""
    if program.indicative_cost_min_fcfa is not None or program.indicative_cost_max_fcfa is not None:
        cost = (
            f" Coût indicatif : {program.indicative_cost_min_fcfa or 0} "
            f"à {program.indicative_cost_max_fcfa or '?'} FCFA/an."
        )
    base = (
        f"Filière {program.title} ({program.level}, {program.duration_years} ans). "
        f"{program.summary} Séries compatibles : {series}. "
        f"Matières clés : {subjects}. "
        f"Admission : {program.admission_requirements or 'Baccalauréat requis'}.{cost}"
    )
    chunks.append(("", base))
    for zone, outlet_text in _format_outlets(program.outlets_by_zone):
        tension = (program.market_tension_by_zone or {}).get(zone, "")
        tension_txt = f" Tension du marché : {tension}." if tension else ""
        chunks.append(
            (
                zone,
                f"Filière {program.title} — Métiers et débouchés zone {zone.upper()} : "
                f"{outlet_text}.{tension_txt}",
            )
        )
    return chunks


def _build_career_chunks(career: Career) -> list[tuple[str, str]]:
    skills = ", ".join(career.required_skills or []) or "Non précisées"
    employers = ", ".join(career.typical_employers or []) or "Public / Privé"
    base = (
        f"Métier {career.title}. {career.description} "
        f"Compétences requises : {skills}. Employeurs types : {employers}. "
        f"Évolution : {career.evolution_prospects or 'Évolution vers encadrement'}."
    )
    chunks: list[tuple[str, str]] = [("", base)]
    for zone, salary in (career.salary_ranges_by_zone or {}).items():
        if salary:
            chunks.append(
                (
                    zone,
                    f"Métier {career.title} — Rémunération indicative zone {zone.upper()} : "
                    f"{salary}.",
                )
            )
    return chunks


def _build_school_chunks(school: School) -> list[tuple[str, str]]:
    partner_txt = (
        "Établissement partenaire" if school.is_partner else "Établissement non partenaire"
    )
    programs_txt = ", ".join(
        sp.program.title for sp in school.school_programs.select_related("program").all()
    )
    text = (
        f"Établissement {school.name} à {school.city}, {school.country} "
        f"(zone {school.zone}). Statut : {partner_txt}. "
        f"{school.description} "
        f"Filières proposées : {programs_txt or 'Voir fiche'}. "
        f"Calendrier / délais : {school.admission_deadlines or 'À consulter'}."
    )
    return [(school.zone, text)]


def _build_guide_chunks(guide: GuideResource) -> list[tuple[str, str]]:
    """Découpe un guide publié (EF-17) en 1 à 3 segments compacts indexables."""
    raw = (guide.content_markdown or "").strip()
    paragraphs = [p.strip() for p in raw.split("\n\n") if p.strip()]
    if not paragraphs:
        body = guide.summary.strip() or guide.title
        return [("", f"Guide d'orientation TchadElan — {guide.title} : {body}")]

    chunks: list[tuple[str, str]] = []
    prefix = f"Guide d'orientation TchadElan — {guide.title} ({guide.get_category_display()}) : "
    buf = guide.summary.strip()
    for para in paragraphs:
        candidate = f"{buf}\n{para}".strip() if buf else para
        if len(candidate) > 850 and buf and len(chunks) < 2:
            chunks.append(("", f"{prefix}{buf}"))
            buf = para
        else:
            buf = candidate
    if buf:
        chunks.append(("", f"{prefix}{buf[:950]}"))
    return chunks[:3]


@transaction.atomic
def reindex_knowledge_base(provider: AIProvider | None = None) -> dict[str, int]:
    """Indexe uniquement les fiches publiées et vérifiées <= 18 mois ; désactive le reste."""
    ai = provider or get_ai_provider()
    indexed_chunks = 0
    active_keys: set[tuple[str, object, int]] = set()

    def _upsert_entity(entity_type: str, obj, title: str, segments: list[tuple[str, str]]) -> None:
        nonlocal indexed_chunks
        if not obj.is_rag_eligible:
            return
        source_label = _first_source_label(obj.sources, title)
        for idx, (zone, content) in enumerate(segments):
            embedding = ai.embed(content, task_type="RETRIEVAL_DOCUMENT")
            KnowledgeChunk.objects.update_or_create(
                entity_type=entity_type,
                entity_id=obj.id,
                chunk_index=idx,
                defaults={
                    "entity_slug": obj.slug,
                    "source_title": title,
                    "source_label": source_label,
                    "zone": zone,
                    "confidence_level": obj.confidence_level,
                    "verified_at": obj.verified_at,
                    "content": content,
                    "embedding": embedding,
                    "is_active": True,
                },
            )
            active_keys.add((entity_type, obj.id, idx))
            indexed_chunks += 1

    for prog in Program.objects.all():
        _upsert_entity(SourceEntityType.PROGRAM, prog, prog.title, _build_program_chunks(prog))

    for career in Career.objects.all():
        _upsert_entity(SourceEntityType.CAREER, career, career.title, _build_career_chunks(career))

    for school in School.objects.prefetch_related("school_programs__program").all():
        _upsert_entity(SourceEntityType.SCHOOL, school, school.name, _build_school_chunks(school))

    for guide in GuideResource.objects.filter(is_published=True):
        for idx, (zone, content) in enumerate(_build_guide_chunks(guide)):
            embedding = ai.embed(content, task_type="RETRIEVAL_DOCUMENT")
            KnowledgeChunk.objects.update_or_create(
                entity_type=SourceEntityType.GUIDE,
                entity_id=guide.id,
                chunk_index=idx,
                defaults={
                    "entity_slug": guide.slug,
                    "source_title": guide.title,
                    "source_label": "Guide officiel TchadElan",
                    "zone": zone,
                    "confidence_level": ConfidenceLevel.HIGH,
                    "verified_at": guide.updated_at,
                    "content": content,
                    "embedding": embedding,
                    "is_active": True,
                },
            )
            active_keys.add((SourceEntityType.GUIDE, guide.id, idx))
            indexed_chunks += 1

    deactivated = 0
    for chunk in KnowledgeChunk.objects.filter(is_active=True):
        if (chunk.entity_type, chunk.entity_id, chunk.chunk_index) not in active_keys:
            chunk.is_active = False
            chunk.save(update_fields=["is_active", "updated_at"])
            deactivated += 1

    return {"indexed_chunks": indexed_chunks, "deactivated_chunks": deactivated}
