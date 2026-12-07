from django.db.models import Sum

from apps.payments.accounting.expressions import PaymentExpressions
from apps.payments.models import DetallePago


class Movements:
    @staticmethod
    def annotated():
        return DetallePago.objects.annotate(
            tipo_movimiento=PaymentExpressions.movement_kind(),
            monto_movimiento=PaymentExpressions.signed_amount(),
        )

    @classmethod
    def queryset(cls):
        return cls.annotated().filter(pago__is_removed=False)

    @staticmethod
    def between(queryset, start, end):
        return queryset.filter(fecha_pago__date__gte=start, fecha_pago__date__lte=end)

    @staticmethod
    def totals(queryset):
        return queryset.aggregate(
            total_ingresos=Sum("monto_pago", filter=PaymentExpressions.incoming()),
            total_egresos=Sum("monto_pago", filter=~PaymentExpressions.incoming()),
            total_neto=PaymentExpressions.net_paid(),
        )
