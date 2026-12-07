from rest_framework import serializers

from apis.v1.payments.movements import MovementKind, MovementsPage, MovementsPeriod
from apps.payments.choices import MetodoPago

RANGE_REQUIRED = "Elige la fecha de inicio y la de término."


class MovementsQuerySerializer(serializers.Serializer):
    period = serializers.ChoiceField(
        choices=MovementsPeriod.CHOICES, default=MovementsPeriod.CURRENT_MONTH
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    method = serializers.ChoiceField(
        choices=[value for value, _ in MetodoPago.CHOICES], required=False, allow_blank=True
    )
    movement = serializers.ChoiceField(
        choices=MovementKind.CHOICES, required=False, allow_blank=True
    )
    page = serializers.IntegerField(required=False, default=1, min_value=1)

    def validate(self, attrs):
        if attrs["period"] == MovementsPeriod.RANGE and not (
            attrs.get("date_from") and attrs.get("date_to")
        ):
            raise serializers.ValidationError({"date_from": RANGE_REQUIRED})
        return attrs

    def resolved_period(self):
        data = self.validated_data
        return MovementsPeriod(data["period"], data.get("date_from"), data.get("date_to"))

    def movements_page(self):
        data = self.validated_data
        return MovementsPage(
            self.resolved_period(), data["page"], data.get("method"), data.get("movement")
        )
