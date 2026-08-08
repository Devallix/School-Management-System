"""Admin registrations for the promotions application."""

from django.contrib import admin

from .models import PromotionBatch, PromotionRecord


class PromotionRecordInline(admin.TabularInline):
    model = PromotionRecord
    extra = 0


@admin.register(PromotionBatch)
class PromotionBatchAdmin(admin.ModelAdmin):
    list_display = ("name", "from_academic_year", "to_academic_year", "status", "created_by", "created_at")
    list_filter = ("status", "from_academic_year", "to_academic_year")
    search_fields = ("name",)
    inlines = [PromotionRecordInline]


@admin.register(PromotionRecord)
class PromotionRecordAdmin(admin.ModelAdmin):
    list_display = ("student", "from_class", "to_class", "status", "average_score", "batch")
    list_filter = ("status", "batch")
    search_fields = ("student__first_name", "student__last_name")
