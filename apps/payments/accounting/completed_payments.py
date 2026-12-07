from django.db.models import Sum

from apps.appointments.models import Cita
from apps.payments.accounting.constants import ZERO
from apps.payments.accounting.expressions import PaymentExpressions
from apps.payments.choices import EstadoPago
from apps.payments.models import Pago


class CompletedPayments:
    FILTERS = {
        "estado_pago__in": [EstadoPago.COMPLETADO],
        "cita__estado": Cita.EstadoChoices.COMPLETADA,
    }

    @staticmethod
    def summarized(queryset):
        return PaymentExpressions.with_appointment_summary(queryset)

    @classmethod
    def queryset(cls):
        return cls.summarized(Pago.objects.filter(**cls.FILTERS))

    @staticmethod
    def between(queryset, start, end):
        return queryset.filter(fecha_cita__gte=start, fecha_cita__lte=end)

    @staticmethod
    def total(queryset):
        return queryset.aggregate(total=Sum("total_cita"))["total"] or ZERO
