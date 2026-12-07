from rest_framework import serializers

from .movement_row import MovementRowSerializer
from .movements_by_method import MovementsByMethodSerializer


class MovementsPageSerializer(serializers.Serializer):
    period = serializers.CharField()
    date_from = serializers.DateField()
    date_to = serializers.DateField()
    method = serializers.CharField(allow_null=True)
    movement = serializers.CharField(allow_null=True)
    count = serializers.IntegerField()
    income = serializers.IntegerField()
    expense = serializers.IntegerField()
    net = serializers.IntegerField()
    by_method = MovementsByMethodSerializer(many=True)
    page = serializers.IntegerField()
    has_next = serializers.BooleanField()
    results = MovementRowSerializer(many=True)
