# Plano: Ubivis — Pseudo-CRM (Arquitetura Final)

## Contexto

O sistema atual tem um fluxo redundante: registros semanais manuais que serão substituídos por leads individuais. A nova arquitetura deriva todas as métricas dos próprios leads cadastrados, adiciona CRM com pipeline de vendas, observações por lead, e visões para o time interno e para o CEO (Paulo).

**Lógica central:**
- Lead entra no CRM quando uma reunião é agendada
- Métricas de canal = contagens de `tbl_Leads` por canal
- Custo por canal: estrutura pronta, preenchimento futuro
- Múltiplas observações por lead (a primeira será resumo da empresa, futuramente via IA)

---

## Schema Final (5 tabelas)

### `tbl_Canais`
```sql
CREATE TABLE tbl_Canais (
    id_canal   INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_canal TEXT    UNIQUE NOT NULL
);
```
Dados iniciais: **Meta ADS, Google Ads, LinkedIn, Cold Email, Orgânico**.

---

### `tbl_Campanhas`
```sql
CREATE TABLE tbl_Campanhas (
    id_campanha   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_canal      INTEGER NOT NULL REFERENCES tbl_Canais(id_canal),
    nome_campanha TEXT    UNIQUE NOT NULL,
    publico_alvo  TEXT,
    data_inicio   DATE,
    data_fim      DATE,
    status        TEXT    DEFAULT 'Ativa',
    created_at    TIMESTAMP DEFAULT (datetime('now'))
);
```

---

### `tbl_Leads`
```sql
CREATE TABLE tbl_Leads (
    id_lead          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome             TEXT NOT NULL,
    empresa          TEXT NOT NULL,
    email            TEXT,
    telefone         TEXT,
    id_canal         INTEGER REFERENCES tbl_Canais(id_canal),
    id_campanha      INTEGER REFERENCES tbl_Campanhas(id_campanha),
    origem_canal     TEXT NOT NULL,       -- denormalizado p/ display rápido
    etapa_atual      TEXT NOT NULL DEFAULT 'Reunião Agendada',
    status           TEXT NOT NULL DEFAULT 'Ativo',  -- Ativo | Fechado | Perdido
    valor_estimado   REAL DEFAULT 0,
    data_entrada     DATE NOT NULL DEFAULT (date('now')),
    data_atualizacao DATE,
    created_at       TIMESTAMP DEFAULT (datetime('now'))
);
-- Etapas: 'Reunião Agendada' | 'Reunião Técnica/Validação' |
--         'Proposta Enviada' | 'Negociação' | 'Fechado' | 'Perdido'
```
**Nota:** `notas` foi removido da tabela. Todas as observações ficam em `tbl_Observacoes`.

---

### `tbl_Observacoes`
```sql
CREATE TABLE tbl_Observacoes (
    id_observacao INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lead       INTEGER NOT NULL REFERENCES tbl_Leads(id_lead) ON DELETE CASCADE,
    tipo          TEXT    DEFAULT 'nota',  -- 'resumo_empresa' | 'nota'
    conteudo      TEXT    NOT NULL,
    created_at    TIMESTAMP DEFAULT (datetime('now'))
);
```
- Append-only (sem edição de observações individuais)
- Primeira observação de cada lead é do tipo `resumo_empresa` (campo obrigatório no cadastro, futuramente gerado por IA)
- Observações seguintes são do tipo `nota` (adicionadas pelo time)
- `ON DELETE CASCADE`: deletar o lead apaga suas observações automaticamente

---

### `tbl_Custos_Canal` (pronto para uso futuro)
```sql
CREATE TABLE tbl_Custos_Canal (
    id_custo       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_canal       INTEGER NOT NULL REFERENCES tbl_Canais(id_canal),
    mes_referencia DATE    NOT NULL,  -- primeiro dia do mês (ex: 2026-03-01)
    custo          REAL    NOT NULL DEFAULT 0,
    observacao     TEXT,
    created_at     TIMESTAMP DEFAULT (datetime('now')),
    UNIQUE(id_canal, mes_referencia)
);
```
Quando preenchida: CPL = `custo_mes / leads_no_mes`, CAC = `custo_mes / fechamentos_no_mes`.

---

## Páginas existentes

| Arquivo | Destino |
|---|---|
| `pages/FormTrafego.py` | **Deletar** |
| `pages/FormLinkedin.py` | **Deletar** |
| `pages/FormColdEmail.py` | **Deletar** |
| `Dashboard.py` | **Reescrever** com métricas derivadas de `tbl_Leads` |
| `BackEnd.py` | **Atualizar** — remover funções de lançamento, adicionar funções CRM |
| `init_db.py` | **Reescrever** — novo schema de 5 tabelas |

---

## `BackEnd.py` — Funções

### Constantes
```python
ETAPAS_PIPELINE = [
    "Reunião Agendada", "Reunião Técnica/Validação",
    "Proposta Enviada", "Negociação", "Fechado", "Perdido"
]
STATUS_LEAD = ["Ativo", "Fechado", "Perdido"]
```

### Dropdowns
- `get_canais_dict()` → `{nome: id}`
- `get_campanhas_dict(id_canal=None)` → `{nome: id}` filtrado por canal
- `get_canais_lista()` → `[{id, nome}]` para tela de configurações
- `get_campanhas_lista()` → `[{id, id_canal, nome, status}]` para tela de configurações

