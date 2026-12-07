from django.contrib import admin
from django.urls import include, path
from desk import views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("health/live", views.live),
    path("health/ready", views.ready),
    path("", views.index, name="index"),
    path("tickets/new/", views.new_ticket, name="new_ticket"),
    path("tickets/<int:pk>/", views.ticket_detail, name="ticket_detail"),
    path("api/tickets/", views.api_tickets, name="api_tickets"),
]
