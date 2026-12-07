from django.contrib.auth.decorators import login_required
from django.db import connection, DatabaseError, transaction
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods
from slugify import slugify
from .forms import TicketForm, StatusForm, NoteForm
from .models import Ticket, Note

@require_GET
def live(request):
    return JsonResponse({"service": "studio-production-readiness", "status": "ok"})

@require_GET
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            database = cursor.fetchone() == (1,) and connection.vendor == "postgresql"
        # Explicitly query actual columns rather than relying on table names alone.
        list(Ticket.objects.values_list("id", "slug", "status")[:1])
        list(Note.objects.values_list("id", "body")[:1])
        from django.contrib.auth import get_user_model
        get_user_model().objects.exists()
        dependency = slugify("São Paulo") == "sao-paulo"
        ok = database and dependency
        return JsonResponse({"service": "studio-production-readiness",
                             "status": "ok" if ok else "unavailable",
                             "postgresql_verified": database, "schema_ready": True,
                             "external_dependency_verified": dependency,
                             "version": "1.0.0"}, status=200 if ok else 503)
    except DatabaseError:
        return JsonResponse({"status": "unavailable", "schema_ready": False}, status=503)

@login_required
@require_GET
def index(request):
    tickets = Ticket.objects.filter(owner=request.user)
    return render(request, "desk/index.html", {"tickets": tickets[:100],
                  "total": tickets.count(), "open_count": tickets.filter(status="open").count(),
                  "closed_count": tickets.filter(status="closed").count()})

@login_required
@require_http_methods(["GET", "POST"])
def new_ticket(request):
    form = TicketForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        ticket = form.save(commit=False)
        ticket.owner = request.user
        ticket.save()
        return redirect("ticket_detail", pk=ticket.pk)
    return render(request, "desk/new.html", {"form": form})

@login_required
@require_http_methods(["GET", "POST"])
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk, owner=request.user)
    status_form = StatusForm(initial={"status": ticket.status})
    note_form = NoteForm()
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "status":
            status_form = StatusForm(request.POST)
            if status_form.is_valid():
                with transaction.atomic():
                    current = get_object_or_404(Ticket.objects.select_for_update(), pk=pk, owner=request.user)
                    current.status = status_form.cleaned_data["status"]
                    current.save(update_fields=["status", "updated_at"])
                return redirect("ticket_detail", pk=pk)
        elif action == "note":
            note_form = NoteForm(request.POST)
            if note_form.is_valid():
                with transaction.atomic():
                    current = get_object_or_404(Ticket.objects.select_for_update(), pk=pk, owner=request.user)
                    note = note_form.save(commit=False)
                    note.ticket = current
                    note.save()
                    current.save(update_fields=["updated_at"])
                return redirect("ticket_detail", pk=pk)
        elif action == "delete":
            ticket.delete()
            return redirect("index")
        else:
            return HttpResponseBadRequest("Invalid action")
    return render(request, "desk/detail.html", {"ticket": ticket, "notes": ticket.notes.all()[:200],
                  "status_form": status_form, "note_form": note_form})

@login_required
@require_GET
def api_tickets(request):
    response = JsonResponse({"tickets": list(Ticket.objects.filter(owner=request.user)
                            .values("id", "title", "slug", "status", "updated_at")[:100])})
    response["Cache-Control"] = "private, no-store"
    return response
