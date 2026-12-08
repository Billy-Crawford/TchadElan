"""Peuplement initial des 18 questions RIASEC adaptées au contexte tchadien."""

from django.db import migrations

from apps.orientation.questions_seed import DEFAULT_RIASEC_QUESTIONS


def seed_questions(apps, schema_editor) -> None:
    OrientationQuestion = apps.get_model("orientation", "OrientationQuestion")
    for order, code, text in DEFAULT_RIASEC_QUESTIONS:
        OrientationQuestion.objects.update_or_create(
            order=order,
            defaults={"code": code, "text": text, "is_active": True},
        )


def unseed_questions(apps, schema_editor) -> None:
    OrientationQuestion = apps.get_model("orientation", "OrientationQuestion")
    orders = [order for order, _, _ in DEFAULT_RIASEC_QUESTIONS]
    OrientationQuestion.objects.filter(order__in=orders).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("orientation", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_questions, reverse_code=unseed_questions),
    ]
