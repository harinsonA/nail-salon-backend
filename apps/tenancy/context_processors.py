from django.conf import settings
from django_tenants.utils import get_public_schema_name

from apps.profiles.permisos import administra_el_negocio
from apps.tenancy.alta import url_en_dominio
from apps.tenancy.models import Negocio
from apps.tenancy.user_limit import UserLimit


def politica_de_privacidad(request):
    return {"privacy_url": url_en_dominio(request, settings.DOMINIO_BASE, "/privacidad/")}


def estado_del_negocio(request):
    negocio = getattr(request, "tenant", None)
    moroso = negocio is not None and negocio.estado == Negocio.Estado.MOROSO
    usuario = getattr(request, "user", None)
    return {"aviso_de_pago": moroso and usuario is not None and usuario.is_authenticated}


def user_limit(request):
    negocio = getattr(request, "tenant", None)
    usuario = getattr(request, "user", None)
    if (
        negocio is None
        or negocio.schema_name == get_public_schema_name()
        or usuario is None
        or not administra_el_negocio(usuario)
    ):
        return {}
    limit = UserLimit.for_request(request)
    return {"team_enabled": limit.team_enabled, "user_limit": limit}
