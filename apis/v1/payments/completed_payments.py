from calendar import monthrange
from datetime import datetime

from django.utils import timezone

from apps.common.utils.search import contains_ignoring_accents
from apps.payments.accounting.completed_payments import CompletedPayments


class CompletedPaymentsMonth:
    FORMAT = "%Y-%m"

    def __init__(self, value=None, today=None):
        day = datetime.strptime(value, self.FORMAT).date() if value else (today or timezone.localdate())
        self.year, self.month = day.year, day.month

    @property
    def label(self):
        return f"{self.year:04d}-{self.month:02d}"

    @property
    def start(self):
        return timezone.make_aware(datetime(self.year, self.month, 1))

    @property
    def end(self):
        last_day = monthrange(self.year, self.month)[1]
        return timezone.make_aware(datetime(self.year, self.month, last_day, 23, 59))


class CompletedPaymentsPage:
    SIZE = 30
    ORDERING = ("-fecha_cita", "-pk")

    def __init__(self, month, search="", page=1):
        self.month = month
        self.search = (search or "").strip()
        self.page = max(page, 1)

    def queryset(self):
        payments = CompletedPayments.between(
            CompletedPayments.queryset(), self.month.start, self.month.end
        )
        if self.search:
            payments = payments.filter(contains_ignoring_accents("cliente_nombre", self.search))
        return payments

    @staticmethod
    def row(payment):
        return {
            "payment_id": payment.pk,
            "appointment_id": payment.cita_id,
            "client": payment.cliente_nombre,
            "appointment_date": payment.fecha_cita,
            "amount": int(payment.total_cita),
        }

    def build(self):
        payments = self.queryset()
        start = (self.page - 1) * self.SIZE
        rows = list(payments.order_by(*self.ORDERING)[start : start + self.SIZE + 1])
        return {
            "month": self.month.label,
            "count": payments.count(),
            "total": int(CompletedPayments.total(payments)),
            "page": self.page,
            "has_next": len(rows) > self.SIZE,
            "results": [self.row(payment) for payment in rows[: self.SIZE]],
        }
