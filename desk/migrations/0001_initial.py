import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Ticket", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=120)),
            ("slug", models.SlugField(editable=False, max_length=120)),
            ("description", models.TextField(max_length=2000)),
            ("status", models.CharField(choices=[("open", "Open"), ("active", "In progress"), ("closed", "Closed")], default="open", max_length=12)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-updated_at", "-pk"]}),
        migrations.CreateModel(name="Note", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("body", models.TextField(max_length=1000)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("ticket", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notes", to="desk.ticket")),
        ], options={"ordering": ["created_at", "pk"]}),
        migrations.AddConstraint(model_name="ticket", constraint=models.CheckConstraint(condition=models.Q(status__in=["open", "active", "closed"]), name="desk_ticket_valid_status")),
    ]
