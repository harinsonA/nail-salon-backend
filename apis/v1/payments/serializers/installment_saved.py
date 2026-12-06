from rest_framework import serializers

from apis.v1.sync.serializers import AppointmentSerializer


class InstallmentSavedSerializer(serializers.Serializer):
    message = serializers.CharField()
    fully_paid = serializers.BooleanField()
    appointment = AppointmentSerializer()
