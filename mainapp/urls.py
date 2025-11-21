from django.urls import path
from . import views

urlpatterns = [
    path('', views.startseite, name='startseite'),
    path('impressum/', views.impressum, name='impressum'),
    path('profil/', views.profilseite, name='profilseite'),
    # legacy index redirect (optional)
    path('index/', views.index, name='index'),
]
