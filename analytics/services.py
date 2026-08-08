"""Business services for the analytics application.

Rule-based, aggregation-focused intelligence across EBSMS modules.
"""

from datetime import date, timedelta

from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncMonth

from attendance.models import AttendanceRecord
from core.models import AuditLog, Notification
from core.services import notify_role
from finance.models import Expense, FeeInvoice, Payment
from results.models import Examination, StudentResult
from students.models import Student, StudentEnrollment

from .models import StudentRiskFlag


class AnalyticsService:
    """Aggregation-based intelligence queries across EBSMS modules."""

    # ----------------------------------------------------------- school
    @staticmethod
    def school_overview() -> dict:
        enrollments = StudentEnrollment.objects.filter(is_active=True, is_current=True)
        return {
            "students": Student.objects.filter(is_active=True).count(),
            "classes": enrollments.values("class_room").distinct().count(),
            "collected": float(Payment.objects.aggregate(t=Sum("amount"))["t"] or 0),
            "outstanding": float(
                FeeInvoice.objects.aggregate(
                    t=Sum("total_amount") - Sum("amount_paid")
                )["t"] or 0
            ),
        }

    @staticmethod
    def enrollment_by_year() -> list[dict]:
        rows = (
            StudentEnrollment.objects.values("academic_year__name")
            .annotate(value=Count("id", distinct=True))
            .order_by("academic_year__name")
        )
        return [{"label": row["academic_year__name"], "value": row["value"]} for row in rows]

    @staticmethod
    def students_by_gender() -> list[dict]:
        rows = Student.objects.filter(is_active=True).values("gender").annotate(value=Count("id"))
        labels = {"M": "Male", "F": "Female", "O": "Other"}
        return [{"label": labels.get(row["gender"], row["gender"] or "Unspecified"), "value": row["value"]} for row in rows]

    @staticmethod
    def class_population(academic_year=None) -> list[dict]:
        qs = StudentEnrollment.objects.filter(is_active=True, is_current=True)
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        rows = (
            qs.values("class_room__name")
            .annotate(value=Count("id", distinct=True))
            .order_by("class_room__name")
        )
        return [{"label": row["class_room__name"], "value": row["value"]} for row in rows]

    # ------------------------------------------------------- attendance
    @staticmethod
    def attendance_trend(days: int = 14, academic_year=None) -> list[dict]:
        start = date.today() - timedelta(days=days - 1)
        qs = AttendanceRecord.objects.filter(date__gte=start)
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        rows = (
            qs.values("date")
            .annotate(
                present=Count("id", filter=Q(status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE])),
                absent=Count("id", filter=Q(status=AttendanceRecord.Status.ABSENT)),
            )
            .order_by("date")
        )
        return [{"label": row["date"].strftime("%d %b"), "value": row["present"], "absent": row["absent"]} for row in rows]

    @staticmethod
    def attendance_by_class(academic_year=None) -> list[dict]:
        qs = AttendanceRecord.objects.all()
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        totals = (
            qs.values("class_room__name")
            .annotate(total=Count("id"), present=Count("id", filter=Q(status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE])))
            .order_by("class_room__name")
        )
        result = []
        for row in totals:
            rate = round((row["present"] / row["total"]) * 100, 1) if row["total"] else 0.0
            result.append({"label": row["class_room__name"], "value": rate, "total": row["total"]})
        return result

    @staticmethod
    def attendance_overview() -> dict:
        records = AttendanceRecord.objects.all()
        total = records.count()
        present = records.filter(status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE]).count()
        return {
            "total": total,
            "present": present,
            "absent": records.filter(status=AttendanceRecord.Status.ABSENT).count(),
            "rate": round((present / total) * 100, 1) if total else 0.0,
        }

    # ---------------------------------------------------------- academic
    @staticmethod
    def subject_averages(term=None) -> list[dict]:
        qs = StudentResult.objects.all()
        if term:
            qs = qs.filter(examination__term=term)
        rows = qs.values("subject__name").annotate(avg=Avg("total_score")).order_by("subject__name")
        return [{"label": row["subject__name"], "value": round(float(row["avg"]), 1)} for row in rows]

    @staticmethod
    def class_performance(academic_year=None) -> list[dict]:
        qs = StudentResult.objects.all()
        if academic_year:
            qs = qs.filter(examination__academic_year=academic_year)
        rows = qs.values("class_room__name").annotate(avg=Avg("total_score")).order_by("-avg")
        return [{"label": row["class_room__name"], "value": round(float(row["avg"]), 1)} for row in rows]

    @staticmethod
    def top_students(term=None, limit: int = 10) -> list[dict]:
        qs = StudentResult.objects.all()
        if term:
            qs = qs.filter(examination__term=term)
        rows = (
            qs.values("student_id", "student__first_name", "student__last_name", "student__admission_number")
            .annotate(total=Sum("total_score"))
            .order_by("-total")[:limit]
        )
        result = []
        for index, row in enumerate(rows, start=1):
            result.append(
                {
                    "position": index,
                    "name": f"{row['student__first_name']} {row['student__last_name']}".strip(),
                    "admission_number": row["student__admission_number"],
                    "total": round(float(row["total"]), 1),
                }
            )
        return result

    # ------------------------------------------------------------ finance
    @staticmethod
    def collections_by_month(months: int = 12) -> list[dict]:
        start = date.today().replace(day=1) - timedelta(days=30 * (months - 1))
        rows = (
            Payment.objects.filter(paid_on__gte=start)
            .annotate(month=TruncMonth("paid_on"))
            .values("month")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )
        return [
            {"label": row["month"].strftime("%m/%y"), "value": round(float(row["total"]), 2)}
            for row in rows
        ]

    @staticmethod
    def expense_breakdown() -> list[dict]:
        rows = Expense.objects.values("category").annotate(total=Sum("amount")).order_by("-total")
        result = []
        for row in rows:
            label = Expense.Category(row["category"]).label
            result.append({"label": label, "value": round(float(row["total"]), 2)})
        return result

    @staticmethod
    def outstanding_balances(limit: int = 10) -> list[dict]:
        invoices = []
        for invoice in FeeInvoice.objects.select_related("student").filter(total_amount__gt=0).order_by("-total_amount"):
            balance = invoice.balance
            if balance > 0:
                invoices.append(
                    {
                        "name": invoice.student.get_full_name,
                        "invoice_number": invoice.invoice_number,
                        "balance": round(float(balance), 2),
                    }
                )
            if len(invoices) >= limit:
                break
        return invoices


