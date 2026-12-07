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
    def of_method(queryset, method):
        return queryset.filter(metodo_pago=method) if method else queryset

    @staticmethod
    def of_kind(queryset, kind):
        return queryset.filter(tipo_movimiento=kind) if kind else queryset

    @staticmethod
    def by_method(queryset, expense=False):
        incoming = PaymentExpressions.incoming()
        return list(
            queryset.filter(~incoming if expense else incoming)
            .values("metodo_pago")
            .annotate(total=Sum("monto_pago"))
            .filter(total__gt=0)
            .order_by("-total", "metodo_pago")
        )

    @staticmethod
    def totals(queryset):
        return queryset.aggregate(
            total_ingresos=Sum("monto_pago", filter=PaymentExpressions.incoming()),
            total_egresos=Sum("monto_pago", filter=~PaymentExpressions.incoming()),
            total_neto=PaymentExpressions.net_paid(),
        )
