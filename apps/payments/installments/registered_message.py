from apps.common.utils.dates import format_date_time


class InstallmentRegisteredMessage:
    @staticmethod
    def text(payment, fully_paid):
        when = format_date_time(payment.fecha_cita) if payment.fecha_cita else "—"
        if fully_paid:
            return f"La deuda de {payment.cliente_nombre} para la cita del {when} fue pagada completamente."
        return f"Abono registrado para {payment.cliente_nombre}, cita del {when}."
