from django.db import models


class Shift(models.Model):
    employee = models.CharField(max_length=80)
    start = models.DateTimeField()
    end = models.DateTimeField()
    rate = models.DecimalField(max_digits=9, decimal_places=2)
    approved = models.BooleanField(default=False)
    paid_start = models.DateTimeField(null=True)
    paid_end = models.DateTimeField(null=True)
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("employee", "start")]


class Punch(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="punches")
    stamp = models.DateTimeField()
    kind = models.CharField(max_length=3)

    class Meta:
        unique_together = [("shift", "stamp", "kind")]


class Review(models.Model):
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="history")
    actor = models.CharField(max_length=150)
    timestamp = models.DateTimeField(auto_now_add=True)
    reason = models.TextField()
    before = models.TextField()
    after = models.TextField()
