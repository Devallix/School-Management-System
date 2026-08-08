"""Shared, cross-cutting services and utilities for EBSMS."""

import csv
import re
from datetime import date, datetime, time
from decimal import Decimal

from django.http import HttpResponse
from django.utils.text import slugify

from .models import Notification


def generate_sequential_number(prefix: str, year: int, last_number: int | None) -> str:
    """
    Generate a formatted sequential reference number.

    Example:
        prefix="EBS", year=2026, last_number=1 -> "EBS-2026-0001"
    """
    sequence = (last_number or 0) + 1
    return f"{prefix}-{year}-{sequence:04d}"


def clean_phone_number(value: str) -> str:
    """Normalise a phone number to digits only."""
    return re.sub(r"[^0-9+]", "", value.strip())


def slugify_unique(instance, field: str, value: str) -> str:
    """Return a unique slug for an instance, appending a suffix when needed."""
    base = slugify(value) or "item"
    qs = instance.__class__.objects.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    slug = base
    counter = 1
    while qs.filter(**{field: slug}).exists():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def export_csv_response(filename: str, headers: list[str], rows) -> HttpResponse:
    """Return an HttpResponse streaming ``rows`` as a UTF-8 CSV file."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([str(value) if value is not None else "" for value in row])
    return response


def _excel_value(value):
    """Coerce a value into something openpyxl can store as a cell."""
    if value is None:
        return ""
    if isinstance(value, (str, int, float, Decimal, bool, datetime, date, time)):
        return value
    return str(value)


def export_xlsx_response(filename: str, headers: list[str], rows) -> HttpResponse:
    """Return an HttpResponse streaming ``rows`` as a formatted .xlsx workbook."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"

    header_fill = PatternFill(start_color="0D6EFD", end_color="0D6EFD", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append(headers)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in rows:
        ws.append([_excel_value(value) for value in row])

    for column_index in range(1, len(headers) + 1):
        letter = get_column_letter(column_index)
        max_length = max(
            len(str(ws.cell(row=row_index, column=column_index).value or ""))
            for row_index in range(1, ws.max_row + 1)
        )
        ws.column_dimensions[letter].width = min(max(max_length + 2, 10), 40)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def notify_user(
    *,
    recipient,
    title: str,
    message: str = "",
    notification_type: str = Notification.Type.INFO,
    link: str = "",
) -> Notification:
    """Create a notification for a single user."""
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link,
    )


def notify_role(
    *,
    role_name: str,
    title: str,
    message: str = "",
    notification_type: str = Notification.Type.INFO,
    link: str = "",
) -> int:
    """Notify every active user holding the given role; return the count sent."""
    from django.contrib.auth import get_user_model

    users = get_user_model().objects.filter(role__name=role_name, is_active=True)
    if not users.exists():
        return 0
    Notification.objects.bulk_create(
        [
            Notification(
                recipient=user,
                title=title,
                message=message,
                notification_type=notification_type,
                link=link,
            )
            for user in users
        ]
    )
    return users.count()
