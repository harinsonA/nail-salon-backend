from django.conf import settings
from django.shortcuts import redirect, render
from django_tenants.utils import get_public_schema_name

from apps.common.utils.utils import CommonCleaner
from apps.tenancy.alta import dominio_de, url_en_dominio
from apps.tenancy.models import Dominio

CORREO_DE_PRIVACIDAD = "arellan.harinson@gmail.com"


def pagina_publica(request):
    negocio = (request.GET.get("negocio") or "").strip().lower()
    error = None
    if negocio:
        destino = url_de_entrada(request, negocio)
        if destino:
            return redirect(destino)
        error = "No encontramos ese negocio. Revisa la dirección que te entregaron."
    contexto = {"negocio": negocio, "error": error, "dominio_base": settings.DOMINIO_BASE}
    return render(request, "publica/inicio.html", contexto)


def politica_de_privacidad(request):
    contexto = {"dominio_base": settings.DOMINIO_BASE, "correo_contacto": CORREO_DE_PRIVACIDAD}
    return render(request, "publica/privacidad.html", contexto)


def url_de_entrada(request, subdominio):
    if CommonCleaner.clean_subdomain_field(subdominio).is_err():
        return None
    dominio = dominio_de(subdominio)
    existe = Dominio.objects.filter(domain=dominio).exclude(tenant__schema_name=get_public_schema_name()).exists()
    if not existe:
        return None
    return url_en_dominio(request, dominio, "/inicio_sesion/")