class StudentRiskPrediction:
    """Rule-based student risk assessment (no ML yet)."""

    @staticmethod
    def attendance_rate(student, academic_year) -> float:
        records = AttendanceRecord.objects.filter(student=student, academic_year=academic_year)
        total = records.count()
        if not total:
            return 100.0
        present = records.filter(status__in=[AttendanceRecord.Status.PRESENT, AttendanceRecord.Status.LATE]).count()
        return round((present / total) * 100, 1)

    @staticmethod
    def average_score(student, academic_year) -> float:
        results = StudentResult.objects.filter(student=student, examination__academic_year=academic_year)
        total = results.aggregate(t=Sum("total_score"))["t"] or 0
        count = results.count()
        return round(float(total / count), 1) if count else 0.0

    @staticmethod
    def assess(student, academic_year) -> dict:
        """Return a rule-based risk assessment dict for a student in a year."""
        attendance = StudentRiskPrediction.attendance_rate(student, academic_year)
        average = StudentRiskPrediction.average_score(student, academic_year)
        has_results = StudentResult.objects.filter(
            student=student, examination__academic_year=academic_year
        ).exists()

        flags = []
        recommendations = []
        if attendance < 50:
            flags.append("Very low attendance")
            recommendations.append("Escalate attendance concerns; schedule a guardian meeting.")
        elif attendance < 70:
            flags.append("Low attendance")
            recommendations.append("Investigate absenteeism and engage the guardian.")
        if has_results:
            if average < 40:
                flags.append("Failing average")
                recommendations.append("Enroll the student in remedial classes.")
            elif average < 50:
                flags.append("Below-average performance")
                recommendations.append("Assign a mentor and a learning support plan.")

        if (attendance < 50 or (has_results and average < 40)) or (attendance < 70 and has_results and average < 50):
            level = StudentRiskFlag.Level.HIGH
        elif flags:
            level = StudentRiskFlag.Level.MEDIUM
        else:
            level = StudentRiskFlag.Level.LOW
            recommendations = ["Continue current academic and pastoral support."]

        return {
            "level": level,
            "attendance_rate": attendance,
            "average_score": average,
            "flags": flags,
            "recommendations": recommendations,
        }


