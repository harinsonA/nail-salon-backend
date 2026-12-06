from django.db.models import Sum

from apps.common.utils.search import contains_ignoring_accents
from apps.payments.accounting import PaymentExpressions
from apps.payments.accounting.debts import Debts


class DebtorsPage:
    SIZE = 30
    ORDERING = ("cliente_nombre", "-fecha_cita", "pk")

    def __init__(self, search="", page=1):
        self.search = (search or "").strip()
        self.page = max(page, 1)

    def queryset(self):
        debts = PaymentExpressions.with_appointment_summary(Debts.queryset())
        if self.search:
            debts = debts.filter(contains_ignoring_accents("cliente_nombre", self.search))
        return debts

    @staticmethod
    def row(debt):
        return {
            "payment_id": debt.pk,
            "appointment_id": debt.cita_id,
            "client": debt.cliente_nombre,
            "appointment_date": debt.fecha_cita,
            "balance": int(debt.saldo_pendiente),
        }

    def build(self):
        debts = self.queryset()
        total = debts.aggregate(total=Sum("saldo_pendiente"))["total"] or 0
        start = (self.page - 1) * self.SIZE
        rows = list(debts.order_by(*self.ORDERING)[start : start + self.SIZE + 1])
        return {
            "count": debts.count(),
            "total": int(total),
            "page": self.page,
            "has_next": len(rows) > self.SIZE,
            "results": [self.row(debt) for debt in rows[: self.SIZE]],
        }
