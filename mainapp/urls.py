from django.urls import path
from . import views

urlpatterns = [
    path('', views.startseite, name='startseite'),
    path('login/', views.login, name='login'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout, name='logout'),
    path('impressum/', views.impressum, name='impressum'),
    path('profil/', views.profilseite, name='profilseite'),
    path('change-password/', views.change_password, name='change_password'),
    path('export-data/', views.export_user_data, name='export_user_data'),
    path('import-data/', views.import_user_data, name='import_user_data'),
    path('request-role/', views.request_role_form, name='request_role'),
    path('verwaltung/', views.verwaltungsseite, name='verwaltungsseite'),

    path('index/', views.index, name='index'),
    
    # Arbeitsberichte
    path('berichte/', views.arbeitsberichte_liste, name='arbeitsberichte_liste'),
    path('berichte/neu/', views.arbeitsbericht_erstellen, name='arbeitsbericht_erstellen'),
    path('berichte/<int:bericht_id>/bearbeiten/', views.arbeitsbericht_bearbeiten, name='arbeitsbericht_bearbeiten'),
    path('berichte/<int:bericht_id>/loeschen/', views.arbeitsbericht_loeschen, name='arbeitsbericht_loeschen'),
    
    # Verwaltung (Admin)
    path('verwaltung/approve-role/<int:user_id>/', views.admin_approve_role_request, name='admin_approve_role_request'),
    path('verwaltung/reject-role/<int:user_id>/', views.admin_reject_role_request, name='admin_reject_role_request'),
    path('verwaltung/toggle-user/<int:user_id>/', views.admin_toggle_user_active, name='admin_toggle_user_active'),
    path('verwaltung/modules/create/', views.admin_create_module, name='admin_create_module'),
    path('verwaltung/modules/<int:module_id>/delete/', views.admin_delete_module, name='admin_delete_module'),
    path('bericht/zeit/', views.zeit_bericht, name='zeit_bericht'),
    
    # API endpoints for role management
    path('api/role-requests/', views.api_role_requests, name='api_role_requests'),
    path('api/approve-role/', views.api_approve_role, name='api_approve_role'),
    path('api/reject-role/', views.api_reject_role, name='api_reject_role'),
]
