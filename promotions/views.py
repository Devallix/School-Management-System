"""Views for the promotions application."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import render

from core.services import export_xlsx_response

from .forms import PromotionLoadForm
from .services import promotion_candidates


def promotion_overview(request):
    """Preview promotion status for every student in a selected class and year."""
    form = PromotionLoadForm(request.GET or None)
    candidates = []
    loaded = False

    if request.method == "GET" and form.is_valid():
        class_room = form.cleaned_data["class_room"]
        academic_year = form.cleaned_data["academic_year"]
        candidates = promotion_candidates(class_room, academic_year)
        loaded = True

        status = request.GET.get("status", "").upper()
        if request.GET.get("export") == "xlsx" and status in ("PROMOTED", "DEMOTED"):
            rows = []
            for candidate in candidates:
                if candidate["recommended"] != status:
                    continue
                promoted = candidate["recommended"] == "PROMOTED"
                new_class = candidate["to_class"] if promoted else class_room
                rows.append(
                    [
                        candidate["student"].first_name,
                        candidate["student"].last_name,
                        candidate["student"].admission_number,
                        candidate["student"].get_gender_display(),
                        str(new_class) if new_class else "",
                        candidate["average"] if candidate["average"] is not None else "",
                        candidate["grade"],
                        str(candidate["to_class"]) if promoted and candidate["to_class"] else "",
                        candidate["recommended"].title(),
                    ]
                )
            return export_xlsx_response(
                f"promotions-{class_room}-{academic_year}-{status.lower()}.xlsx",
                ["First Name", "Last Name", "Admission No", "Gender", "Class", "Total Cumulative Result", "Grade", "Promoted To", "Promotion Status"],
                rows,
            )

        if not candidates:
            messages.warning(request, "No students are enrolled in this class for the selected year.")

    promoted_count = sum(1 for candidate in candidates if candidate["recommended"] == "PROMOTED")
    demoted_count = sum(1 for candidate in candidates if candidate["recommended"] == "DEMOTED")

    page_obj = Paginator(candidates, 25).get_page(request.GET.get("page")) if loaded else None

    context = {
        "form": form,
        "candidates": page_obj.object_list if page_obj else [],
        "page_obj": page_obj,
        "loaded": loaded,
        "promoted_count": promoted_count,
        "demoted_count": demoted_count,
        "page_title": "Promotions",
        "page_breadcrumbs": [
            ("Home", "dashboard:index"),
            ("Promotions", None),
        ],
    }
    return render(request, "promotions/promotion_list.html", context)
