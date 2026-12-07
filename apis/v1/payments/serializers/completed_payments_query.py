from rest_framework import serializers

from apis.v1.payments.completed_payments import CompletedPaymentsMonth, CompletedPaymentsPage

MONTH_INVALID = "Elige un mes válido."


class CompletedPaymentsQuerySerializer(serializers.Serializer):
    month = serializers.RegexField(
        r"^\d{4}-(0[1-9]|1[0-2])$",
        required=False,
        allow_blank=True,
        error_messages={"invalid": MONTH_INVALID},
    )
    q = serializers.CharField(required=False, allow_blank=True)
    page = serializers.IntegerField(required=False, default=1, min_value=1)

    def completed_payments_page(self):
        data = self.validated_data
        return CompletedPaymentsPage(
            CompletedPaymentsMonth(data.get("month") or None), data.get("q", ""), data["page"]
        )
