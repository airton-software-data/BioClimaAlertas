from django.contrib import admin
from .models import Municipio, CoberturaVacinal, CasoNotificado

admin.site.register(Municipio)
admin.site.register(CoberturaVacinal)
admin.site.register(CasoNotificado)
