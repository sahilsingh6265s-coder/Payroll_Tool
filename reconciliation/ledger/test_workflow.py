from pathlib import Path
import csv
import io
import pytest
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Shift, Punch, Review

pytestmark = pytest.mark.django_db
SAMPLES = Path(__file__).resolve().parents[1] / "samples"


@pytest.fixture
def supervisor(client):
    client.force_login(User.objects.create_user("supervisor", is_staff=True))
    return client


def upload(name, data=None):
    return SimpleUploadedFile(name, (SAMPLES/name).read_bytes() if data is None else data.encode())


def load(client):
    return client.post("/", {"roster":upload("roster.csv"), "punches":upload("punches.csv")})


def payroll(client):
    return list(csv.DictReader(io.StringIO(client.get("/export/").content.decode())))


def approve(client,s,revision=None):
    return client.post(f"/shift/{s.pk}/", {"start":"2026-11-23 22:00:00","end":"2026-11-24 06:00:00",
        "reason":"Compared against supervisor log","revision":s.revision if revision is None else revision})


def test_overnight_and_replay(supervisor):
    assert load(supervisor).status_code == 302
    assert b"Missing checkout" in supervisor.get("/").content
    assert payroll(supervisor) == []
    s = Shift.objects.get(employee="EMP-001")
    assert approve(supervisor,s).status_code == 302
    assert load(supervisor).status_code == 302
    assert Punch.objects.count() == 3
    row, = payroll(supervisor)
    assert (row["employee"],row["hours"],row["estimated_gross_inr"]) == ("EMP-001","8.0000","1600.00")


def test_correction_and_reopen(supervisor):
    load(supervisor)
    s = Shift.objects.get(employee="EMP-002")
    assert approve(supervisor,s).status_code == 302
    assert s.punches.count() == 1
    history = s.history.get()
    assert history.actor == "supervisor" and "Missing checkout" in history.before
    late = "employee,timestamp,type\nEMP-002,2026-11-24 05:30:00,OUT\n"
    supervisor.post("/", {"punches":upload("late.csv",late)})
    assert payroll(supervisor) == []
    assert "reopened" in s.history.latest("pk").reason
    assert approve(supervisor,s).status_code == 400


def test_invalid_import_atomic(supervisor):
    bad = "employee,timestamp,type\nEMP-001,2026-11-23 22:00:00,IN\nUNKNOWN,2026-11-23 22:00:00,OUT\n"
    assert supervisor.post("/",{"roster":upload("roster.csv"),"punches":upload("bad.csv",bad)}).status_code == 400
    assert not Shift.objects.exists() and not Punch.objects.exists()


def test_access_control(client):
    assert client.get("/export/").status_code == 302
    client.force_login(User.objects.create_user("worker"))
    assert client.get("/export/").status_code == 403
    assert load(client).status_code == 403


def test_invalid_review(supervisor):
    load(supervisor)
    s = Shift.objects.first()
    assert supervisor.get(f"/shift/{s.pk}/").status_code == 200
    assert supervisor.post(f"/shift/{s.pk}/",{"start":"bad","revision":s.revision}).status_code == 400
    assert not Review.objects.exists()


def test_adjacent_shifts(supervisor):
    roster = (SAMPLES/"roster.csv").read_text() + "EMP-001,2026-11-24 06:00:00,2026-11-24 14:00:00,200\n"
    punches = (SAMPLES/"punches.csv").read_text() + "EMP-001,2026-11-24 06:00:00,IN\n"
    assert supervisor.post("/",{"roster":upload("r.csv",roster),"punches":upload("p.csv",punches)}).status_code == 302
    morning = Shift.objects.latest("start")
    assert morning.punches.get().kind == "IN"


def test_overlapping_roster(supervisor):
    load(supervisor)
    bad = "employee,start,end,hourly_rate\nEMP-001,2026-11-23 23:00:00,2026-11-24 07:00:00,250\n"
    assert supervisor.post("/",{"roster":upload("r.csv",bad)}).status_code == 400
    assert Shift.objects.count() == 2