class RecommendationEngine:
    """Rule-based recommendations for a student built from persisted risk flags."""

    @staticmethod
    def recommend_for(student, academic_year=None) -> list[str]:
        qs = student.risk_flags.filter(is_active=True)
        if academic_year:
            qs = qs.filter(academic_year=academic_year)
        latest = qs.order_by("-assessed_on").first()
        if latest is None:
            return ["No assessment available yet; run a risk assessment for this student."]
        recommendations = [line for line in latest.recommendations.splitlines() if line.strip()]
        if latest.level == StudentRiskFlag.Level.HIGH:
            recommendations.insert(0, "Student flagged HIGH risk — urgent academic support required.")
        elif latest.level == StudentRiskFlag.Level.MEDIUM:
            recommendations.insert(0, "Student flagged MEDIUM risk — monitor closely this term.")
        return recommendations


@transaction.atomic
def generate_risk_flags(*, academic_year, user=None) -> int:
    """Assess every active student and persist a risk flag for the academic year."""
    assessed = 0
    counts = {StudentRiskFlag.Level.HIGH: 0, StudentRiskFlag.Level.MEDIUM: 0, StudentRiskFlag.Level.LOW: 0}
    for student in Student.objects.filter(is_active=True):
        assessment = StudentRiskPrediction.assess(student, academic_year)
        flag, _ = StudentRiskFlag.objects.update_or_create(
            student=student,
            academic_year=academic_year,
            defaults={
                "level": assessment["level"],
                "attendance_rate": assessment["attendance_rate"],
                "average_score": assessment["average_score"],
                "flags": ", ".join(assessment["flags"]) if assessment["flags"] else "None",
                "recommendations": "\n".join(assessment["recommendations"]),
                "assessed_on": date.today(),
            },
        )
        counts[assessment["level"]] += 1
        assessed += 1
    AuditLog.record(
        user=user,
        action=AuditLog.Action.OTHER,
        model_name="StudentRiskFlag",
        description=f"Risk assessment generated for {assessed} student(s) in {academic_year}.",
    )
    notify_role(
        role_name="Principal",
        title="Risk assessment completed",
        message=f"Assessed {assessed} student(s) for {academic_year}: "
        f"{counts[StudentRiskFlag.Level.HIGH]} HIGH, "
        f"{counts[StudentRiskFlag.Level.MEDIUM]} MEDIUM, "
        f"{counts[StudentRiskFlag.Level.LOW]} LOW.",
        notification_type=Notification.Type.WARNING,
        link="/analytics/risk/",
    )
    notify_role(
        role_name="Assistant Principal",
        title="Risk assessment completed",
        message=f"Assessed {assessed} student(s) for {academic_year}: "
        f"{counts[StudentRiskFlag.Level.HIGH]} HIGH, "
        f"{counts[StudentRiskFlag.Level.MEDIUM]} MEDIUM, "
        f"{counts[StudentRiskFlag.Level.LOW]} LOW.",
        notification_type=Notification.Type.WARNING,
        link="/analytics/risk/",
    )
    return assessed
