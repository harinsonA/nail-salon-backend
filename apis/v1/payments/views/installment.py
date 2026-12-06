from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response

from apis.common import errors, messages
from apis.common.idempotency import IdempotentWrite
from apis.common.views import ApiView
from apis.v1.appointments.saving import AppointmentSaving
from apis.v1.payments.installment import InstallmentCard, InstallmentData
from apis.v1.payments.lookup import PaymentLookup
from apis.v1.payments.serializers import (
    InstallmentCardSerializer,
    InstallmentRegisterSerializer,
    InstallmentSavedSerializer,
)
from apps.payments.accounting import AppointmentPaymentSummary
from apps.payments.installments import InstallmentForm, InstallmentRegisteredMessage

"""========================================================================="""
# region ........ Views


class InstallmentView(ApiView):
    http_method_names = ["get", "post"]

    @extend_schema(
        summary="Abrir Registrar abono",
        description=(
            "Total de la cita, lo pagado, el saldo y los pagos anteriores, con las mismas "
            "cuentas del modal de la web. Pago que no existe o no es de la colaboradora: 404; "
            "sin saldo pendiente: 409."
        ),
        responses=InstallmentCardSerializer,
    )
    def get(self, request, *args, **kwargs):
        payment = PaymentLookup.pending(request.user, kwargs["pk"])
        return Response(InstallmentCardSerializer(InstallmentCard(payment).build()).data)

    @transaction.atomic
    def register(self, request, pk):
        serializer = InstallmentRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changes = serializer.validated_data
        payment = PaymentLookup.pending(request.user, pk, lock=True)
        remaining = int(AppointmentPaymentSummary.for_payment(payment).pending())
        if remaining != changes["remaining"]:
            raise errors.Conflict(messages.APPOINTMENT_PAYMENT_CHANGED)
        form = InstallmentForm(
            data=InstallmentData.for_form(changes),
            instance=payment,
            pending_payment_amount=remaining,
        )
        if not form.is_valid():
            raise serializers.ValidationError(InstallmentData.errors(form))
        fully_paid = form.register(request.user)
        body = {
            "message": InstallmentRegisteredMessage.text(payment, fully_paid),
            "fully_paid": fully_paid,
            "appointment": AppointmentSaving.reloaded(payment.cita),
        }
        return Response(InstallmentSavedSerializer(body).data)

    @extend_schema(
        summary="Registrar abono",
        description=(
            "Mismo formulario y motor de la web. remaining es el saldo que vio la app: si "
            "cambió, responde 409 y no registra. Un reintento con la misma Idempotency-Key "
            "devuelve la misma respuesta."
        ),
        request=InstallmentRegisterSerializer,
        responses=InstallmentSavedSerializer,
    )
    def post(self, request, *args, **kwargs):
        return IdempotentWrite(request).run(lambda: self.register(request, kwargs["pk"]))


# endregion
"""========================================================================="""
