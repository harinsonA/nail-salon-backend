from rest_framework import serializers


class MovementRowSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    appointment_id = serializers.IntegerField(allow_null=True)
    appointment_date = serializers.DateTimeField(allow_null=True)
    client = serializers.CharField()
    payment_date = serializers.DateTimeField()
    method = serializers.CharField()
    method_label = serializers.CharField()
    is_expense = serializers.BooleanField()
    amount = serializers.IntegerField()
