import csv
import io
import re
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from .models import Shift, Punch, Review


def timestamp(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        raise ValueError("Use YYYY-MM-DD HH:MM:SS for each timestamp.")


def rows(upload, columns):
    if upload.size > 2_000_000:
        raise ValueError("CSV size limit is 2 MB.")
    reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != columns:
        raise ValueError("Expected columns: " + ", ".join(columns))
    for row in reader:
        if None in row or any(not value or not value.strip() for value in row.values()):
            raise ValueError(f"Missing or extra field on CSV line {reader.line_num}.")
        yield {key: value.strip() for key, value in row.items()}


def record_roster(row):
    employee = row["employee"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}", employee):
        raise ValueError("Use a short alphanumeric employee ID.")
    start, end = timestamp(row["start"]), timestamp(row["end"])
    if not start < end <= start + timedelta(hours=24):
        raise ValueError("Shift duration must be positive and at most 24 hours.")
    if not re.fullmatch(r"[0-9]{1,7}(\.[0-9]{1,2})?", row["hourly_rate"]):
        raise ValueError("Invalid hourly rate.")
    rate = Decimal(row["hourly_rate"])
    existing = Shift.objects.filter(employee=employee, start=start).first()
    if existing:
        if (end, rate) != (existing.end, existing.rate):
            raise ValueError("Roster conflicts with an existing shift.")
        return 0
    if Shift.objects.filter(employee=employee, start__lt=end, end__gt=start).exists():
        raise ValueError("Overlapping shifts for " + employee)
    Shift.objects.create(employee=employee, start=start, end=end, rate=rate)
    return 1


def snapshot(s):
    return f"{'Approved' if s.approved else 'Pending'} | {s.paid_start or '—'} / {s.paid_end or '—'}"


def record_punch(row, actor):
    stamp, kind = timestamp(row["timestamp"]), row["type"]
    if kind not in ("IN", "OUT"):
        raise ValueError("Punch type must be IN or OUT.")
    scope = Shift.objects.select_for_update().filter(employee=row["employee"])
    # At a shared boundary, an OUT closes the earlier shift and an IN opens the next.
    if kind == "IN":
        scope = scope.filter(start__lte=stamp, end__gt=stamp)
    else:
        scope = scope.filter(start__lt=stamp, end__gte=stamp)
    shift = scope.first()
    if not shift:
        raise ValueError(f"No roster window for {row['employee']} at {stamp}. Check the roster.")
    _, added = Punch.objects.get_or_create(shift=shift, stamp=stamp, kind=kind)
    if added:
        before = snapshot(shift)
        if shift.approved:
            shift.approved = False
            shift.paid_start = shift.paid_end = None
            Review.objects.create(shift=shift, actor=actor, reason="New raw punch. Review reopened.",
                                  before=before, after=snapshot(shift))
        shift.revision += 1
        shift.save()
    return int(added)


@transaction.atomic
def import_files(roster, punches, actor):
    from django.db import connection
    if connection.vendor == "postgresql":
        # A roster may not exist yet. Serialize imports even for new employee IDs.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(730111)")
    count = [0, 0]
    if roster:
        for row in rows(roster, ["employee","start","end","hourly_rate"]):
            count[0] += record_roster(row)
    if punches:
        for row in rows(punches, ["employee","timestamp","type"]):
            count[1] += record_punch(row, actor)
    return count


def actual(s):
    events = list(s.punches.all())
    ins = [p.stamp for p in events if p.kind == "IN"]
    outs = [p.stamp for p in events if p.kind == "OUT"]
    first = ins[0] if len(ins) == 1 else None
    last = outs[0] if len(outs) == 1 else None
    if not events:
        issue = "No punches"
    elif len(ins) > 1 or len(outs) > 1:
        issue = "Multiple punches"
    elif not first:
        issue = "Missing check-in"
    elif not last:
        issue = "Missing checkout"
    elif first >= last:
        issue = "Reversed punches"
    else:
        issue = "Ready for approval"
    return first, last, issue


@transaction.atomic
def approve(pk, revision, start, end, reason, actor):
    s = Shift.objects.select_for_update().get(pk=pk)
    if s.revision != revision:
        raise ValueError("This shift changed. Reload it before approving.")
    if not reason.strip() or not s.start <= start < end <= s.end:
        raise ValueError("Supply a reason and a positive interval inside the roster window.")
    a, b, issue = actual(s)
    before = snapshot(s) if s.approved else f"{issue} | {a or '—'} / {b or '—'}"
    s.approved, s.paid_start, s.paid_end = True, start, end
    s.revision += 1
    s.save()
    Review.objects.create(shift=s, actor=actor, reason=reason.strip(), before=before, after=snapshot(s))


def amounts(s):
    seconds = Decimal(int((s.paid_end - s.paid_start).total_seconds()))
    hours = seconds / Decimal(3600)
    return (hours.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
            (hours * s.rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
