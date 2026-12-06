from apps.common.utils.text import user_display_name
from apps.payments.accounting import AppointmentPaymentSummary
from apps.payments.installments.form import FULL_PAYMENT_LABEL


class InstallmentCard:
    def __init__(self, payment):
        self.payment = payment
        self.summary = AppointmentPaymentSummary.for_payment(payment)

    def attended_by(self):
        if self.payment.atendido_por_id:
            return user_display_name(self.payment.atendido_por)
        return self.payment.atendido_por_nombre or "—"

    def build(self):
        payment = self.payment
        return {
            "id": payment.pk,
            "appointment_id": payment.cita_id,
            "client": payment.cliente_nombre,
            "appointment_date": payment.fecha_cita,
            "attended_by": self.attended_by(),
            "total": int(self.summary.total()),
            "paid": int(self.summary.paid()),
            "remaining": int(self.summary.pending()),
            "full_payment_label": FULL_PAYMENT_LABEL,
            "payments": self.summary.rows(),
            "reservations": self.summary.reservation_lines(),
        }


class InstallmentData:
    API_FIELDS = {
        "down_payment": "monto_pago",
        "payment_method": "metodo_pago",
        "payment_reference": "referencia_pago",
        "payment_date": "fecha_pago",
        "payment_time": "hora_pago",
        "observations": "notas_detalle",
        "__all__": "non_field_errors",
    }

    @staticmethod
    def for_form(changes):
        amount = changes.get("monto_pago")
        return {
            "full_payment": "on" if changes["full_payment"] else "",
            "down_payment": "" if amount is None else str(amount),
            "payment_method": changes.get("metodo_pago") or "",
            "payment_reference": changes.get("referencia_pago") or "",
            "payment_date": changes.get("fecha_pago") or "",
            "payment_time": changes.get("hora_pago") or "",
            "observations": changes.get("notas_detalle") or "",
        }

    @classmethod
    def errors(cls, form):
        return {cls.API_FIELDS.get(name, name): messages for name, messages in form.errors.items()}
