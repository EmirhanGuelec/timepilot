"""
Main views module - imports all views from backend package
"""
from django.shortcuts import redirect

# Import all backend functions
from mainapp.backend import (
    # Auth
    login,
    register,
    # Dashboard
    startseite,
    impressum,
    # Profile
    profilseite,
    change_password,
    # Berichte
    zeit_bericht,
    arbeitsberichte_liste,
    arbeitsbericht_erstellen,
    arbeitsbericht_bearbeiten,
    arbeitsbericht_loeschen,
    # Verwaltung
    verwaltungsseite,
    # Module
    admin_create_module,
    admin_delete_module,
    # Nutzerverwaltung
    admin_toggle_user,
    # Rollen
    request_role_form,
    api_role_requests,
    api_approve_role,
    api_reject_role,
    admin_approve_role_request,
    admin_reject_role_request,
    # Data Export/Import
    export_user_data,
    import_user_data,
)


def index(request):
    """Keep compatibility: redirect root index to startseite."""
    return redirect('startseite')


def logout(request):
    """Clear session and redirect to login."""
    request.session.flush()
    return redirect('login')


# Alias for compatibility
admin_toggle_user_active = admin_toggle_user  