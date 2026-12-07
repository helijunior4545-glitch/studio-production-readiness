from django.contrib import admin
from .models import Ticket, Note

class SuperuserOnly(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    has_change_permission = has_view_permission
    has_delete_permission = has_view_permission

@admin.register(Ticket)
class TicketAdmin(SuperuserOnly):
    list_display = ("title", "owner", "status", "updated_at")
    search_fields = ("title", "slug")
    list_filter = ("status",)
    readonly_fields = ("slug",)

@admin.register(Note)
class NoteAdmin(SuperuserOnly):
    list_display = ("ticket", "created_at")
