from datetime import date, datetime, time
from decimal import Decimal
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from apis.v1.payments.movements import MovementsPage, MovementsPeriod
from apps.appointments.models import Cita
from apps.clients.models import Cliente
from apps.common.utils.currency import Money
from apps.payments.choices import EstadoDetallePago, EstadoPago, MetodoPago, TipoDetallePago
from apps.payments.models import DetallePago, Pago
from apps.payments.views.incomes.list import IncomesFilterForm, IncomesListView
from apps.profiles.models import Perfil
from apps.tenancy.models import Negocio
from tests.apis.base import ApiTestCase

Rol = Perfil.Rol
TODAY = date(2026, 11, 20)


class MovementsApiTests(ApiTestCase):
    esquema = "api_movements"
    dominio = "api-movements.localhost"

    def setUp(self):
        super().setUp()
        self.owner = self.log_in_as(Rol.PROPIETARIO)
        today = mock.patch("apis.v1.payments.movements.timezone.localdate", return_value=TODAY)
        today.start()
        self.addCleanup(today.stop)

    def payment(self, name):
        client = Cliente.objects.create(nombre=name, apellido="Soto")
        appointment = Cita.objects.create(
            cliente=client, fecha_agenda=date(2026, 9, 1), hora_agenda=time(10, 0)
        )
        return Pago.objects.create(
            cita=appointment,
            monto_total_cita=Decimal("50000"),
            estado_pago=EstadoPago.PENDIENTE,
            cliente_nombre=f"{name} Soto",
            fecha_cita=timezone.make_aware(datetime(2026, 9, 1, 10, 0)),
        )

    def detail(self, payment, amount, day, hour=10, tipo=TipoDetallePago.ABONO, metodo=MetodoPago.EFECTIVO):
        return DetallePago.objects.create(
            pago=payment,
            fecha_pago=timezone.make_aware(datetime.combine(day, time(hour, 0))),
            monto_pago=Decimal(amount),
            metodo_pago=metodo,
            tipo_detalle=tipo,
            estado_detalle=EstadoDetallePago.VIGENTE,
            registrado_por=self.owner,
        )

    def movements(self, **params):
        return self.api_client.get(reverse("api_movements"), params)

    def web(self, start, end, method="", movement=""):
        form = IncomesFilterForm(
            data={
                "date_from": start.strftime("%d/%m/%Y"),
                "date_to": end.strftime("%d/%m/%Y"),
                "payment_method": method,
                "movement": movement,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        queryset = IncomesListView.queryset.filter(pago__is_removed=False, **form.cleaned_data)
        return IncomesListView().additional_data(queryset), {row.pk: row.monto_movimiento for row in queryset}

    def seed(self):
        paula = self.payment("Paula")
        self.detail(paula, "20000", date(2026, 11, 1), tipo=TipoDetallePago.ANTICIPO)
        self.detail(paula, "5000", date(2026, 11, 14), metodo=MetodoPago.TRANSFERENCIA)
        self.detail(paula, "3000", date(2026, 11, 30), hour=22, tipo=TipoDetallePago.DEVOLUCION)
        elena = self.payment("Elena")
        self.detail(elena, "12000", date(2026, 10, 31), hour=23)
        self.detail(elena, "4000", date(2026, 12, 1))
        removed = self.payment("Marta")
        self.detail(removed, "9000", date(2026, 11, 10))
        Pago.objects.filter(pk=removed.pk).update(is_removed=True)

    def assertMatchesWeb(self, body, start, end, method="", movement=""):
        totals, rows = self.web(start, end, method, movement)
        self.assertEqual(Money.format(body["income"]), totals["total_ingresos"])
        self.assertEqual(Money.format(body["expense"]), totals["total_egresos"])
        self.assertEqual(Money.format(body["net"]), totals["total_neto"])
        self.assertEqual({row["id"]: row["amount"] for row in body["results"]}, rows)
        self.assertEqual(body["count"], len(rows))

    def test_current_month_matches_the_web_by_payment_date(self):
        self.seed()
        response = self.movements()
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual((body["period"], body["date_from"], body["date_to"]), ("current_month", "2026-11-01", "2026-11-30"))
        self.assertMatchesWeb(body, date(2026, 11, 1), date(2026, 11, 30))
        self.assertEqual((body["income"], body["expense"], body["net"]), (25000, 3000, 22000))
        self.assertEqual(
            [(row["client"], row["amount"], row["is_expense"], row["method_label"]) for row in body["results"]],
            [
                ("Paula Soto", -3000, True, "Efectivo"),
                ("Paula Soto", 5000, False, "Transferencia"),
                ("Paula Soto", 20000, False, "Efectivo"),
            ],
        )
        self.assertFalse(body["has_next"])

    def test_last_month(self):
        self.seed()
        body = self.movements(period="last_month").json()
        self.assertEqual((body["date_from"], body["date_to"]), ("2026-10-01", "2026-10-31"))
        self.assertMatchesWeb(body, date(2026, 10, 1), date(2026, 10, 31))
        self.assertEqual(body["net"], 12000)

    def test_range_is_inclusive_and_accepts_reversed_dates(self):
        self.seed()
        body = self.movements(period="range", date_from="2026-12-01", date_to="2026-11-14").json()
        self.assertEqual((body["date_from"], body["date_to"]), ("2026-11-14", "2026-12-01"))
        self.assertMatchesWeb(body, date(2026, 11, 14), date(2026, 12, 1))
        self.assertEqual((body["income"], body["expense"], body["net"]), (9000, 3000, 6000))

    def test_empty_period(self):
        body = self.movements(period="range", date_from="2025-01-01", date_to="2025-01-31").json()
        self.assertEqual((body["count"], body["income"], body["expense"], body["net"]), (0, 0, 0, 0))

    def test_range_needs_both_dates(self):
        response = self.movements(period="range", date_from="2026-11-01")
        self.assertEqual(response.status_code, 400, response.content)

    def test_unknown_period_is_rejected(self):
        self.assertEqual(self.movements(period="week").status_code, 400)

    def test_pages(self):
        paula = self.payment("Paula")
        for day in (2, 3, 4):
            self.detail(paula, "1000", date(2026, 11, day))
        with mock.patch.object(MovementsPage, "SIZE", 2):
            first = self.movements().json()
            second = self.movements(page=2).json()
        self.assertEqual((len(first["results"]), first["has_next"]), (2, True))
        self.assertEqual((len(second["results"]), second["has_next"], second["page"]), (1, False, 2))
        self.assertEqual((first["count"], first["net"]), (3, 3000))
        ids = [row["id"] for row in first["results"] + second["results"]]
        self.assertEqual(len(set(ids)), 3)

    def test_last_month_of_january_is_december(self):
        period = MovementsPeriod(today=date(2026, 1, 15), period=MovementsPeriod.LAST_MONTH)
        self.assertEqual((period.start, period.end), (date(2025, 12, 1), date(2025, 12, 31)))

    def test_collaborator_is_forbidden(self):
        self.log_in_as(Rol.COLABORADOR)
        self.assertApiError(self.movements(), 403, "forbidden")

    def test_overdue_pauses_movements(self):
        Negocio.objects.filter(pk=self.negocio.pk).update(estado=Negocio.Estado.MOROSO)
        self.assertApiError(self.movements(), 402, "payment_pending")

    def test_method_filter_matches_the_web(self):
        self.seed()
        body = self.movements(method=MetodoPago.EFECTIVO).json()
        self.assertEqual(body["method"], MetodoPago.EFECTIVO)
        self.assertMatchesWeb(body, date(2026, 11, 1), date(2026, 11, 30), method=MetodoPago.EFECTIVO)
        self.assertEqual((body["income"], body["expense"], body["net"]), (20000, 3000, 17000))
        self.assertEqual(body["by_method"], [{"method": "EFECTIVO", "method_label": "Efectivo", "amount": 20000}])

    def test_movement_filter_matches_the_web(self):
        self.seed()
        income = self.movements(movement="income").json()
        self.assertMatchesWeb(income, date(2026, 11, 1), date(2026, 11, 30), movement="INGRESO")
        self.assertEqual((income["income"], income["expense"]), (25000, 0))
        expense = self.movements(movement="expense").json()
        self.assertMatchesWeb(expense, date(2026, 11, 1), date(2026, 11, 30), movement="EGRESO")
        self.assertEqual((expense["income"], expense["expense"], expense["net"]), (0, 3000, -3000))
        self.assertEqual(expense["by_method"], [{"method": "EFECTIVO", "method_label": "Efectivo", "amount": 3000}])

    def test_by_method_adds_incomes_per_method_from_highest(self):
        self.seed()
        body = self.movements().json()
        self.assertEqual(
            [(item["method"], item["amount"]) for item in body["by_method"]],
            [("EFECTIVO", 20000), ("TRANSFERENCIA", 5000)],
        )
        self.assertEqual(sum(item["amount"] for item in body["by_method"]), body["income"])

    def test_rows_bring_the_appointment_date(self):
        self.seed()
        row = self.movements().json()["results"][0]
        self.assertEqual(row["appointment_date"][:10], "2026-09-01")

    def test_unknown_filters_are_rejected(self):
        self.assertEqual(self.movements(method="BITCOIN").status_code, 400)
        self.assertEqual(self.movements(movement="INGRESO").status_code, 400)

    def test_empty_filters_mean_all(self):
        self.seed()
        body = self.movements(method="", movement="").json()
        self.assertEqual((body["method"], body["movement"], body["net"]), (None, None, 22000))
