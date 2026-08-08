# Generated manually: backfill grade band maximum scores from existing bands.

from decimal import Decimal

from django.db import migrations


def backfill_max_scores(apps, schema_editor):
    """Give each band a sensible maximum based on the next-higher band's minimum.

    Bands within a scheme are ordered by minimum score descending. The top band
    tops out at 100; every lower band's maximum becomes the next band's minimum,
    so the full 0-100 range is covered without gaps or overlaps.
    """
    GradeBand = apps.get_model("settings_app", "GradeBand")
    scheme_ids = GradeBand.objects.values_list("scheme_id", flat=True).distinct()
    for scheme_id in scheme_ids:
        bands = list(GradeBand.objects.filter(scheme_id=scheme_id).order_by("-min_score"))
        if not bands:
            continue
        previous_min = Decimal("100.00")
        for band in bands:
            band.max_score = previous_min
            band.save(update_fields=["max_score"])
            previous_min = band.min_score


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("settings_app", "0008_gradeband_max_score"),
    ]

    operations = [
        migrations.RunPython(backfill_max_scores, noop),
    ]
