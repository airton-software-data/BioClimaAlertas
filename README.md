# BioClimaAlertas: Plataforma Integrada de Vigilância Epidemiológica e Climática

![Demonstração do Painel](docs/painel_BioClima1.png)

O **BioClimaAlertas** é um sistema analítico voltado à tomada de decisão em saúde pública e defesa civil, integrando microdados epidemiológicos de transmissão de **Sarampo** a indicadores hidrometeorológicos globais e locais (**El Niño / NOAA** e **Open-Meteo**).

A ferramenta processa e correlaciona a quebra de barreira imunológica municipal (cobertura da segunda dose da Tríplice Viral $D_2 < 95\%$) a volumes pluviométricos críticos, prescrevendo condutas operacionais imediatas para equipes de Atenção Básica (UBS/ESF) e Vigilância em Saúde.

---

## 🎯 Principais Funcionalidades

- **Ingestão Dinâmica NOAA/CPC:** Monitoramento em tempo real do índice oceânico de anomalia da Temperatura da Superfície do Mar (TSM) no setor Niño 3.4.
- **Camada Hidrometeorológica com Cache:** Integração com a API Open-Meteo para rastreamento de acumulados pluviométricos (7 dias) e temperaturas extremas, protegida por cache nativo de 60 minutos.
- **Pipeline de Microdados (Pandas):** Ingestão estruturada via comando de terminal (`atualizar_sarampo`), tratando nulos, agregando registros municipais e segregando notificações entre casos **autóctones** (transmissão local ativa) e **importados**.
- **Georreferenciamento e Semiótica Visual:** Visualização integrada no Leaflet (círculos proporcionais coloridos com base na matriz de severidade) e Chart.js sincronizado.
- **Motor de Ações Operacionais:** Matriz prescritiva que gera condutas de campo (bloqueio vacinal em 72h, vigilância pós-alagamento para leptospirose/DDA e rastreamento de contatos).
- **Boletim de Situação Executivo:** Emissão e impressão acessível de relatório padronizado em formato A4/PDF para auditorias e reuniões de colegiado.

---

## 🏗️ Arquitetura e Tecnologias

- **Linguagem & Framework:** Python 3.12, Django 6.1
- **Processamento de Dados:** Pandas
- **Persistência Relacional:** SQLite
- **Frontend & Visualização:** HTML5 semântico e acessível (WAI-ARIA), Tailwind/CSS Modular, Leaflet.js e Chart.js
- **Fontes Externas:**
  - *NOAA/CPC* (Climate Prediction Center - Dataset `wksst9120.for`)
  - *Open-Meteo Climate Forecast API*
  - *SES-SP / CVE / DataSUS* (Bases de referência de cobertura e agravos)

---

## 🚀 Instalação e Execução Local

### Pré-requisitos

- Python 3.12+ instalado
- Git configurado na máquina

### 1. Clonar o repositório

```bash
git clone [https://github.com/airton-software-data/BioClimaAlertas.git](https://github.com/airton-software-data/BioClimaAlertas.git)
cd BioClimaAlertas
