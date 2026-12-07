from django.conf import settings
from django.db import models
from slugify import slugify


class Ticket(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ACTIVE = "active", "In progress"
        CLOSED = "closed", "Closed"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, editable=False)
    description = models.TextField(max_length=2000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-pk"]
        constraints = [models.CheckConstraint(condition=models.Q(status__in=["open", "active", "closed"]), name="desk_ticket_valid_status")]

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title, max_length=120) or "ticket"
        if kwargs.get("update_fields") is not None and "title" in kwargs["update_fields"]:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"slug"}
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Note(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="notes")
    body = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
