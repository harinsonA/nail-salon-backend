from rest_framework import serializers

from .completed_payment_row import CompletedPaymentRowSerializer


class CompletedPaymentsPageSerializer(serializers.Serializer):
    month = serializers.CharField()
    count = serializers.IntegerField()
    total = serializers.IntegerField()
    page = serializers.IntegerField()
    has_next = serializers.BooleanField()
    results = CompletedPaymentRowSerializer(many=True)
