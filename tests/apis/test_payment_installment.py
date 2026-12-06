from datetime import date, datetime, time
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone

from apps.appointments.models import Cita, DetalleCita
from apps.clients.models import Cliente
from apps.payments.choices import EstadoDetallePago, EstadoPago, MetodoPago, TipoDetallePago
from apps.payments.models import DetallePago, Pago
from apps.profiles.models import Perfil
from apps.tenancy.models import Negocio
from tests.apis.base import ApiTestCase

Rol = Perfil.Rol


class PaymentInstallmentApiTests(ApiTestCase):
    esquema = "api_payment_installment"
    dominio = "api-payment-installment.localhost"

    def setUp(self):
        super().setUp()
        self.owner = self.log_in_as(Rol.PROPIETARIO)
        self.client_row = Cliente.objects.create(nombre="Paula", apellido="Herrera")

    def debt(self, assigned=None, paid="5000", estado_pago=EstadoPago.PENDIENTE):
        appointment = Cita.objects.create(
            cliente=self.client_row,
            fecha_agenda=date(2026, 11, 16),
            hora_agenda=time(9, 30),
            estado=Cita.EstadoChoices.COMPLETADA,
            asignado_a=assigned or self.owner,
        )
        DetalleCita.objects.create(
            cita=appointment,
            nombre_servicio="Manicure",
            precio_servicio=Decimal("18000"),
            precio_acordado=Decimal("18000"),
        )
        payment = Pago.objects.create(
            cita=appointment,
            monto_total_cita=Decimal("18000"),
            estado_pago=estado_pago,
            cliente_nombre="Paula Herrera",
            fecha_cita=timezone.make_aware(datetime(2026, 11, 16, 9, 30)),
            atendido_por=assigned or self.owner,
        )
        DetallePago.objects.create(
            pago=payment,
            fecha_pago=timezone.make_aware(datetime(2026, 11, 16, 10, 45)),
            monto_pago=Decimal(paid),
            metodo_pago=MetodoPago.EFECTIVO,
            registrado_por=self.owner,
        )
        return payment

    def url(self, payment):
        return reverse("api_payment_installment", args=[payment.pk])

    def open(self, payment):
        return self.api_client.get(self.url(payment))

    def register(self, payment, key=None, **body):
        data = {
            "full_payment": False,
            "monto_pago": 3000,
            "metodo_pago": MetodoPago.TRANSFERENCIA,
            "referencia_pago": "op-1",
            "fecha_pago": "2026-11-18",
            "hora_pago": "10:30",
            "notas_detalle": "Paga el resto el viernes",
            "remaining": 13000,
            **body,
        }
        headers = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
        return self.api_client.post(self.url(payment), data, format="json", **headers)

    def installments(self, payment):
        return list(DetallePago.objects.filter(pago=payment, tipo_detalle=TipoDetallePago.ABONO))

    def test_open_brings_totals_and_previous_payments(self):
        payment = self.debt()
        response = self.open(payment)
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual((body["total"], body["paid"], body["remaining"]), (18000, 5000, 13000))
        self.assertEqual(body["client"], "Paula Herrera")
        self.assertEqual(body["appointment_id"], payment.cita_id)
        self.assertEqual(body["attended_by"], "Ana Rojas")
        self.assertEqual(body["full_payment_label"], "Pagar el saldo completo")
        [previous] = body["payments"]
        self.assertEqual((previous["method"], previous["amount"]), ("Efectivo", "$5.000"))
        self.assertEqual(body["reservations"], [])

    def test_partial_installment_keeps_the_debt(self):
        payment = self.debt()
        response = self.register(payment)
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertFalse(body["fully_paid"])
        self.assertIn("Abono registrado para Paula Herrera", body["message"])
        self.assertEqual(body["appointment"]["id"], payment.cita_id)
        payment.refresh_from_db()
        self.assertEqual(payment.estado_pago, EstadoPago.PENDIENTE)
        [row] = self.installments(payment)
        self.assertEqual(
            (row.monto_pago, row.metodo_pago, row.referencia_pago, row.notas_detalle),
            (Decimal("3000"), MetodoPago.TRANSFERENCIA, "op-1", "Paga el resto el viernes"),
        )
        self.assertEqual(
            timezone.localtime(row.fecha_pago).replace(tzinfo=None), datetime(2026, 11, 18, 10, 30)
        )
        self.assertEqual(row.registrado_por, self.owner)

    def test_full_payment_settles(self):
        payment = self.debt()
        response = self.register(payment, full_payment=True, monto_pago=None)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()["fully_paid"])
        self.assertIn("fue pagada completamente", response.json()["message"])
        payment.refresh_from_db()
        self.assertEqual(payment.estado_pago, EstadoPago.COMPLETADO)
        [row] = self.installments(payment)
        self.assertEqual(row.monto_pago, Decimal("13000"))

    def test_amount_over_the_balance_is_rejected_like_the_web(self):
        payment = self.debt()
        response = self.register(payment, monto_pago=14000)
        self.assertApiError(response, 400, "invalid_data")
        self.assertIn("$13.000", response.json()["fields"]["monto_pago"][0])
        self.assertEqual(self.installments(payment), [])

    def test_zero_is_rejected(self):
        response = self.register(self.debt(), monto_pago=0)
        self.assertApiError(response, 400, "invalid_data")
        self.assertIn("monto_pago", response.json()["fields"])

    def test_missing_date_is_a_field_error(self):
        response = self.register(self.debt(), fecha_pago="")
        self.assertApiError(response, 400, "invalid_data")
        self.assertIn("fecha_pago", response.json()["fields"])

    def test_balance_changed_elsewhere_is_a_conflict(self):
        payment = self.debt()
        self.assertApiError(self.register(payment, remaining=18000), 409, "conflict")
        self.assertEqual(self.installments(payment), [])

    def test_settled_payment_is_a_conflict(self):
        payment = self.debt(paid="18000", estado_pago=EstadoPago.COMPLETADO)
        self.assertApiError(self.open(payment), 409, "conflict")
        self.assertApiError(self.register(payment), 409, "conflict")

    def test_retry_with_the_same_key_registers_once(self):
        payment = self.debt()
        first = self.register(payment, key="abono-1")
        second = self.register(payment, key="abono-1")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(len(self.installments(payment)), 1)

    def test_collaborator_only_pays_her_own_like_the_web(self):
        collaborator = self.make_user(Rol.COLABORADOR)
        own = self.debt(assigned=collaborator)
        others = self.debt()
        self.api_client.force_authenticate(collaborator)
        self.assertEqual(self.open(own).status_code, 200)
        self.assertApiError(self.open(others), 404, "not_found")
        self.assertEqual(self.register(own).status_code, 200)

    def test_overdue_still_allows_it_like_the_web_calendar(self):
        Negocio.objects.filter(pk=self.negocio.pk).update(estado=Negocio.Estado.MOROSO)
        self.assertEqual(self.register(self.debt()).status_code, 200)

    def test_reservation_lines_come_like_the_web(self):
        payment = self.debt()
        DetallePago.objects.create(
            pago=payment,
            fecha_pago=timezone.now(),
            monto_pago=Decimal("2000"),
            metodo_pago=MetodoPago.TRANSFERENCIA,
            tipo_detalle=TipoDetallePago.RESERVA,
            estado_detalle=EstadoDetallePago.VIGENTE,
            registrado_por=self.owner,
        )
        body = self.open(payment).json()
        self.assertEqual(len(body["reservations"]), 1)
        self.assertEqual(body["reservations"][0]["amount"], "$2.000")
