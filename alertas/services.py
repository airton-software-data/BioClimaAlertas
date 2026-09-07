import logging
from datetime import date
import requests
from requests.exceptions import RequestException, Timeout
from .models import AnomaliaClimatica
from django.core.cache import cache

logger = logging.getLogger(__name__)

NOAA_NINO34_URL = "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for"

def sincronizar_el_nino_noaa():
    """
    Consome o índice semanal Niño 3.4 da NOAA/CPC.
    Se a anomalia recente for >= +0.5°C, classifica e persiste como El Niño ativo.
    """
    try:
        response = requests.get(NOAA_NINO34_URL, timeout=10)
        response.raise_for_status()

        linhas = [l.strip() for l in response.text.strip().splitlines() if l.strip()]
        if not linhas:
            return None

        # Pega a última linha com a medição mais recente
        colunas = linhas[-1].split()
        
        # Na série wksst9120, a última coluna é a anomalia (float) do Niño 3.4
        anomalia_float = float(colunas[-1])
        
        if anomalia_float >= 0.5:
            fase_detectada = 'el_nino'
        elif anomalia_float <= -0.5:
            fase_detectada = 'la_nina'
        else:
            fase_detectada = 'neutro'

        hoje = date.today()

        # Atualiza ou cria com os campos exatos do modelo
        anomalia_obj, created = AnomaliaClimatica.objects.update_or_create(
            inicio=hoje,
            defaults={
                'fase': fase_detectada,
                'intensidade': anomalia_float,
                'fonte_origem': 'NOAA/CPC'
            }
        )
        return fase_detectada == 'el_nino'
    


    except (Timeout, RequestException, ValueError) as exc:
        logger.warning(f"Falha ao sincronizar dados da NOAA: {exc}")
        return None

def obter_dados_climaticos_sp(forcar_atualizacao=False):
    """
    Consulta a Open-Meteo para a Grande SP com cache de 1 hora (3600 segundos).
    Se forcar_atualizacao=True (ex: via sync=1), ignora o cache e busca novo dado.
    """
    CACHE_KEY = "dados_climaticos_sp_v1"
    CACHE_TTL = 3600  # 1 hora em segundos

    # Se não forçar atualização e existir no cache, entrega instantâneo
    if not forcar_atualizacao:
        dados_em_cache = cache.get(CACHE_KEY)
        if dados_em_cache:
            return dados_em_cache

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": -23.55,
        "longitude": -46.63,
        "daily": ["precipitation_sum", "temperature_2m_max"],
        "current": ["temperature_2m", "precipitation"],
        "timezone": "America/Sao_Paulo",
        "past_days": 7
    }

    try:
        response = requests.get(url, params=params, timeout=6)
        response.raise_for_status()
        dados = response.json()

        chuva_acumulada_7d = sum(dados.get("daily", {}).get("precipitation_sum", [0]))
        temp_atual = dados.get("current", {}).get("temperature_2m", 0.0)

        resultado = {
            "chuva_acumulada_7d": round(chuva_acumulada_7d, 1),
            "temp_atual": round(temp_atual, 1),
            "alerta_alagamento": chuva_acumulada_7d >= 60.0,
            "status_conexao": True
        }

        # Armazena no cache por 1 hora
        cache.set(CACHE_KEY, resultado, CACHE_TTL)
        return resultado

    except Exception as exc:
        logger.warning(f"Falha ao conectar com Open-Meteo: {exc}")
        # Fallback: tenta recuperar cache antigo ou devolve estrutura segura
        dados_antigos = cache.get(CACHE_KEY)
        if dados_antigos:
            return dados_antigos

        return {
            "chuva_acumulada_7d": 0.0,
            "temp_atual": "--",
            "alerta_alagamento": False,
            "status_conexao": False
        }
    except Exception as exc:
        logger.warning(f"Falha ao conectar com Open-Meteo: {exc}")
        return {
            "chuva_acumulada_7d": 0.0,
            "temp_atual": "--",
            "alerta_alagamento": False,
            "status_conexao": False
        }
        
def gerar_acoes_operacionais(el_nino_ativo, total_autoctones, total_importados, municipios_criticos, dados_clima):
    """
    Motor de regras de decisão: traduz indicadores combinados em condutas de campo.
    """
    acoes = []

    # 1. Diretriz: Transmissão Ativa Local (Sarampo Autóctone) + Baixa Cobertura
    if total_autoctones > 0 and len(municipios_criticos) > 0:
        acoes.append({
            "categoria": "Epidemiológica - Sarampo",
            "prioridade": "Crítica",
            "cor_borda": "#b91c1c",
            "titulo": "Bloqueio Vacinal Seletivo e Varredura Local",
            "prazo": "Até 72 horas após a notificação",
            "descricao": (
                "Identificada transmissão sustentada com circulação autóctone em polos com D2 < 95%. "
                "Disparar busca ativa de faltosos à vacina Tríplice Viral/Tetraviral, vacinação de bloqueio seletivo "
                "nos contatos domiciliares, escolares ou ocupacionais, e intensificar triagem de casos febris com exantema nas UBS/UPAs."
            )
        })

    # 2. Diretriz: Casos Importados Ativos
    if total_importados > 0:
        acoes.append({
            "categoria": "Vigilância de Portas de Entrada",
            "prioridade": "Alta",
            "cor_borda": "#0284c7",
            "titulo": "Rastreamento de Deslocamento e Linhas de Contato",
            "prazo": "Imediato (48 horas)",
            "descricao": (
                f"Detectados {total_importados} caso(s) importado(s). Mapear itinerário de viagem, histórico de trânsito em terminais rodoviários/aeroviários "
                "e notificar imediatamente os municípios de origem e conexões para bloqueio oportuno."
            )
        })

    # 3. Diretriz: Precipitação Crítica / Alagamentos
    if dados_clima.get("alerta_alagamento"):
        chuva = dados_clima.get("chuva_acumulada_7d", 0)
        acoes.append({
            "categoria": "Saúde Ambiental & Defesa Civil",
            "prioridade": "Urgente",
            "cor_borda": "#2563eb",
            "titulo": "Monitoramento Ativo de Leptospirose e Diarreias Agudas (DDA)",
            "prazo": "Contínuo pós-chuvas (janela de 7 a 21 dias)",
            "descricao": (
                f"Volume pluviométrico crítico ({chuva} mm acumulados em 7 dias). Orientar equipes de Saúde da Família "
                "para alerta precoce em áreas ribeirinhas e baixadas alagáveis quanto a suspeitas de leptospirose pós-imersão, "
                "reforçar distribuição de hipoclorito de sódio e monitorar prontuários com queixas de febre e mialgia em panturrilhas."
            )
        })

    # 4. Diretriz: El Niño Ativo Geral
    if el_nino_ativo:
        acoes.append({
            "categoria": "Clima & Vetores",
            "prioridade": "Média",
            "cor_borda": "#d97706",
            "titulo": "Vigilância Reforçada de Arboviroses e Estresse Térmico",
            "prazo": "Semanal / Mensal",
            "descricao": (
                "Anomalia positiva Niño 3.4 mantida pela NOAA. O aumento médio de temperatura reduz o ciclo de incubação "
                "extrínseco do mosquito Aedes aegypti e favorece picos de desidratação em idosos e crianças. "
                "Reforçar visitas dos Agentes de Combate às Endemias (ACE) e hidratação nas salas de espera."
            )
        })

    return acoes