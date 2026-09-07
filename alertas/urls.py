from django.urls import path
from . import views

urlpatterns = [
    # Quando o usuário acessar 'dashboard/', ele chama a função 'dashboard_alertas'
    path('', views.dashboard_alertas, name='dashboard'),
]