from rest_framework import serializers

from apis.v1.sync.serializers import AppointmentSerializer, ClientSerializer

from .detail_payment import DetailPaymentSerializer
from .detail_person import DetailPersonSerializer
from .detail_status import DetailStatusSerializer
from .detail_team import DetailTeamSerializer


class AppointmentDetailSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    status = DetailStatusSerializer()
    team = DetailTeamSerializer()
    payment = DetailPaymentSerializer()
    created = DetailPersonSerializer()
    appointment = AppointmentSerializer()
    client = ClientSerializer(allow_null=True)
