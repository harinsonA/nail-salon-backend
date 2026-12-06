from datetime import date, datetime, time
from decimal import Decimal
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from apis.v1.payments.debtors import DebtorsPage
from apps.appointments.models import Cita
from apps.clients.models import Cliente
from apps.payments.choices import EstadoDetallePago, EstadoPago, MetodoPago, TipoDetallePago
from apps.payments.models import DetallePago, Pago
from apps.payments.views.debtors.list import DebtorsListView
from apps.profiles.models import Perfil
from apps.tenancy.models import Negocio
from tests.apis.base import ApiTestCase

Rol = Perfil.Rol
Estado = Cita.EstadoChoices


class DebtorsApiTests(ApiTestCase):
    esquema = "api_debtors"
    dominio = "api-debtors.localhost"

    def setUp(self):
        super().setUp()
        self.owner = self.log_in_as(Rol.PROPIETARIO)

    def debt(self, name, day, total="20000", estado=Estado.COMPLETADA, estado_pago=EstadoPago.PENDIENTE):
        client = Cliente.objects.create(nombre=name, apellido="Soto")
        appointment = Cita.objects.create(
            cliente=client, fecha_agenda=day, hora_agenda=time(10, 0), estado=estado
        )
        return Pago.objects.create(
            cita=appointment,
            monto_total_cita=Decimal(total),
            estado_pago=estado_pago,
            cliente_nombre=f"{name} Soto",
            fecha_cita=timezone.make_aware(datetime.combine(day, time(10, 0))),
        )

    def paid(self, payment, amount, tipo=TipoDetallePago.ABONO, estado=EstadoDetallePago.VIGENTE):
        DetallePago.objects.create(
            pago=payment,
            fecha_pago=timezone.now(),
            monto_pago=Decimal(amount),
            metodo_pago=MetodoPago.EFECTIVO,
            tipo_detalle=tipo,
            estado_detalle=estado,
            registrado_por=self.owner,
        )

    def debtors(self, **params):
        return self.api_client.get(reverse("api_debtors"), params)

    def test_rows_and_total_match_the_web(self):
        first = self.debt("Paula", date(2026, 11, 2))
        self.paid(first, "5000")
        second = self.debt("Paula", date(2026, 11, 14))
        self.paid(second, "8000")
        self.paid(second, "2000", TipoDetallePago.DEVOLUCION)
        third = self.debt("Ángela", date(2026, 11, 16), total="15000")
        self.paid(third, "4000", TipoDetallePago.ANTICIPO)
        self.debt("Elena", date(2026, 11, 10), estado_pago=EstadoPago.COMPLETADO)
        self.debt("Marta", date(2026, 11, 20), estado=Estado.PENDIENTE)
        response = self.debtors()
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        web = {
            row.pk: int(row.saldo_pendiente)
            for row in DebtorsListView().get_queryset().filter(**DebtorsListView._filters)
        }
        self.assertEqual({row["payment_id"]: row["balance"] for row in body["results"]}, web)
        self.assertEqual(body["count"], 3)
        self.assertEqual(body["total"], sum(web.values()))
        self.assertEqual(
            [(row["client"], row["balance"]) for row in body["results"]],
            [("Ángela Soto", 11000), ("Paula Soto", 14000), ("Paula Soto", 15000)],
        )
        self.assertEqual(body["results"][0]["appointment_id"], third.cita_id)
        self.assertFalse(body["has_next"])

    def test_search_ignores_accents(self):
        self.debt("Ángela", date(2026, 11, 16))
        self.debt("Paula", date(2026, 11, 2))
        body = self.debtors(q="angela").json()
        self.assertEqual([row["client"] for row in body["results"]], ["Ángela Soto"])
        self.assertEqual((body["count"], body["total"]), (1, 20000))

    def test_pages(self):
        for day in range(1, 4):
            self.debt("Paula", date(2026, 11, day))
        with mock.patch.object(DebtorsPage, "SIZE", 2):
            first = self.debtors().json()
            second = self.debtors(page=2).json()
        self.assertEqual((len(first["results"]), first["has_next"]), (2, True))
        self.assertEqual((len(second["results"]), second["has_next"], second["page"]), (1, False, 2))
        self.assertEqual(first["count"], 3)

    def test_collaborator_is_forbidden(self):
        self.log_in_as(Rol.COLABORADOR)
        self.assertApiError(self.debtors(), 403, "forbidden")

    def test_overdue_pauses_debtors(self):
        Negocio.objects.filter(pk=self.negocio.pk).update(estado=Negocio.Estado.MOROSO)
        self.assertApiError(self.debtors(), 402, "payment_pending")
