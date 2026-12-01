import csv
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_http_methods
from .models import Shift
from .workflow import actual, amounts, approve, import_files, timestamp


def supervisor(view):
    @login_required
    @wraps(view)
    def checked(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return checked


@supervisor
@require_http_methods(["GET","POST"])
def dashboard(request):
    error = ""
    if request.method == "POST":
        try:
            roster, punches = request.FILES.get("roster"), request.FILES.get("punches")
            if not (roster or punches):
                raise ValueError("Choose at least one CSV.")
            n, m = import_files(roster, punches, request.user.username)
            request.session["notice"] = f"Added {n} shifts and {m} punches."
            return redirect("dashboard")
        except (ValueError, csv.Error) as exc:
            error = str(exc)
    shifts = list(Shift.objects.prefetch_related("punches").order_by("-start", "employee"))
    for s in shifts:
        s.status = "Approved" if s.approved else actual(s)[2]
        s.pay = amounts(s)[1] if s.approved else None
    return render(request,"dashboard.html", {"shifts":shifts, "error":error, "notice":request.session.pop("notice",""),
        "pending":sum(not s.approved for s in shifts)}, status=400 if error else 200)


@supervisor
@require_http_methods(["GET","POST"])
def detail(request, pk):
    s = get_object_or_404(Shift, pk=pk)
    error = ""
    if request.method == "POST":
        try:
            approve(pk, int(request.POST.get("revision","")), timestamp(request.POST.get("start")),
                    timestamp(request.POST.get("end")), request.POST.get("reason",""), request.user.username)
            return redirect("dashboard")
        except ValueError as exc:
            error = str(exc)
            s.refresh_from_db()
    a,b,status = actual(s)
    return render(request,"detail.html", {"s":s,"a":s.paid_start or a,"b":s.paid_end or b,
        "status":status,"error":error}, status=400 if error else 200)


@supervisor
def export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="approved-payroll.csv"'
    w = csv.writer(response)
    w.writerow(["employee","shift_start","approved_in","approved_out","hours","hourly_rate_inr","estimated_gross_inr"])
    for s in Shift.objects.filter(approved=True).order_by("start","employee"):
        hours, gross = amounts(s)
        w.writerow([s.employee,s.start,s.paid_start,s.paid_end,hours,s.rate,gross])
    return response
