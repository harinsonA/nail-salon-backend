from datetime import datetime

from bootstrap_modal_forms.forms import BSModalModelForm
from django import forms
from django.utils import timezone

from apps.common.form_classes import (
    FORM_CONTROL_CLASS,
    FORM_CONTROL_TEXTAREA_CLASS,
    FORM_SELECT_CLASS,
)
from apps.common.form_fields import MoneyField, NoteField
from apps.common.utils.currency import Money
from apps.common.utils.utils import CommonCleaner
from apps.payments.accounting import InstallmentService
from apps.payments.choices import MetodoPago
from apps.payments.models import Pago

DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M"
FULL_PAYMENT_LABEL = "Pagar el saldo completo"
AMOUNT_REQUIRED = "El monto debe ser mayor a $0."
AMOUNT_TOO_HIGH = "No puede superar el saldo pendiente ({balance})."
NO_BALANCE = "Este pago ya no tiene saldo pendiente."


class InstallmentForm(BSModalModelForm):
    full_payment = forms.BooleanField(
        label=FULL_PAYMENT_LABEL,
        required=False,
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input", "role": "switch"}
        ),
    )
    down_payment = MoneyField(label="Monto abonado", required=False)
    payment_method = forms.ChoiceField(
        label="Método",
        choices=MetodoPago.CHOICES,
        initial=MetodoPago.EFECTIVO,
        widget=forms.Select(attrs={"class": FORM_SELECT_CLASS}),
    )
    payment_reference = forms.CharField(
        label="Referencia",
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": FORM_CONTROL_CLASS,
                "placeholder": "N° de comprobante o transferencia",
            }
        ),
    )
    payment_date = forms.DateField(
        label="Fecha",
        input_formats=[DATE_FORMAT],
        widget=forms.DateInput(
            format=DATE_FORMAT,
            attrs={"type": "date", "class": FORM_CONTROL_CLASS},
        ),
    )
    payment_time = forms.TimeField(
        label="Hora",
        input_formats=[TIME_FORMAT],
        widget=forms.TimeInput(
            format=TIME_FORMAT,
            attrs={"type": "time", "step": "60", "class": FORM_CONTROL_CLASS},
        ),
    )
    observations = NoteField(
        label="Observaciones",
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 2,
                "class": FORM_CONTROL_TEXTAREA_CLASS,
                "placeholder": "Ej.: dejó el resto para el próximo viernes",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        self.pending_payment_amount = kwargs.pop("pending_payment_amount", 0)
        super().__init__(*args, **kwargs)
        now = timezone.localtime()
        self.fields["payment_date"].initial = now.date()
        self.fields["payment_time"].initial = now.strftime(TIME_FORMAT)

    class Meta:
        model = Pago
        fields = []

    def save(self, commit=False):
        return self.instance

    def clean_down_payment(self):
        if self.pending_payment_amount <= 0:
            raise forms.ValidationError(NO_BALANCE)
        if self.cleaned_data.get("full_payment"):
            return self.pending_payment_amount
        result = CommonCleaner.clean_amount_field(
            "monto abonado", self.cleaned_data.get("down_payment")
        )
        if result.is_err():
            raise forms.ValidationError(result.err_value)
        down_payment = result.ok_value
        if not down_payment:
            raise forms.ValidationError(AMOUNT_REQUIRED)
        if down_payment > self.pending_payment_amount:
            balance = Money.format(self.pending_payment_amount)
            raise forms.ValidationError(AMOUNT_TOO_HIGH.format(balance=balance))
        return down_payment

    def moment(self):
        data = self.cleaned_data
        return timezone.make_aware(datetime.combine(data["payment_date"], data["payment_time"]))

    def register(self, user):
        data = self.cleaned_data
        return InstallmentService(self.instance, user).register(
            amount=data["down_payment"],
            method=data["payment_method"],
            reference=data["payment_reference"],
            notes=data["observations"],
            moment=self.moment(),
        )
