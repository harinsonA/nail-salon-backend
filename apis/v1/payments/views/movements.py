from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from apis.common.views import ApiView
from apis.v1.payments.movements import MovementsPage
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
            "period: current_month (por defecto), last_month o range con date_from y date_to."
        ),
        parameters=[MovementsQuerySerializer],
        responses=MovementsPageSerializer,
    )
    def get(self, request, *args, **kwargs):
        query = MovementsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        page = MovementsPage(query.resolved_period(), query.validated_data["page"])
        return Response(MovementsPageSerializer(page.build()).data)


# endregion
"""========================================================================="""
