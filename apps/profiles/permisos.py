from django.db import connection
from django_tenants.utils import get_public_schema_name

from apps.profiles.models import Perfil

ROLES_QUE_ADMINISTRAN = {Perfil.Rol.PROPIETARIO, Perfil.Rol.ENCARGADO}

SOLO_ADMINISTRACION = {
    "services",
    "service_list",
    "service_export",
    "service_import",
    "service_example_export",
    "service_create_modal",
    "service_detail_modal",
    "service_delete_modal",
    "categories",
    "category_list",
    "category_export",
    "category_import",
    "category_example_export",
    "category_create_modal",
    "category_detail_modal",
    "category_delete_modal",
    "payments",
    "payments_list",
    "payments_export",
    "payments_weekly_income_ajax",
    "incomes",
    "incomes_list",
    "incomes_export",
    "incomes_by_method_ajax",
    "debtors",
    "debtors_list",
    "debtors_export",
    "debt_detail_modal",
    "payment_detail_list",
    "add_payment_modal",
    "services_detail_list",
    "dashboard",
    "dashboard_attended_clients_ajax",
    "dashboard_income_ajax",
    "dashboard_appointment_status_ajax",
    "dashboard_payment_methods_ajax",
    "dashboard_top_services_ajax",
    "dashboard_income_by_category_ajax",
    "equipo",
    "equipo_lista",
    "equipo_crear",
    "equipo_editar",
    "equipo_activar",
    "equipo_restablecer_clave",
    "equipo_desbloquear",
    "appointment_preferences",
    "api_reservation_settings",
    "api_categories",
    "api_category",
    "api_services",
    "api_service",
    "api_completed_payments",
    "api_debtors",
    "api_movements",
}

CLIENTES_EN_PAUSA_CON_MOROSO = {
    "clients",
    "client_list",
    "client_export",
    "client_import",
    "client_example_export",
    "client_create_modal",
    "client_detail_modal",
    "client_delete_modal",
    "api_clients",
    "api_client",
}

CREAR_CITAS_EN_PAUSA_CON_MOROSO = {
    "create_appointment_from_calendar",
    "api_appointments",
}

EN_PAUSA_CON_MOROSO_PARA_TODOS = CLIENTES_EN_PAUSA_CON_MOROSO | CREAR_CITAS_EN_PAUSA_CON_MOROSO

SOLO_CON_EQUIPO = {
    "equipo",
    "equipo_lista",
    "equipo_crear",
    "equipo_editar",
    "equipo_activar",
    "equipo_restablecer_clave",
    "equipo_desbloquear",
}

PARA_TODO_EL_EQUIPO = {
    "calendar",
    "calendar_data",
    "calendar_preferences",
    "create_appointment_from_calendar",
    "agenda_update_modal",
    "agenda_see_modal",
    "agenda_confirmation_modal",
    "agenda_payment_modal",
    "agenda_cancel_modal",
    "agenda_restore_modal",
    "agenda_delete_modal",
    "available_hours_ajax",
    "clients",
    "client_list",
    "client_create_modal",
    "client_detail_modal",
    "client_whatsapp_modal",
    "client_delete_modal",
    "client_export",
    "client_import",
    "client_example_export",
    "tasks",
    "task_list",
    "task_detail_modal",
    "login",
    "logout",
    "cambiar_clave",
    "profile_modal",
    "session_ping",
    "api_startup",
    "api_session_login",
    "api_session_refresh",
    "api_session_biometric",
    "api_session_logout",
    "api_account_password",
    "api_me",
    "api_me_profile",
    "api_me_preferences",
    "api_catalogs_countries",
    "api_catalogs_phone_prefixes",
    "api_catalogs_payment_methods",
    "api_sync_changes",
    "api_home",
    "api_clients",
    "api_client",
    "api_appointments",
    "api_appointment",
    "api_appointment_complete",
    "api_appointment_cancel",
    "api_appointment_restore",
    "api_payment_installment",
    "api_schema",
    "api_docs",
}


def administra_el_negocio(usuario):
    if not usuario.is_authenticated or connection.schema_name == get_public_schema_name():
        return False
    try:
        return usuario.perfil.rol in ROLES_QUE_ADMINISTRAN
    except Perfil.DoesNotExist:
        return False


ROLES_QUE_CREA = {
    Perfil.Rol.PROPIETARIO: [Perfil.Rol.ENCARGADO, Perfil.Rol.COLABORADOR],
    Perfil.Rol.ENCARGADO: [Perfil.Rol.COLABORADOR],
}


def rol_de(usuario):
    try:
        return usuario.perfil.rol
    except Perfil.DoesNotExist:
        return None


def roles_que_puede_crear(usuario):
    return ROLES_QUE_CREA.get(rol_de(usuario), [])


def puede_gestionar(actor, objetivo):
    if actor.pk == objetivo.pk or rol_de(objetivo) == Perfil.Rol.PROPIETARIO:
        return False
    return rol_de(objetivo) in roles_que_puede_crear(actor)
