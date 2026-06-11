from django.urls import path

from .views import NotificationListView, NotificationSendView

app_name = "notifications"

urlpatterns = [
    path("", NotificationListView.as_view(), name="list"),
    path("send/", NotificationSendView.as_view(), name="send"),
]
