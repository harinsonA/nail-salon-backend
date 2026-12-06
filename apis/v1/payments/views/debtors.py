from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.response import Response

from apis.common.views import ApiView
from apis.v1.payments.debtors import DebtorsPage
from apis.v1.payments.serializers import DebtorsPageSerializer

"""========================================================================="""
# region ........ Views


class DebtorsView(ApiView):
    http_method_names = ["get"]

    @staticmethod
    def page_number(request):
        try:
            return int(request.query_params.get("page", 1))
        except ValueError:
            return 1

    @extend_schema(
        summary="Deudores",
        description=(
            "Una fila por deuda, con las mismas cuentas de Deudores en la web: pagos pendientes "
            "de citas completadas. Arriba la cantidad y el total adeudado. q busca por cliente."
        ),
        parameters=[
            OpenApiParameter("q", str, required=False),
            OpenApiParameter("page", int, required=False),
        ],
        responses=DebtorsPageSerializer,
    )
    def get(self, request, *args, **kwargs):
        page = DebtorsPage(request.query_params.get("q", ""), self.page_number(request))
        return Response(DebtorsPageSerializer(page.build()).data)


# endregion
"""========================================================================="""
