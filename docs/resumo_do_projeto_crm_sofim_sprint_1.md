# 📋 Resumo do Projeto: CRM & Financeiro — Agência Sofim

Este documento consolida toda a arquitetura, decisões técnicas e implementações concluídas durante a **Sprint 1 (Modelagem de Dados e Utilitários)** do sistema de gestão da agência **Sofim**.

---

## 1. Visão Geral e Arquitetura

* **Objetivo do Sistema:** Centralizar o cadastro de clientes, o acompanhamento de vigência de contratos (com alertas de vencimento) e o controle financeiro (parcelas, inadimplência e fila de emissão de Notas Fiscais).
* **Stack Tecnológica (Custo Zero):**
  * **Linguagem:** Python 3.15+
  * **Gerenciador de Pacotes/Ambiente:** `uv` (com `.venv` e `pyproject.toml`)
  * **Interface Web (Próximas Sprints):** Streamlit
  * **Banco de Dados (Próximas Sprints):** Google Sheets via API

### Estrutura de Diretórios Atual

```text
CRM-SofiM/
├── .venv/                       # Ambiente virtual isolado
├── app.py                       # Script raiz (atualmente usado para testes de serialização)
├── pyproject.toml               # Configuração do projeto e dependências
├── uv.lock                      # Trava de versões do ambiente
└── src/
    └── crm_sofim/
        ├── __init__.py
        ├── models/              # Regras de negócio e entidades do domínio
        │   ├── __init__.py
        │   ├── cliente.py
        │   ├── contrato.py
        │   └── pagamento.py
        ├── services/            # Integrações externas (ex: Google Sheets - Sprint 2)
        │   └── __init__.py
        └── utils/               # Funções puras de apoio reutilizáveis
            ├── __init__.py
            ├── validators.py
            └── serializers.py
```

---

## 2. Camada de Utilitários (`src/crm_sofim/utils/`)

Para evitar repetição de código entre os modelos e proteger o sistema contra inconsistências típicas de planilhas (como números lidos como texto ou células vazias), criamos dois módulos compartilhados:

### `validators.py` (Limpeza e Validação)
* `limpar_numeros(texto)`: Remove pontos, traços, barras, parênteses e espaços, mantendo apenas dígitos (usado em CPF/CNPJ, CEP, telefone e WhatsApp).
* `validar_documento(documento)`: Verifica se o documento limpo possui exatamente 11 dígitos (CPF) ou 14 dígitos (CNPJ).
* `validar_email(email)`: Garante a presença de `@` e domínio válido.
* `formatar_instagram(arroba)`: Remove espaços e garante o prefixo `@`.
* `validar_valor_positivo(valor)`: Impede valores financeiros zerados ou negativos (`valor > 0`).
* `validar_dia_mes(dia)`: Garante dias de vencimento válidos (`1 <= dia <= 31`).
* `validar_status(status, permitidos)`: Valida se o status pertence ao conjunto permitido de cada entidade.

### `serializers.py` (Conversão Google Sheets $\leftrightarrow$ Python)
* `para_bool(valor)`: Converte strings como `"TRUE"`, `"1"`, `"SIM"` ou booleanos nativos para `bool`.
* `para_data(valor)`: Converte strings no padrão ISO (`YYYY-MM-DD`) para objetos `datetime.date`.
* `para_data_opcional(valor)`: Converte strings ISO para `date` ou retorna `None` quando a célula da planilha estiver vazia (`""`).
* `data_para_iso(data)`: Converte `date` para string ISO (`YYYY-MM-DD`) ou retorna `""` caso seja `None`.

---

## 3. Camada de Modelos (`src/crm_sofim/models/`)

Todos os modelos foram construídos utilizando `@dataclass`, validação automática via `__post_init__`, e métodos `to_dict()` / `from_dict()` para comunicação direta com linhas do Google Sheets.

### `Cliente` (`models/cliente.py`)
* **Atributos:** `id`, `nome_empresa`, `razao_social`, `telefone`, `email`, `whatsapp`, `instagram`, `acesso_perfil`, `responsavel`, `documento`, `rua`, `cidade`, `cep`, `ativo`, `data_cadastro`.
* **Comportamentos:** Valida obrigatoriedade de nome, documento (CPF/CNPJ) e e-mail; normaliza e-mail para minúsculas, formata `@` no Instagram, limpa pontuação de números e preenche `data_cadastro` automaticamente com a data atual caso não seja informada.

### `Contrato` (`models/contrato.py`)
* **Atributos:** `id`, `cliente_id`, `descricao_servicos`, `valor_mensal`, `dia_vencimento`, `data_inicio`, `data_fim`, `renovacao_automatica`, `status` (`"ativo"`, `"encerrado"`, `"cancelado"`).
* **Propriedades Inteligentes (`@property`):**
  * `dias_para_vencer`: Calcula dinamicamente `(data_fim - date.today()).days`.
  * `esta_vencendo`: Retorna `True` se o contrato estiver `"ativo"` e vencer nos próximos **30 dias**.

### `Pagamento` (`models/pagamento.py`)
* **Atributos:** `id`, `contrato_id`, `cliente_id`, `parcela_numero`, `valor`, `data_vencimento`, `data_pagamento` (`date | None`), `status` (`"pendente"`, `"pago"`, `"atrasado"`, `"cancelado"`), `nf_emitida` (`bool`).
* **Propriedades Inteligentes (`@property`):**
  * `esta_atrasado`: Identifica automaticamente parcelas não pagas cuja `data_vencimento` já passou.
  * `precisa_emitir_nf`: Filtra pagamentos já compensados (`status == "pago"`) que ainda não tiveram Nota Fiscal emitida (`nf_emitida == False`), alimentando a fila operacional para envio ao parceiro contábil.

---

## 4. Próximos Passos (Roadmap)

* [x] **Sprint 1:** Configuração do ambiente (`uv`), arquitetura `src/`, utilitários (`validators` e `serializers`) e modelos centrais (`Cliente`, `Contrato`, `Pagamento`).
* [ ] **Sprint 2 (Próxima):** Configurar credenciais da Google Cloud Service Account e criar `services/sheets_service.py` para ler, inserir e atualizar registros nas abas da planilha.
* [ ] **Sprint 3:** Construir a interface web interativa no `app.py` com **Streamlit** (telas de cadastro, dashboard de alertas de contratos e controle financeiro/NFs).
* [ ] **Sprint 4:** Adicionar geração de recibos/orçamentos em PDF e realizar o deploy gratuito no Streamlit Community Cloud.