### Leads — Escrita
- `salvar_lead(nome, empresa, email, telefone, origem_canal, id_canal, id_campanha, etapa_atual, data_entrada, valor_estimado, resumo_empresa)` → `(bool, str)` — insere lead + observação tipo `resumo_empresa`
- `atualizar_etapa_lead(id_lead, nova_etapa, data_atualizacao)` → `(bool, str)` — auto-atualiza `status`
- `atualizar_lead(id_lead, nome, empresa, email, telefone, valor_estimado)` → `(bool, str)` — edição de dados básicos
- `deletar_lead(id_lead)` → `(bool, str)` — hard delete (CASCADE apaga observações)

### Leads — Leitura
- `get_todos_leads(status_filtro, canal_filtro, etapa_filtro)` → DataFrame com JOIN em `tbl_Campanhas`
- `get_lead_por_id(id_lead)` → dict com todos os campos do lead + nome da campanha
- `get_pipeline_por_etapa()` → DataFrame com count por etapa (todas as etapas, mesmo zeros)
- `get_kpis_crm()` → dict `{total, ativos, fechados, perdidos, valor_pipeline}`
- `get_leads_por_canal()` → DataFrame para gráfico de origem
- `get_conversao_por_canal()` → DataFrame: canal, total leads, fechados, taxa %

### Observações
- `salvar_observacao(id_lead, conteudo, tipo='nota')` → `(bool, str)`
- `get_observacoes_lead(id_lead)` → DataFrame `[created_at, tipo, conteudo]` ORDER BY created_at DESC

### Configurações — Canais
- `salvar_canal(nome_canal)` → `(bool, str)`
- `atualizar_canal(id_canal, novo_nome)` → `(bool, str)`
- `deletar_canal(id_canal)` → `(bool, str)` — falha se canal tiver leads ou campanhas vinculadas

### Configurações — Campanhas
- `salvar_campanha(nome, id_canal, publico_alvo, data_inicio, data_fim)` → `(bool, str)`
- `atualizar_campanha(id_campanha, nome, publico_alvo, status)` → `(bool, str)`
- `deletar_campanha(id_campanha)` → `(bool, str)` — falha se campanha tiver leads vinculados

---

## Páginas a criar

### `pages/FormLead.py` — Cadastrar Novo Lead
**Campos:**
- Nome*, Empresa* (col1/col2)
- Email, Telefone (col1/col2)
- Canal de Origem*, Campanha (filtrada dinamicamente)
- Etapa Inicial (default: "Reunião Agendada"), Data de Entrada
- Valor Estimado R$
- **Resumo da Empresa*** (text_area) — salvo como observação tipo `resumo_empresa`

---

### `pages/Pipeline.py` — Gestão Interna de Leads
1. KPI row: Total | Ativos | Fechados | Valor Pipeline R$
2. Gráfico barras horizontais por etapa
3. Filtros + tabela de leads
4. `@st.dialog("Detalhes do Lead")`:
   - Dados do lead + edição
   - Formulário para atualizar etapa
   - Campo para nova observação + lista de observações existentes
   - Botão excluir com confirmação (checkbox)

---

### `pages/VisaoCEO.py` — Dashboard Executivo (read-only)
1. Header: Total Leads | Pipeline R$ | Fechados | Taxa Conversão
2. Canais: gráfico + tabela de conversão por canal
3. Funil por etapa
4. Tabela de leads ativos (sem email/telefone/observações)

---

### `pages/Configuracoes.py` — Gestão de Canais e Campanhas
**Tabs:** Canais | Campanhas

- **Canais:** listar, renomear, excluir (bloqueado se tiver dependências), adicionar
- **Campanhas:** listar, editar, excluir (bloqueado se tiver leads), adicionar

---

### `Dashboard.py` — Reescrever
1. KPIs CRM
2. Leads por canal
3. Funil pipeline
4. Conversão por canal
5. Aviso CPL/CAC futuro

---

## Ordem de Implementação

1. `init_db.py` — reescrever + executar
2. `BackEnd.py` — limpar + adicionar funções CRM
3. Deletar `FormTrafego.py`, `FormLinkedin.py`, `FormColdEmail.py`
4. `pages/FormLead.py`
5. `pages/Pipeline.py`
6. `pages/VisaoCEO.py`
7. `pages/Configuracoes.py`
8. `Dashboard.py`

---

## Verificação / Teste

1. `python init_db.py` → confirmar 5 tabelas sem erro
2. `FormLead.py` → cadastrar lead → confirmar em `tbl_Leads` + `tbl_Observacoes`
3. `Pipeline.py` → clicar no lead → dialog → atualizar etapa → `st.rerun()` reflete
4. `Pipeline.py` → adicionar observação → aparece na lista
5. `Pipeline.py` → deletar lead → desaparece + CASCADE apagou observações
6. `Configuracoes.py` → adicionar canal → aparece no `FormLead.py`
7. `Configuracoes.py` → excluir canal com leads → deve falhar com erro claro
8. `Dashboard.py` e `VisaoCEO.py` → KPIs batem com `tbl_Leads`
9. Verificar Streamlit >= 1.36 para `@st.dialog`
