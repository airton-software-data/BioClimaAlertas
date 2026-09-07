from django.core.management.base import BaseCommand
from alertas.models import Municipio, CasoNotificado, Sintoma
from datetime import date

class Command(BaseCommand):
    help = 'Simula a ingestão de um arquivo CSV de notificações'

    def handle(self, *args, **kwargs):
        self.stdout.write("Iniciando Pipeline de Ingestão...")

        # 1. Garantir que os Sintomas básicos existam (Data Seeding)
        sintomas_base = ['Febre Alta', 'Tosse', 'Coriza', 'Manchas Vermelhas', 'Dificuldade Respiratória']
        for nome in sintomas_base:
            Sintoma.objects.get_or_create(nome=nome)

        # 2. Simulando a leitura de uma linha de um CSV
        # Imagina que isso veio de uma planilha:
        dados_da_planilha = [
            {'municipio': 'Sé', 'data': '2024-03-10', 'status': 'confirmado', 'sintomas': ['Febre Alta', 'Tosse']},
            {'municipio': 'Itaquera', 'data': '2024-03-12', 'status': 'suspeito', 'sintomas': ['Manchas Vermelhas']},
        ]

        for linha in dados_da_planilha:
            # Busca o município
            m = Municipio.objects.get(nome=linha['municipio'])
            
            # Cria o caso
            caso = CasoNotificado.objects.create(
                municipio=m,
                data_notificacao=linha['data'],
                status=linha['status'],
                fonte_origem='IMPORTACAO_CSV_MARCO'
            )

            # ADICIONANDO SINTOMAS (Relacionamento ManyToMany)
            for nome_sintoma in linha['sintomas']:
                sintoma_obj = Sintoma.objects.get(nome=nome_sintoma)
                caso.sintomas.add(sintoma_obj) # O método .add() cria o elo na tabela intermediária

        self.stdout.write(self.style.SUCCESS("Pipeline concluído com sucesso!"))