"""Forms for the promotions application."""

from django import forms

from academics.models import AcademicYear, ClassRoom


class PromotionLoadForm(forms.Form):
    """Select the class and academic year to preview promotions for."""

    class_room = forms.ModelChoiceField(
        queryset=ClassRoom.objects.select_related("level").filter(is_active=True).order_by("level", "name"),
        label="Class",
    )
    academic_year = forms.ModelChoiceField(
        queryset=AcademicYear.objects.all().order_by("-name"),
        label="Academic Year",
    )
