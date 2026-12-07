from rest_framework import serializers


class MovementsByMethodSerializer(serializers.Serializer):
    method = serializers.CharField()
    method_label = serializers.CharField()
    amount = serializers.IntegerField()
