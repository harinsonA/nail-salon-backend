from rest_framework import serializers


class DebtorRowSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField()
    appointment_id = serializers.IntegerField()
    client = serializers.CharField()
    appointment_date = serializers.DateTimeField(allow_null=True)
    balance = serializers.IntegerField()
