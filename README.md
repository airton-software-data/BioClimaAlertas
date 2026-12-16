# BioClima Alertas — Monitoramento Epidemiológico & Climático (SP)

Painel integrado de vigilância em saúde pública e anomalias climáticas para o Estado de São Paulo. A aplicação cruza dados epidemiológicos multi-agravo com indicadores meteorológicos e oceânicos (El Niño / Niño 3.4) para apoiar a tomada de decisão, gerar condutas operacionais e projetar a tendência de casos.

## Principais Funcionalidades

- **Vigilância Multi-Agravo:** Monitoramento integrado de **Sarampo**, **COVID-19 / SRAG**, **Mpox**, **Dengue / Arboviroses** e **Leptospirose / DDA**, com filtros interativos por agravo.
- **Sincronização Automatizada de APIs:**
  - **Open-Meteo API:** Temperatura atual, chuva acumulada (7 dias), previsão de precipitação e umidade para a Grande SP.
  - **NOAA / CPC:** Índice semanal da anomalia oceânica **Niño 3.4** (El Niño / La Niña / Neutro).
  - **InfoDengue (Fiocruz/FGV):** Coleta automática de casos prováveis e nível de alerta de Dengue por código IBGE.
  - **OpenDataSUS (SIVEP-Gripe via CKAN):** Descoberta dinâmica da URL mais recente e leitura em *streaming* de casos de COVID-19/SRAG em SP.
- **Modelagem Preditiva:** Projeção da curva de casos para os próximos 7 dias utilizando **Regressão Polinomial** (`pandas` + `scikit-learn`).
- **Visualização Geoespacial e Gráfica:** Mapa interativo com **Leaflet.js** (classificação de risco em 3 níveis) e gráfico de barras com **Chart.js** (alternância entre escala linear e logarítmica).
- **Relatório em PDF:** Exportação direta do painel formatada para impressão (`@media print`).
- **Importação de Bases Oficiais:** Comando Django (`importar_csv_oficial`) para carga de arquivos CSV do SINAN, SIVEP-Gripe e CVE-SP.

## Tecnologias Utilizadas

- **Backend:** Python 3.12, Django, Gunicorn
- **Banco de Dados:** PostgreSQL 16 (via Docker Compose) e SQLite (desenvolvimento local)
- **Ciência de Dados:** Pandas, NumPy, Scikit-Learn
- **Frontend:** HTML5, CSS3, JavaScript, Chart.js, Leaflet.js
- **Infraestrutura:** Docker & Docker Hub (`airton2022/bioclima-alertas`)

---

## Como Executar com Docker

### Opção 1: Execução Rápida (`docker run`)

Ideal para testar a aplicação rapidamente usando a imagem publicada no Docker Hub (com SQLite):

```bash
docker run --rm -p 8000:8000 airton2022/bioclima-alertas:latest
