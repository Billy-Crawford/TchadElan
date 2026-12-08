"""Sérialiseurs DRF pour le questionnaire et les résultats RIASEC."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.orientation.models import OrientationQuestion, OrientationSession
from apps.orientation.questions_seed import RIASEC_DIMENSION_META


class OrientationQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrientationQuestion
        fields = ["id", "order", "code", "text"]
        read_only_fields = fields


class OrientationSubmitSerializer(serializers.Serializer):
    answers = serializers.DictField(
        child=serializers.IntegerField(min_value=1, max_value=5),
        help_text="Dictionnaire {question_uuid: score_1_a_5}",
    )


class TopProfileDimensionSerializer(serializers.Serializer):
    code = serializers.CharField()
    label = serializers.CharField()
    description = serializers.CharField()
    score = serializers.IntegerField()


class OrientationSessionSerializer(serializers.ModelSerializer):
    top_profiles = serializers.SerializerMethodField()

    class Meta:
        model = OrientationSession
        fields = [
            "id",
            "school_year",
            "grade_level",
            "series",
            "scores",
            "top_codes",
            "top_profiles",
            "recommended_programs",
            "completed_at",
        ]
        read_only_fields = fields

    @extend_schema_field(TopProfileDimensionSerializer(many=True))
    def get_top_profiles(self, obj: OrientationSession) -> list[dict]:
        result = []
        for code in obj.top_codes or []:
            meta = RIASEC_DIMENSION_META.get(code, {"label": code, "description": ""})
            result.append(
                {
                    "code": code,
                    "label": meta["label"],
                    "description": meta["description"],
                    "score": (obj.scores or {}).get(code, 0),
                }
            )
        return result
