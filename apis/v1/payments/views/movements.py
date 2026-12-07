from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from apis.common.views import ApiView
from apis.v1.payments.serializers import MovementsPageSerializer, MovementsQuerySerializer

"""========================================================================="""
# region ........ Views


class MovementsView(ApiView):
    http_method_names = ["get"]

    @extend_schema(
        summary="Movimientos",
        description=(
            "Pagos y devoluciones del período, con las mismas cuentas de Movimientos en la web: "
            "se filtra por la fecha del pago y la devolución es egreso, con el monto en negativo. "
            "period: current_month (por defecto), last_month o range con date_from y date_to. "
            "method (EFECTIVO, TARJETA, TRANSFERENCIA, CHEQUE) y movement (income o expense) "
            "filtran como en la web; by_method suma por método los ingresos, o los egresos "
            "con movement=expense, de lo que queda filtrado."
        ),
        parameters=[MovementsQuerySerializer],
        responses=MovementsPageSerializer,
    )
    def get(self, request, *args, **kwargs):
        query = MovementsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(MovementsPageSerializer(query.movements_page().build()).data)


# endregion
"""========================================================================="""
