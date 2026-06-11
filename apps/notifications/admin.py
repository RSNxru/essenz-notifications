from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "channel", "recipient", "subject", "status", "attempts", "created_at", "sent_at")
    list_filter = ("channel", "status")
    search_fields = ("recipient", "subject", "body")
    readonly_fields = ("created_at", "sent_at", "attempts", "error_message")
    actions = ["reenqueue"]

    @admin.action(description="Reencolar notificaciones seleccionadas")
    def reenqueue(self, request, queryset):
        from .tasks import send_notification

        for notification in queryset:
            send_notification.delay(notification.id)
        self.message_user(request, f"{queryset.count()} notificación(es) reencolada(s).")
