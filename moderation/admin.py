from django.contrib import admin

from .models import Block, Report
from .services import suspend


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ["reported_user", "reporter", "reason", "status", "created_at"]
    list_filter = ["status", "reason"]
    readonly_fields = ["anon_room", "evidence"]
    actions = ["suspend_reported"]

    @admin.action(description="Suspend the reported student", permissions=["suspend"])
    def suspend_reported(self, request, queryset):
        done = 0
        for report in queryset.select_related("reported_user"):
            if suspend(report.reported_user):
                done += 1
                report.status = Report.Status.RESOLVED
                report.save(update_fields=["status"])
        self.message_user(request, f"Suspended {done} report(s)' students.")

    def has_suspend_permission(self, request):
        return request.user.has_perm("accounts.change_user")


admin.site.register(Block)
