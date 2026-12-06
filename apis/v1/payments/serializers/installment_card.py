from rest_framework import serializers

from .installment_line import InstallmentLineSerializer
from .installment_reservation import InstallmentReservationSerializer


class InstallmentCardSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    appointment_id = serializers.IntegerField()
    client = serializers.CharField()
    appointment_date = serializers.DateTimeField(allow_null=True)
    attended_by = serializers.CharField()
    total = serializers.IntegerField()
    paid = serializers.IntegerField()
    remaining = serializers.IntegerField()
    full_payment_label = serializers.CharField()
    payments = InstallmentLineSerializer(many=True)
    reservations = InstallmentReservationSerializer(many=True)
