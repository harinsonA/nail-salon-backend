from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from apis.common.views import ApiView
from apis.v1.payments.serializers import (
    CompletedPaymentsPageSerializer,
    CompletedPaymentsQuerySerializer,
)

"""========================================================================="""
# region ........ Views


class CompletedPaymentsView(ApiView):
    http_method_names = ["get"]

    @extend_schema(
        summary="Pagos completados",
        description=(
            "Pagos completados de citas completadas del mes, con las mismas cuentas de Pagos "
            "completados en la web: se filtra por la fecha de la cita y el monto es el total "
            "de la cita sin lo retenido. month (AAAA-MM, por defecto el mes actual); q busca "
            "por cliente. Arriba la cantidad y el total del mes."
        ),
        parameters=[CompletedPaymentsQuerySerializer],
        responses=CompletedPaymentsPageSerializer,
    )
    def get(self, request, *args, **kwargs):
        query = CompletedPaymentsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(
            CompletedPaymentsPageSerializer(query.completed_payments_page().build()).data
        )


# endregion
"""========================================================================="""
