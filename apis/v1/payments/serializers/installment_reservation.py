from rest_framework import serializers


class InstallmentReservationSerializer(serializers.Serializer):
    amount = serializers.CharField()
    status = serializers.CharField()
