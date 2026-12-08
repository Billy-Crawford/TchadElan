"""Sérialiseurs publics et admin pour la base de connaissances."""

from __future__ import annotations

from rest_framework import serializers

from apps.knowledge.models import (
    Article,
    Career,
    EditorialStatus,
    GuideResource,
    Program,
    School,
    SchoolProgram,
    SchoolSubmission,
)


class SchoolSummarySerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)

    class Meta:
        model = School
        fields = [
            "id",
            "slug",
            "name",
            "country",
            "city",
            "zone",
            "is_partner",
            "confidence_level",
            "verified_at",
            "is_stale_warning",
        ]
        read_only_fields = fields


class ProgramSummarySerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)

    class Meta:
        model = Program
        fields = [
            "id",
            "slug",
            "title",
            "level",
            "duration_years",
            "summary",
            "compatible_series",
            "riasec_codes",
            "indicative_cost_min_fcfa",
            "indicative_cost_max_fcfa",
            "confidence_level",
            "verified_at",
            "is_stale_warning",
        ]
        read_only_fields = fields


class CareerSummarySerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)

    class Meta:
        model = Career
        fields = [
            "id",
            "slug",
            "title",
            "description",
            "confidence_level",
            "verified_at",
            "is_stale_warning",
        ]
        read_only_fields = fields


class SchoolProgramPublicSerializer(serializers.ModelSerializer):
    school = SchoolSummarySerializer(read_only=True)
    program = ProgramSummarySerializer(read_only=True)

    class Meta:
        model = SchoolProgram
        fields = [
            "id",
            "school",
            "program",
            "tuition_fcfa",
            "admission_notes",
            "application_deadline",
        ]
        read_only_fields = fields


class ProgramDetailSerializer(ProgramSummarySerializer):
    careers = serializers.SerializerMethodField()
    school_offerings = serializers.SerializerMethodField()

    class Meta(ProgramSummarySerializer.Meta):
        fields = [
            *ProgramSummarySerializer.Meta.fields,
            "admission_requirements",
            "key_subjects",
            "outlets_by_zone",
            "market_tension_by_zone",
            "sources",
            "published_at",
            "careers",
            "school_offerings",
        ]
        read_only_fields = fields

    def get_careers(self, obj: Program) -> list[dict]:
        published_careers = [c for c in obj.careers.all() if c.status == EditorialStatus.PUBLISHED]
        return CareerSummarySerializer(published_careers, many=True).data

    def get_school_offerings(self, obj: Program) -> list[dict]:
        offerings = [
            sp
            for sp in obj.school_programs.all()
            if sp.school.status == EditorialStatus.PUBLISHED
        ]
        return SchoolProgramPublicSerializer(offerings, many=True).data


class CareerDetailSerializer(CareerSummarySerializer):
    programs = serializers.SerializerMethodField()

    class Meta(CareerSummarySerializer.Meta):
        fields = [
            *CareerSummarySerializer.Meta.fields,
            "required_skills",
            "typical_employers",
            "salary_ranges_by_zone",
            "evolution_prospects",
            "sources",
            "published_at",
            "programs",
        ]
        read_only_fields = fields

    def get_programs(self, obj: Career) -> list[dict]:
        published_programs = [
            p for p in obj.programs.all() if p.status == EditorialStatus.PUBLISHED
        ]
        return ProgramSummarySerializer(published_programs, many=True).data


class SchoolDetailSerializer(SchoolSummarySerializer):
    programs = serializers.SerializerMethodField()

    class Meta(SchoolSummarySerializer.Meta):
        fields = [
            *SchoolSummarySerializer.Meta.fields,
            "description",
            "website",
            "admission_deadlines",
            "sources",
            "published_at",
            "programs",
        ]
        read_only_fields = fields

    def get_programs(self, obj: School) -> list[dict]:
        offerings = [
            sp
            for sp in obj.school_programs.all()
            if sp.program.status == EditorialStatus.PUBLISHED
        ]
        return SchoolProgramPublicSerializer(offerings, many=True).data


class ProgramAdminSerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)
    is_rag_eligible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Program
        fields = [
            "id",
            "slug",
            "title",
            "level",
            "duration_years",
            "summary",
            "admission_requirements",
            "compatible_series",
            "key_subjects",
            "riasec_codes",
            "indicative_cost_min_fcfa",
            "indicative_cost_max_fcfa",
            "outlets_by_zone",
            "market_tension_by_zone",
            "status",
            "confidence_level",
            "sources",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "is_rag_eligible",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "is_rag_eligible",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs: dict) -> dict:
        instance: Program | None = getattr(self, "instance", None)
        cost_min = attrs.get(
            "indicative_cost_min_fcfa",
            instance.indicative_cost_min_fcfa if instance else None,
        )
        cost_max = attrs.get(
            "indicative_cost_max_fcfa",
            instance.indicative_cost_max_fcfa if instance else None,
        )
        if cost_min is not None and cost_max is not None and cost_min > cost_max:
            raise serializers.ValidationError(
                {"indicative_cost_max_fcfa": "Le coût max doit être >= au coût min."}
            )
        return attrs


class CareerAdminSerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)
    is_rag_eligible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Career
        fields = [
            "id",
            "slug",
            "title",
            "description",
            "required_skills",
            "typical_employers",
            "salary_ranges_by_zone",
            "evolution_prospects",
            "programs",
            "status",
            "confidence_level",
            "sources",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "is_rag_eligible",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "is_rag_eligible",
            "created_at",
            "updated_at",
        ]


class SchoolAdminSerializer(serializers.ModelSerializer):
    is_stale_warning = serializers.BooleanField(read_only=True)

    class Meta:
        model = School
        fields = [
            "id",
            "slug",
            "name",
            "country",
            "city",
            "zone",
            "is_partner",
            "description",
            "website",
            "contact_email",
            "contact_phone",
            "admission_deadlines",
            "status",
            "confidence_level",
            "sources",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "verified_at",
            "verified_by",
            "published_at",
            "is_stale_warning",
            "created_at",
            "updated_at",
        ]


class SchoolProgramCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolProgram
        fields = [
            "id",
            "school",
            "program",
            "tuition_fcfa",
            "admission_notes",
            "application_deadline",
            "created_at",
        ]
        read_only_fields = ["id", "school", "created_at"]


class SchoolSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolSubmission
        fields = [
            "id",
            "school",
            "school_name_raw",
            "submitted_by_email",
            "payload",
            "status",
            "received_at",
            "acknowledged_at",
            "reviewed_at",
            "reviewed_by",
            "review_notes",
        ]
        read_only_fields = [
            "id",
            "status",
            "received_at",
            "acknowledged_at",
            "reviewed_at",
            "reviewed_by",
            "review_notes",
        ]


class SubmissionReviewSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["published", "rejected"])
    review_notes = serializers.CharField(required=False, allow_blank=True, default="")


class GuideResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = GuideResource
        fields = [
            "id",
            "slug",
            "title",
            "category",
            "summary",
            "content_markdown",
            "is_published",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]


class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = [
            "id",
            "slug",
            "title",
            "excerpt",
            "body_markdown",
            "is_published",
            "published_at",
            "author",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "author", "created_at", "updated_at"]
