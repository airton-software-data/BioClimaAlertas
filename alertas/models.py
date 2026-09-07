from datetime import date
from django.db import models
# (mantenha os outros imports existentes, como pandas ou requests)

from datetime import datetime

import pandas as pd
import requests
from django.db import models


class Municipio(models.Model):
    """
    Tabela que centraliza as localidades (Estantes).
    Evita repetição de nomes e coordenadas.
    """
    nome = models.CharField(max_length=100, unique=True, verbose_name="Nome do Município/Distrito")
    latitude = models.FloatField(verbose_name="Latitude")
    longitude = models.FloatField(verbose_name="Longitude")
    
    @property
    def status_risco(self):
        """
        Calcula o risco com base na última cobertura vacinal (D2) registrada.
        """
        # Buscamos a última cobertura cadastrada para este município
        ultima_cobertura = self.coberturas.order_by('-ano').first()

        if not ultima_cobertura:
            return "Sem Dados"
        
        if ultima_cobertura.percentual_d2 < 95:
            return "Zona de Atenção"
        
        return "Protegido"

    def __str__(self):
        # Agora o nome no Admin mostrará o status ao lado
        return f"{self.nome} - ({self.status_risco})"
    
    # Metadados de Auditoria
    criado_em = models.DateTimeField(auto_now_add=True) # Data do primeiro registro
    atualizado_em = models.DateTimeField(auto_now=True) # Data da última alteração
    fonte_origem = models.CharField(max_length=50, default="Manual") # Ex: 'DATASUS', 'CPTEC-INPE'

    class Meta:
        verbose_name = "Município"
        verbose_name_plural = "Municípios"


class CoberturaVacinal(models.Model):
    """
    Armazena os índices históricos de vacinação.
    Aponta para um Município (Relação Muitos para Um).
    """
    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE, related_name="coberturas", verbose_name="Município")
    ano = models.IntegerField(verbose_name="Ano de Referência")
    percentual_d1 = models.DecimalField(max_length=5, decimal_places=2, max_digits=5, verbose_name="Percentual 1ª Dose (D1)")
    percentual_d2 = models.DecimalField(max_length=5, decimal_places=2, max_digits=5, verbose_name="Percentual 2ª Dose (D2)")

    def __str__(self):
        return f"{self.municipio.nome} - Ano: {self.ano} (D2: {self.percentual_d2}%)"
    
    # Metadados de Auditoria
    criado_em = models.DateTimeField(auto_now_add=True) # Data do primeiro registro
    atualizado_em = models.DateTimeField(auto_now=True) # Data da última alteração
    fonte_origem = models.CharField(max_length=50, default="Manual") # Ex: 'DATASUS', 'CPTEC-INPE'

    class Meta:
        # ISSO É VITAL: Impede, a nível de banco, que o mesmo município 
        # tenha dois registros para o mesmo ano.
        unique_together = ('municipio', 'ano') 
        verbose_name = "Cobertura Vacinal"
        verbose_name_plural = "Coberturas Vacinais"
        
class Sintoma(models.Model):
    nome = models.CharField(max_length=50, unique=True)
    
    def __str__(self):
        return self.nome

class CasoNotificado(models.Model):
    # Escolhas de classificação da origem
    ORIGEM_CHOICES = [
        ('autoctone', 'Autóctone (Transmissão Local)'),
        ('importado', 'Importado (Adquirido Fora)'),
        ('indeterminado', 'Em Investigação'),
    ]

    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE, related_name='casos')
    status = models.CharField(max_length=20, default='confirmado')
    data_notificacao = models.DateField(default=date.today)
    
    # Campo para vigilância epidemiológica
    origem = models.CharField(
        max_length=20,
        choices=ORIGEM_CHOICES,
        default='autoctone',
        help_text="Determina se o caso foi transmitido localmente ou importado."
    )

    # (Mantenha os outros métodos e campos existentes da classe)
    def __str__(self):
        return f"{self.municipio.nome} - {self.status} ({self.get_origem_display()})"

class AnomaliaClimatica(models.Model):
    fase = models.CharField(max_length=20, choices=[('el_nino', 'El Niño'), ('la_nina', 'La Niña'), ('neutro', 'Neutro')])
    inicio = models.DateField()
    fim = models.DateField(null=True, blank=True)
    intensidade = models.FloatField() # Ex: 1.5 (Forte)
    
    # Metadados de Auditoria
    criado_em = models.DateTimeField(auto_now_add=True) # Data do primeiro registro
    atualizado_em = models.DateTimeField(auto_now=True) # Data da última alteração
    fonte_origem = models.CharField(max_length=50, default="Manual") # Ex: 'DATASUS', 'CPTEC-INPE'

    def __str__(self):
        return f"{self.fase} - {self.inicio.year}"


