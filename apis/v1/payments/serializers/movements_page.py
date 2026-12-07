from rest_framework import serializers

from .movement_row import MovementRowSerializer


class MovementsPageSerializer(serializers.Serializer):
    period = serializers.CharField()
    date_from = serializers.DateField()
    date_to = serializers.DateField()
    count = serializers.IntegerField()
    income = serializers.IntegerField()
    expense = serializers.IntegerField()
    net = serializers.IntegerField()
    page = serializers.IntegerField()
    has_next = serializers.BooleanField()
    results = MovementRowSerializer(many=True)
