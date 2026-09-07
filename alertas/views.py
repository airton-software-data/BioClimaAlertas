from datetime import date
from django.db import models
from django.db.models.aggregates import Count
from django.shortcuts import render

from .models import Municipio, CasoNotificado, AnomaliaClimatica
from .services import (
    sincronizar_el_nino_noaa,
    obter_dados_climaticos_sp,
    gerar_acoes_operacionais,
)


def dashboard_alertas(request):
    # 1. Checa parâmetro de sincronização forçada via URL (?sync=1)
    forcar_sync = request.GET.get('sync') == '1'
    if forcar_sync:
        sincronizar_el_nino_noaa()

    # 2. Dados espaciais e contagem agregada de notificações por município
    municipios = Municipio.objects.all()
    dados_grafico = Municipio.objects.annotate(total_casos=Count('casos'))

    # 3. Totalizadores gerais e segmentados por origem da transmissão
    casos_confirmados = CasoNotificado.objects.filter(status='confirmado').count()
    total_autoctones = CasoNotificado.objects.filter(status='confirmado', origem='autoctone').count()
    total_importados = CasoNotificado.objects.filter(status='confirmado', origem='importado').count()

    # 4. Checagem de vigência do El Niño no banco
    hoje = date.today()
    el_nino_ativo = AnomaliaClimatica.objects.filter(
        fase='el_nino',
        inicio__lte=hoje
    ).filter(
        models.Q(fim__gte=hoje) | models.Q(fim__isnull=True)
    ).exists()

    # 5. Identificação de municípios em vulnerabilidade vacinal (D2 < 95%)
    municipios_em_risco = [m for m in municipios if m.status_risco == "Zona de Atenção"]

    # 6. Clima local em tempo real (com cache de 1h ou forçado via sync)
    dados_clima = obter_dados_climaticos_sp(forcar_atualizacao=forcar_sync)

    # 7. Motor de regras de decisão: gera condutas operacionais
    acoes = gerar_acoes_operacionais(
        el_nino_ativo=el_nino_ativo,
        total_autoctones=total_autoctones,
        total_importados=total_importados,
        municipios_criticos=municipios_em_risco,
        dados_clima=dados_clima,
    )

    # 8. Dicionário de contexto completo enviado ao template
    contexto = {
        'total_confirmados': casos_confirmados,
        'total_autoctones': total_autoctones,
        'total_importados': total_importados,
        'el_nino_status': el_nino_ativo,
        'municipios_criticos': municipios_em_risco,
        'total_municipios_criticos': len(municipios_em_risco),
        'dados_grafico': dados_grafico,
        'clima': dados_clima,
        'acoes_operacionais': acoes,
        'ultima_atualizacao': hoje.strftime('%d/%m/%Y'),
    }

    return render(request, 'alertas/dashboard.html', contexto)