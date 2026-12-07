from datetime import date, datetime, time
from decimal import Decimal
from unittest import mock

from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from apis.v1.payments.completed_payments import CompletedPaymentsPage
from apps.appointments.models import Cita
from apps.clients.models import Cliente
from apps.common.custom_time_fields import MONTH_NUMBER_TO_NAME
from apps.common.utils.currency import Money
from apps.payments.choices import EstadoDetallePago, EstadoPago, MetodoPago, TipoDetallePago
from apps.payments.models import DetallePago, Pago
from apps.payments.views.payments.list import PaymentsListView
from apps.profiles.models import Perfil
from apps.tenancy.models import Negocio
from tests.apis.base import ApiTestCase

Rol = Perfil.Rol
Estado = Cita.EstadoChoices
TODAY = date(2026, 11, 20)


class CompletedPaymentsApiTests(ApiTestCase):
    esquema = "api_completed_payments"
    dominio = "api-completed-payments.localhost"

    def setUp(self):
        super().setUp()
        self.owner = self.log_in_as(Rol.PROPIETARIO)
        today = mock.patch(
            "apis.v1.payments.completed_payments.timezone.localdate", return_value=TODAY
        )
        today.start()
        self.addCleanup(today.stop)

    def payment(self, name, moment, total="20000", estado=Estado.COMPLETADA, estado_pago=EstadoPago.COMPLETADO):
        client = Cliente.objects.create(nombre=name, apellido="Soto")
        appointment = Cita.objects.create(
            cliente=client, fecha_agenda=moment.date(), hora_agenda=moment.time(), estado=estado
        )
        return Pago.objects.create(
            cita=appointment,
            monto_total_cita=Decimal(total),
            estado_pago=estado_pago,
            fecha_pago_completado=timezone.make_aware(moment),
            cliente_nombre=f"{name} Soto",
            fecha_cita=timezone.make_aware(moment),
        )

    def paid(self, payment, amount, tipo=None, estado=None):
        DetallePago.objects.create(
            pago=payment,
            fecha_pago=payment.fecha_cita,
            monto_pago=Decimal(amount),
            metodo_pago=MetodoPago.EFECTIVO,
            tipo_detalle=tipo,
            estado_detalle=estado,
            registrado_por=self.owner,
        )

    def completed(self, **params):
        return self.api_client.get(reverse("api_completed_payments"), params)

    def web(self, year, month):
        view = PaymentsListView()
        view.request = RequestFactory().get(
            "/", {"months": f"{MONTH_NUMBER_TO_NAME[month]} {year}"}
        )
        queryset = view.get_queryset()
        rows = {row.pk: int(row.total_cita) for row in queryset}
        return rows, view.additional_data(queryset)["total_cita"]

    def seed(self):
        self.payment("Paula", datetime(2026, 11, 1, 0, 0))
        restored = self.payment("Ángela", datetime(2026, 11, 14, 11, 0), total="27000")
        self.paid(restored, "8000", TipoDetallePago.ANTICIPO, EstadoDetallePago.RETENIDO_DEFINITIVO)
        self.paid(restored, "19000")
        self.payment("Elena", datetime(2026, 11, 30, 23, 30), total="15000")
        self.payment("Rosa", datetime(2026, 10, 31, 23, 0))
        self.payment("Marta", datetime(2026, 12, 1, 0, 0))
        self.payment("Inés", datetime(2026, 11, 10, 10, 0), estado=Estado.CANCELADA)
        self.payment("Luz", datetime(2026, 11, 12, 10, 0), estado_pago=EstadoPago.PENDIENTE)

    def test_rows_and_total_match_the_web(self):
        self.seed()
        for year, month in ((2026, 11), (2026, 10), (2026, 12)):
            with self.subTest(month=month):
                body = self.completed(month=f"{year}-{month:02d}").json()
                rows, total = self.web(year, month)
                self.assertEqual({row["payment_id"]: row["amount"] for row in body["results"]}, rows)
                self.assertEqual(Money.format(body["total"]), total)
                self.assertEqual(body["count"], len(rows))
        body = self.completed(month="2026-11").json()
        self.assertEqual(
            [(row["client"], row["amount"]) for row in body["results"]],
            [("Elena Soto", 15000), ("Ángela Soto", 19000), ("Paula Soto", 20000)],
        )
        self.assertEqual((body["month"], body["total"]), ("2026-11", 54000))

    def test_current_month_by_default(self):
        self.seed()
        body = self.completed().json()
        self.assertEqual((body["month"], body["count"], body["total"]), ("2026-11", 3, 54000))

    def test_invalid_month_is_rejected(self):
        self.assertEqual(self.completed(month="2026-13").status_code, 400)
        self.assertEqual(self.completed(month="noviembre").status_code, 400)

    def test_search_ignores_accents(self):
        self.seed()
        body = self.completed(month="2026-11", q="angela").json()
        self.assertEqual([row["client"] for row in body["results"]], ["Ángela Soto"])
        self.assertEqual((body["count"], body["total"]), (1, 19000))

    def test_pages(self):
        for day in range(1, 4):
            self.payment("Paula", datetime(2026, 11, day, 10, 0))
        with mock.patch.object(CompletedPaymentsPage, "SIZE", 2):
            first = self.completed().json()
            second = self.completed(page=2).json()
        self.assertEqual((len(first["results"]), first["has_next"]), (2, True))
        self.assertEqual((len(second["results"]), second["has_next"], second["page"]), (1, False, 2))
        self.assertEqual(first["count"], 3)

    def test_collaborator_is_forbidden(self):
        self.log_in_as(Rol.COLABORADOR)
        self.assertApiError(self.completed(), 403, "forbidden")

    def test_overdue_pauses_completed_payments(self):
        Negocio.objects.filter(pk=self.negocio.pk).update(estado=Negocio.Estado.MOROSO)
        self.assertApiError(self.completed(), 402, "payment_pending")