def buscar_dados_climaticos_openmeteo(latitude, longitude, data_inicio, data_fim):
    """
    Busca dados climáticos históricos diários na API pública Open-Meteo
    (Archive API - gratuita, sem necessidade de chave de API).

    Parâmetros:
        latitude (float): Latitude do município.
        longitude (float): Longitude do município.
        data_inicio (str ou date): Data inicial no formato 'YYYY-MM-DD'.
        data_fim (str ou date): Data final no formato 'YYYY-MM-DD'.

    Retorna:
        pandas.DataFrame: DataFrame contendo colunas de data, temperatura
        máxima/mínima/média, precipitação e umidade relativa (quando disponível).
    """
    if hasattr(data_inicio, 'strftime'):
        data_inicio = data_inicio.strftime('%Y-%m-%d')
    if hasattr(data_fim, 'strftime'):
        data_fim = data_fim.strftime('%Y-%m-%d')

    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": data_inicio,
        "end_date": data_fim,
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "temperature_2m_mean",
            "precipitation_sum",
            "relative_humidity_2m_mean",
        ],
        "timezone": "America/Sao_Paulo",
    }

    resposta = requests.get(url, params=params, timeout=30)
    resposta.raise_for_status()
    dados = resposta.json()

    diario = dados.get("daily", {})
    if not diario:
        return pd.DataFrame()

    df = pd.DataFrame(diario)
    df["time"] = pd.to_datetime(df["time"])
    df.rename(columns={
        "time": "data",
        "temperature_2m_max": "temp_maxima",
        "temperature_2m_min": "temp_minima",
        "temperature_2m_mean": "temp_media",
        "precipitation_sum": "precipitacao_mm",
        "relative_humidity_2m_mean": "umidade_relativa",
    }, inplace=True)

    return df


def cruzar_dados_climaticos_epidemiologicos(municipio_id, data_inicio, data_fim):
    """
    Cruza automaticamente os dados climáticos históricos (Open-Meteo) com os
    Casos Notificados de sarampo registrados para um determinado Município,
    dentro de um intervalo de datas.

    Parâmetros:
        municipio_id (int): ID do Município (Model Municipio) a ser analisado.
        data_inicio (str ou date): Data inicial do período de análise.
        data_fim (str ou date): Data final do período de análise.

    Retorna:
        pandas.DataFrame: DataFrame diário contendo dados climáticos e a
        contagem de casos notificados (total, confirmados, suspeitos e
        descartados) para cada data, permitindo análise de correlação entre
        variáveis climáticas (ex: influência do El Niño) e a incidência de
        sarampo.
    """
    try:
        municipio = Municipio.objects.get(pk=municipio_id)
    except Municipio.DoesNotExist:
        raise ValueError(f"Município com id={municipio_id} não encontrado.")

    # 1. Busca os dados climáticos históricos via Open-Meteo
    df_clima = buscar_dados_climaticos_openmeteo(
        latitude=municipio.latitude,
        longitude=municipio.longitude,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )

    if df_clima.empty:
        return df_clima

    # 2. Busca os casos notificados no banco de dados local (Django ORM)
    casos_qs = CasoNotificado.objects.filter(
        municipio_id=municipio_id,
        data_notificacao__gte=data_inicio,
        data_notificacao__lte=data_fim,
    ).values('data_notificacao', 'status')

    df_casos = pd.DataFrame(list(casos_qs))

    if df_casos.empty:
        df_clima['total_casos'] = 0
        df_clima['casos_confirmados'] = 0
        df_clima['casos_suspeitos'] = 0
        df_clima['casos_descartados'] = 0
        return df_clima

    df_casos['data_notificacao'] = pd.to_datetime(df_casos['data_notificacao'])

    # 3. Agrega os casos por data e status
    resumo_diario = df_casos.groupby(['data_notificacao', 'status']).size().unstack(fill_value=0)
    resumo_diario.rename(columns={
        'confirmado': 'casos_confirmados',
        'suspeito': 'casos_suspeitos',
        'descartado': 'casos_descartados',
    }, inplace=True)

    for coluna in ['casos_confirmados', 'casos_suspeitos', 'casos_descartados']:
        if coluna not in resumo_diario.columns:
            resumo_diario[coluna] = 0

    resumo_diario['total_casos'] = (
        resumo_diario['casos_confirmados']
        + resumo_diario['casos_suspeitos']
        + resumo_diario['casos_descartados']
    )

    resumo_diario.reset_index(inplace=True)
    resumo_diario.rename(columns={'data_notificacao': 'data'}, inplace=True)

    # 4. Faz o merge (cruzamento) entre clima e epidemiologia por data
    df_final = pd.merge(df_clima, resumo_diario, on='data', how='left')

    colunas_casos = ['total_casos', 'casos_confirmados', 'casos_suspeitos', 'casos_descartados']
    df_final[colunas_casos] = df_final[colunas_casos].fillna(0).astype(int)

    return df_final
