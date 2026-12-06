from rest_framework.exceptions import NotFound

from apis.common import errors, messages
from apps.appointments.access import visible_appointments
from apps.appointments.models import Cita
from apps.payments.choices import EstadoPago
from apps.payments.models import Pago


class PaymentLookup:
    @staticmethod
    def pending(user, pk, lock=False):
        appointments = visible_appointments(user).filter(estado=Cita.EstadoChoices.COMPLETADA)
        payments = Pago.objects.filter(cita__in=appointments).select_related("atendido_por")
        if lock:
            payments = payments.select_for_update(of=("self",))
        payment = payments.filter(pk=pk).first()
        if payment is None:
            raise NotFound(PaymentLookup.missing_message(pk))
        if payment.estado_pago != EstadoPago.PENDIENTE:
            raise errors.Conflict(messages.PAYMENT_SETTLED)
        return payment

    @staticmethod
    def missing_message(pk):
        if Pago.objects.filter(pk=pk).exists():
            return messages.APPOINTMENT_NOT_YOURS
        return messages.PAYMENT_NOT_FOUND
