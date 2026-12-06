from rest_framework import serializers

from .debtor_row import DebtorRowSerializer


class DebtorsPageSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    total = serializers.IntegerField()
    page = serializers.IntegerField()
    has_next = serializers.BooleanField()
    results = DebtorRowSerializer(many=True)
