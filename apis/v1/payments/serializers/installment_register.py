from rest_framework import serializers


class InstallmentRegisterSerializer(serializers.Serializer):
    full_payment = serializers.BooleanField()
    monto_pago = serializers.IntegerField(required=False, allow_null=True)
    metodo_pago = serializers.CharField(required=False, allow_blank=True)
    referencia_pago = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    fecha_pago = serializers.CharField()
    hora_pago = serializers.CharField()
    notas_detalle = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    remaining = serializers.IntegerField()
