from crm_sofim.models.atividade import Atividade
from crm_sofim.services.sheets_service import SheetsService

s = SheetsService()
a = Atividade("AT-TESTE", "CT-001", "Teste de conexão", 2)
s.inserir("atividades", a.to_dict())
print(s.listar("atividades"))
s.excluir("atividades", "AT-TESTE")
print(s.listar("atividades"))
