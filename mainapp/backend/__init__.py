"""
Sorgt dafür das, dass backend verzeichnis zu einem Python Paket wird
"""
# verifizierung
from .login import login
from .register import register

# Dashboard
from .startseite import startseite
from .impressum import impressum

# Profile
from .profilseite import profilseite
from .passwort import change_password

# Berichte
from .berichte import (
    zeit_bericht,
    arbeitsberichte_liste,
    arbeitsbericht_erstellen,
    arbeitsbericht_bearbeiten,
    arbeitsbericht_loeschen,
)

# Verwaltung
from .verwaltungsseite import verwaltungsseite

# Module Management
from .module import (
    admin_create_module,
    admin_delete_module,
)

# Nutzerverwaltung
from .nutzerverwaltung import admin_toggle_user

# Rollen Management
from .rollen import (
    request_role_form,
    api_role_requests,
    api_approve_role,
    api_reject_role,
    admin_approve_role_request,
    admin_reject_role_request,
)

# Daten upload download
from .upload_download import (
    export_user_data,
    import_user_data,
)

__all__ = [
    # Auth
    'login',
    'register',
    # Dashboard
    'startseite',
    'impressum',
    # Profile
    'profilseite',
    'change_password',
    # Berichte
    'zeit_bericht',
    'arbeitsberichte_liste',
    'arbeitsbericht_erstellen',
    'arbeitsbericht_bearbeiten',
    'arbeitsbericht_loeschen',
    # Verwaltung
    'verwaltungsseite',
    # Module
    'admin_create_module',
    'admin_delete_module',
    # Nutzerverwaltung
    'admin_toggle_user',
    # Rollen
    'request_role_form',
    'api_role_requests',
    'api_approve_role',
    'api_reject_role',
    'admin_approve_role_request',
    'admin_reject_role_request',
    # Data Export/Import
    'export_user_data',
    'import_user_data',
]
