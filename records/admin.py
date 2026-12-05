from django.contrib import admin

from .models import OperationalRecord


@admin.register(OperationalRecord)
class OperationalRecordAdmin(admin.ModelAdmin):
    list_display = (
        "beneficiary_reference",
        "country",
        "program",
        "status",
        "registration_date",
    )
    list_filter = ("country", "status", "program")
    search_fields = ("beneficiary_reference",)
