from django.http import JsonResponse
from django.utils.functional import cached_property
from rest_framework.status import HTTP_200_OK, HTTP_400_BAD_REQUEST

from apps.common.utils.currency import Money
from apps.common.utils.dates import format_date_time
from apps.common.utils.text import user_display_name
from apps.common.utils.utils import get_errors_to_response
from apps.payments.accounting import AppointmentPaymentSummary
from apps.payments.installments import InstallmentForm, InstallmentRegisteredMessage
from apps.payments.models import Pago

"""========================================================================="""
# region ........ Mixins


class PaymentInstallmentMixin:
    template_name = "debtors/_add_payment.html"
    model = Pago
    form_class = InstallmentForm

    @cached_property
    def summary(self):
        return AppointmentPaymentSummary.for_payment(self.object)

    def pending_amount(self):
        return self.summary.pending()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["pending_payment_amount"] = int(self.pending_amount())
        return kwargs

    def attended_by(self):
        payment = self.object
        if payment.atendido_por_id:
            return user_display_name(payment.atendido_por)
        return payment.atendido_por_nombre or "—"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.object
        total = self.summary.total()
        paid = self.summary.paid()
        pending = self.summary.pending()
        context.update(
            {
                "modal_url": self.request.path,
                "cliente_nombre": payment.cliente_nombre,
                "fecha_cita": format_date_time(payment.fecha_cita)
                if payment.fecha_cita
                else "—",
                "atendido_por": self.attended_by(),
                "total": Money.format(total),
                "pagado": Money.format(paid),
                "saldo": Money.format(pending),
                "payment_config": {
                    "total": int(total),
                    "paid": int(paid),
                    "balance": int(pending),
                },
                "abonos": self.summary.rows(),
                "reservas": self.summary.reservation_lines(),
            }
        )
        return context

    def form_valid(self, form):
        fully_paid = form.register(self.request.user)
        message = InstallmentRegisteredMessage.text(self.object, fully_paid)
        return JsonResponse({"message": message}, status=HTTP_200_OK)

    def form_invalid(self, form):
        errors = get_errors_to_response(form.errors)
        return JsonResponse({"errors": errors}, status=HTTP_400_BAD_REQUEST)


# endregion
"""========================================================================="""
