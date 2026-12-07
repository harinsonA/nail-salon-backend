from datetime import timedelta

from django.utils import timezone

from apps.home.calendar_month import CalendarMonth
from apps.payments.accounting import Movements, PaymentLabels
from apps.payments.choices import TipoMovimiento


class MovementsPeriod:
    CURRENT_MONTH = "current_month"
    LAST_MONTH = "last_month"
    RANGE = "range"
    CHOICES = (CURRENT_MONTH, LAST_MONTH, RANGE)

    def __init__(self, period=CURRENT_MONTH, start=None, end=None, today=None):
        self.period = period
        self.today = today or timezone.localdate()
        self.start, self.end = self.dates(start, end)

    @staticmethod
    def month_dates(month):
        return month.start, month.end - timedelta(days=1)

    def dates(self, start, end):
        month = CalendarMonth(self.today)
        if self.period == self.LAST_MONTH:
            return self.month_dates(month.previous)
        if self.period == self.RANGE:
            return (end, start) if start > end else (start, end)
        return self.month_dates(month)


class MovementKind:
    INCOME = "income"
    EXPENSE = "expense"
    CHOICES = (INCOME, EXPENSE)
    TO_MODEL = {INCOME: TipoMovimiento.INGRESO, EXPENSE: TipoMovimiento.EGRESO}


class MovementsPage:
    SIZE = 30
    ORDERING = ("-fecha_pago", "-pk")

    def __init__(self, period, page=1, method=None, movement=None):
        self.period = period
        self.page = max(page, 1)
        self.method = method or None
        self.movement = movement or None

    def queryset(self):
        movements = Movements.between(Movements.queryset(), self.period.start, self.period.end)
        movements = Movements.of_method(movements, self.method)
        return Movements.of_kind(movements, MovementKind.TO_MODEL.get(self.movement))

    def by_method(self, movements):
        expense = self.movement == MovementKind.EXPENSE
        return [
            {
                "method": item["metodo_pago"],
                "method_label": PaymentLabels.method(item["metodo_pago"]),
                "amount": self.amount(item["total"]),
            }
            for item in Movements.by_method(movements, expense=expense)
        ]

    @staticmethod
    def amount(value):
        return int(value or 0)

    @classmethod
    def row(cls, movement):
        return {
            "id": movement.pk,
            "appointment_id": movement.pago.cita_id,
            "appointment_date": movement.pago.fecha_cita,
            "client": movement.pago.cliente_nombre,
            "payment_date": movement.fecha_pago,
            "method": movement.metodo_pago,
            "method_label": PaymentLabels.method(movement.metodo_pago),
            "is_expense": movement.tipo_movimiento == TipoMovimiento.EGRESO,
            "amount": cls.amount(movement.monto_movimiento),
        }

    def build(self):
        movements = self.queryset()
        totals = Movements.totals(movements)
        start = (self.page - 1) * self.SIZE
        rows = list(
            movements.select_related("pago").order_by(*self.ORDERING)[start : start + self.SIZE + 1]
        )
        return {
            "period": self.period.period,
            "date_from": self.period.start,
            "date_to": self.period.end,
            "method": self.method,
            "movement": self.movement,
            "count": movements.count(),
            "income": self.amount(totals["total_ingresos"]),
            "expense": self.amount(totals["total_egresos"]),
            "net": self.amount(totals["total_neto"]),
            "by_method": self.by_method(movements),
            "page": self.page,
            "has_next": len(rows) > self.SIZE,
            "results": [self.row(movement) for movement in rows[: self.SIZE]],
        }
