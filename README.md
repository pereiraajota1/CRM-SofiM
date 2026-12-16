# 📋 CRM Sofim

Sistema de gestão para a **Sofim**, agência de social media. Centraliza clientes, orçamentos, contratos e controle financeiro, com custo zero de infraestrutura. 🚧 Em desenvolvimento. Projeto de aprendizado construído por sprints.

---

## ✨ Funcionalidades

- 👥 **Clientes**: cadastro completo com validação de CPF/CNPJ, e-mail e contatos
- 🧮 **Orçamentos**: itens de custo de produção (transporte, filmagem, edição) mais margem de lucro, gerando o preço final
- 📑 **Contratos**: planos e serviços pontuais, com desconto, local do serviço, limite de revisões e alerta de vencimento
- 🎬 **Atividades**: o que cada contrato inclui e quanto já foi entregue
- 💰 **Pagamentos**: controle por parcela, atrasos e fila de notas fiscais, com número e link da NF

---

## 🛠️ Tecnologias

| Camada | Ferramenta |
|---|---|
| Linguagem | Python |
| Ambiente e dependências | uv |
| Interface web | Streamlit (próxima etapa) |
| Banco de dados | Google Sheets via API (próxima etapa) |
| Hospedagem | Streamlit Community Cloud |

Tudo no plano gratuito.

---

## 🗂️ Estrutura

```text
CRM-SofiM/
├── src/crm_sofim/
│   ├── models/      # entidades: cliente, contrato, atividade, pagamento, orçamento, item de custo
│   ├── services/    # integração com o Google Sheets
│   └── utils/       # validadores e conversores
├── tests/           # testes
├── docs/            # documentação e mapa do projeto
├── app.py           # interface Streamlit
└── pyproject.toml
```

### Como os dados se ligam

- Orçamento aponta para o **cliente** e, se aprovado, gera o **contrato**
- Atividades e pagamentos apontam para o **contrato**
- Itens de custo apontam para o **orçamento**

---

## 🚀 Como rodar

```bash
git clone https://github.com/pereiraajota1/CRM-SofiM.git
cd CRM-SofiM
uv sync
uv run app.py
```

---

## 🗺️ Roadmap

- [x] **Sprint 1**: ambiente, arquitetura e modelos de dados
- [ ] **Sprint 2**: integração com o Google Sheets
- [ ] **Sprint 3**: telas em Streamlit (clientes, orçamentos, contratos, parcelas)
- [ ] **Sprint 4**: login, alertas e deploy no Streamlit Community Cloud

---

## 🔐 Segurança

Credenciais e chaves nunca vão para o repositório. Ficam nos segredos do Streamlit e no `.gitignore`.

---

Feito com ☕ por **Jota**, para ajudar a Sofim a crescer.