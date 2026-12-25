from django.contrib import admin

from .models import AnonRoom


@admin.register(AnonRoom)
class AnonRoomAdmin(admin.ModelAdmin):
    list_display = ["id", "status", "created_at", "ended_at"]
    readonly_fields = ["status", "created_at", "ended_at", "ended_by", "match"]

    def has_add_permission(self, request):
        return False
