# Fase 1 — Fundacao (Banco de Dados + BackEnd)

## Objetivo

Substituir o schema antigo (baseado em lancamentos semanais) pelo novo schema CRM de 5 tabelas, e reescrever o BackEnd.py com todas as funcoes de leitura e escrita necessarias para o pseudo-CRM. Esta fase eh a base de tudo — nada funciona sem ela.

## Pre-requisitos

- Nenhum. Esta eh a primeira fase.
- Ter Python 3.x com sqlite3, pandas, numpy instalados (ja estao).
- Backup manual do `database.db` atual caso queira preservar dados antigos.

---

## Arquivos a Modificar/Criar/Deletar

| Arquivo | Acao | Descricao |
|---|---|---|
| `init_db.py` | **Reescrever** | Novo schema de 5 tabelas |
| `BackEnd.py` | **Reescrever** | Remover funcoes de lancamento, criar funcoes CRM |
| `pages/FormColdEmail.py` | **Deletar** | Sera substituido por FormLead.py na Fase 2 |
| `pages/FormLinkedin.py` | **Deletar** | Sera substituido por FormLead.py na Fase 2 |
| `pages/FormTrafego.py` | **Deletar** | Sera substituido por FormLead.py na Fase 2 |

---

## 1. `init_db.py` — Reescrever Completo

### O que fazer

Reescrever o script para criar 5 tabelas no novo schema CRM. O script deve:
- Remover o banco antigo (com confirmacao no terminal)
- Criar as 5 tabelas com PRAGMA foreign_keys = ON
- Inserir dados iniciais nos canais
- NAO inserir campanhas iniciais (serao criadas pela pagina de Configuracoes)

### Codigo completo

```python
import sqlite3
import os

DB_FILE = "database.db"

CREATE_CANAIS = """
CREATE TABLE IF NOT EXISTS tbl_Canais (
    id_canal   INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_canal TEXT    UNIQUE NOT NULL
);
"""

CREATE_CAMPANHAS = """
CREATE TABLE IF NOT EXISTS tbl_Campanhas (
    id_campanha   INTEGER PRIMARY KEY AUTOINCREMENT,
    id_canal      INTEGER NOT NULL REFERENCES tbl_Canais(id_canal),
    nome_campanha TEXT    UNIQUE NOT NULL,
    publico_alvo  TEXT,
    data_inicio   DATE,
    data_fim      DATE,
    status        TEXT    DEFAULT 'Ativa',
    created_at    TIMESTAMP DEFAULT (datetime('now'))
);
"""

CREATE_LEADS = """
CREATE TABLE IF NOT EXISTS tbl_Leads (
    id_lead          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome             TEXT NOT NULL,
    empresa          TEXT NOT NULL,
    email            TEXT,
    telefone         TEXT,
    id_canal         INTEGER REFERENCES tbl_Canais(id_canal),
    id_campanha      INTEGER REFERENCES tbl_Campanhas(id_campanha),
    origem_canal     TEXT NOT NULL,
    etapa_atual      TEXT NOT NULL DEFAULT 'Reuniao Agendada',
    status           TEXT NOT NULL DEFAULT 'Ativo',
    valor_estimado   REAL DEFAULT 0,
    data_entrada     DATE NOT NULL DEFAULT (date('now')),
    data_atualizacao DATE,
    created_at       TIMESTAMP DEFAULT (datetime('now'))
);
"""

CREATE_OBSERVACOES = """
CREATE TABLE IF NOT EXISTS tbl_Observacoes (
    id_observacao INTEGER PRIMARY KEY AUTOINCREMENT,
    id_lead       INTEGER NOT NULL REFERENCES tbl_Leads(id_lead) ON DELETE CASCADE,
    tipo          TEXT    DEFAULT 'nota',
    conteudo      TEXT    NOT NULL,
    created_at    TIMESTAMP DEFAULT (datetime('now'))
);
"""

CREATE_CUSTOS_CANAL = """
CREATE TABLE IF NOT EXISTS tbl_Custos_Canal (
    id_custo       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_canal       INTEGER NOT NULL REFERENCES tbl_Canais(id_canal),
    mes_referencia DATE    NOT NULL,
    custo          REAL    NOT NULL DEFAULT 0,
    observacao     TEXT,
    created_at     TIMESTAMP DEFAULT (datetime('now')),
    UNIQUE(id_canal, mes_referencia)
);
"""

CANAIS_INICIAIS = [
    ('Meta Ads',),
    ('Google Ads',),
    ('LinkedIn',),
    ('Cold Email',),
    ('Organico',),
]


def inicializar_banco():
    """
    Cria o banco de dados com o schema CRM de 5 tabelas.
    Remove o banco antigo se existir.
    """
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
        print(f"Banco antigo '{DB_FILE}' removido.")

    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")

        # Criar tabelas na ordem correta (respeitar foreign keys)
        cursor.execute(CREATE_CANAIS)
        print("tbl_Canais criada.")

        cursor.execute(CREATE_CAMPANHAS)
        print("tbl_Campanhas criada.")

        cursor.execute(CREATE_LEADS)
        print("tbl_Leads criada.")

        cursor.execute(CREATE_OBSERVACOES)
        print("tbl_Observacoes criada.")

        cursor.execute(CREATE_CUSTOS_CANAL)
        print("tbl_Custos_Canal criada.")

        # Inserir canais iniciais
        cursor.executemany(
            "INSERT INTO tbl_Canais (nome_canal) VALUES (?);",
            CANAIS_INICIAIS
        )
        print(f"{len(CANAIS_INICIAIS)} canais iniciais inseridos.")

        conn.commit()
        print(f"\nBanco '{DB_FILE}' inicializado com sucesso. 5 tabelas criadas.")

    except Exception as e:
        print(f"Erro ao inicializar banco: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    inicializar_banco()
```

### Notas importantes

- Os canais iniciais sao: **Meta Ads, Google Ads, LinkedIn, Cold Email, Organico** (conforme plan.md, ajustado — "Cold Email" substitui "Apollo" para ser mais generico, e "Organico" eh obrigatorio pela constitution.md como fallback).
- `tbl_Campanhas` agora tem `id_canal` como FK — cada campanha pertence a um canal.
- `tbl_Observacoes` tem `ON DELETE CASCADE` — deletar lead apaga observacoes.
- `tbl_Custos_Canal` fica vazia — sera preenchida no futuro.
- A tabela `tbl_Lancamentos` antiga **nao existe mais**.

---

## 2. `BackEnd.py` — Reescrever Completo

### O que fazer

Remover todas as funcoes de lancamento semanal e substituir por funcoes CRM. Manter os helpers `_get_db_connection()` e `_run_query_to_df()` que ja existem. Adicionar constantes e todas as funcoes listadas no plan.md.

### Estrutura do arquivo

```python
import pandas as pd
import sqlite3
from datetime import date

DB_FILE = "database.db"

# --- CONSTANTES ---

ETAPAS_PIPELINE = [
    "Reuniao Agendada",
    "Reuniao Tecnica/Validacao",
    "Proposta Enviada",
    "Negociacao",
    "Fechado",
    "Perdido",
]

STATUS_LEAD = ["Ativo", "Fechado", "Perdido"]


# --- HELPERS (manter os existentes) ---

def _get_db_connection():
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"Erro ao conectar ao banco de dados: {e}")
        return None


def _run_query_to_df(query, params=()):
    try:
        with _get_db_connection() as conn:
            df = pd.read_sql_query(query, conn, params=params)
            return df
    except sqlite3.Error:
        print("Erro ao executar a query")
        return pd.DataFrame()
```

### Funcoes — Dropdowns

```python
def get_canais_dict():
    """Retorna {nome_canal: id_canal} para dropdowns."""
    query = "SELECT id_canal, nome_canal FROM tbl_Canais ORDER BY nome_canal;"
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            rows = cursor.fetchall()
            return {row["nome_canal"]: row["id_canal"] for row in rows}
    except Exception:
        print("Erro ao buscar canais")
        return {}


def get_campanhas_dict(id_canal=None):
    """
    Retorna {nome_campanha: id_campanha} para dropdowns.
    Se id_canal fornecido, filtra por canal.
    Retorna apenas campanhas ativas.
    """
    if id_canal:
        query = """SELECT id_campanha, nome_campanha FROM tbl_Campanhas
                   WHERE status = 'Ativa' AND id_canal = ? ORDER BY nome_campanha;"""
        params = (id_canal,)
    else:
        query = """SELECT id_campanha, nome_campanha FROM tbl_Campanhas
                   WHERE status = 'Ativa' ORDER BY nome_campanha;"""
        params = ()
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return {row["nome_campanha"]: row["id_campanha"] for row in rows}
    except Exception:
        print("Erro ao buscar campanhas")
        return {}


def get_canais_lista():
    """Retorna lista de dicts [{id_canal, nome_canal}] para tela de configuracoes."""
    query = "SELECT id_canal, nome_canal FROM tbl_Canais ORDER BY nome_canal;"
    return _run_query_to_df(query)


def get_campanhas_lista():
    """Retorna lista de campanhas com info do canal para tela de configuracoes."""
    query = """
    SELECT c.id_campanha, c.nome_campanha, c.id_canal,
           ca.nome_canal, c.publico_alvo, c.status,
           c.data_inicio, c.data_fim
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    ORDER BY c.nome_campanha;
    """
    return _run_query_to_df(query)
```

### Funcoes — Leads (Escrita)

```python
def salvar_lead(nome, empresa, email, telefone, origem_canal, id_canal,
                id_campanha, etapa_atual, data_entrada, valor_estimado,
                resumo_empresa):
    """
    Insere novo lead + observacao tipo 'resumo_empresa'.
    Retorna (bool, str).
    """
    query_lead = """
    INSERT INTO tbl_Leads (
        nome, empresa, email, telefone, origem_canal, id_canal,
        id_campanha, etapa_atual, status, valor_estimado, data_entrada
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Ativo', ?, ?);
    """
    query_obs = """
    INSERT INTO tbl_Observacoes (id_lead, tipo, conteudo)
    VALUES (?, 'resumo_empresa', ?);
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_lead, (
                nome, empresa, email, telefone, origem_canal, id_canal,
                id_campanha, etapa_atual, valor_estimado, data_entrada
            ))
            id_lead = cursor.lastrowid
            cursor.execute(query_obs, (id_lead, resumo_empresa))
            conn.commit()
        return True, "Lead salvo com sucesso!"
    except sqlite3.Error as e:
        return False, f"Erro ao salvar lead: {e}"


def atualizar_etapa_lead(id_lead, nova_etapa, data_atualizacao=None):
    """
    Atualiza etapa do lead e auto-atualiza status.
    - Fechado -> status = 'Fechado'
    - Perdido -> status = 'Perdido'
    - Qualquer outra -> status = 'Ativo'
    Retorna (bool, str).
    """
    if data_atualizacao is None:
        data_atualizacao = date.today().isoformat()

    if nova_etapa == "Fechado":
        novo_status = "Fechado"
    elif nova_etapa == "Perdido":
        novo_status = "Perdido"
    else:
        novo_status = "Ativo"

    query = """
    UPDATE tbl_Leads
    SET etapa_atual = ?, status = ?, data_atualizacao = ?
    WHERE id_lead = ?;
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nova_etapa, novo_status, data_atualizacao, id_lead))
            conn.commit()
        return True, f"Etapa atualizada para '{nova_etapa}'."
    except sqlite3.Error as e:
        return False, f"Erro ao atualizar etapa: {e}"


def atualizar_lead(id_lead, nome, empresa, email, telefone, valor_estimado):
    """Atualiza dados basicos do lead. Retorna (bool, str)."""
    query = """
    UPDATE tbl_Leads
    SET nome = ?, empresa = ?, email = ?, telefone = ?,
        valor_estimado = ?, data_atualizacao = date('now')
    WHERE id_lead = ?;
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nome, empresa, email, telefone, valor_estimado, id_lead))
            conn.commit()
        return True, "Lead atualizado com sucesso!"
    except sqlite3.Error as e:
        return False, f"Erro ao atualizar lead: {e}"


def deletar_lead(id_lead):
    """Hard delete do lead. CASCADE apaga observacoes. Retorna (bool, str)."""
    query = "DELETE FROM tbl_Leads WHERE id_lead = ?;"
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (id_lead,))
            conn.commit()
        return True, "Lead deletado com sucesso."
    except sqlite3.Error as e:
        return False, f"Erro ao deletar lead: {e}"
```

### Funcoes — Leads (Leitura)

```python
def get_todos_leads(status_filtro=None, canal_filtro=None, etapa_filtro=None):
    """
    Retorna DataFrame com todos os leads, com JOIN em tbl_Campanhas.
    Filtros opcionais por status, canal e etapa.
    """
    query = """
    SELECT l.id_lead, l.nome, l.empresa, l.email, l.telefone,
           l.origem_canal, l.etapa_atual, l.status, l.valor_estimado,
           l.data_entrada, l.data_atualizacao,
           COALESCE(c.nome_campanha, '-') AS nome_campanha
    FROM tbl_Leads l
    LEFT JOIN tbl_Campanhas c ON l.id_campanha = c.id_campanha
    WHERE 1=1
    """
    params = []

    if status_filtro and status_filtro != "Todos":
        query += " AND l.status = ?"
        params.append(status_filtro)

    if canal_filtro and canal_filtro != "Todos":
        query += " AND l.origem_canal = ?"
        params.append(canal_filtro)

    if etapa_filtro and etapa_filtro != "Todas":
        query += " AND l.etapa_atual = ?"
        params.append(etapa_filtro)

    query += " ORDER BY l.data_entrada DESC;"
    return _run_query_to_df(query, tuple(params))


def get_lead_por_id(id_lead):
    """Retorna dict com todos os campos do lead + nome_campanha."""
    query = """
    SELECT l.*, COALESCE(c.nome_campanha, '-') AS nome_campanha
    FROM tbl_Leads l
    LEFT JOIN tbl_Campanhas c ON l.id_campanha = c.id_campanha
    WHERE l.id_lead = ?;
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (id_lead,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    except sqlite3.Error:
        return None


def get_pipeline_por_etapa():
    """
    Retorna DataFrame com count por etapa.
    Inclui TODAS as etapas, mesmo com zero leads.
    """
    # Buscar contagens reais
    query = """
    SELECT etapa_atual AS etapa, COUNT(*) AS quantidade
    FROM tbl_Leads
    WHERE status = 'Ativo'
    GROUP BY etapa_atual;
    """
    df = _run_query_to_df(query)

    # Garantir todas as etapas ativas (sem Fechado/Perdido no grafico de pipeline)
    etapas_ativas = [e for e in ETAPAS_PIPELINE if e not in ("Fechado", "Perdido")]
    df_completo = pd.DataFrame({"etapa": etapas_ativas})
    df_completo = df_completo.merge(df, on="etapa", how="left").fillna(0)
    df_completo["quantidade"] = df_completo["quantidade"].astype(int)
    return df_completo


def get_kpis_crm():
    """
    Retorna dict com KPIs do CRM:
    {total, ativos, fechados, perdidos, valor_pipeline}
    """
    query = """
    SELECT
        COUNT(*) AS total,
        SUM(CASE WHEN status = 'Ativo' THEN 1 ELSE 0 END) AS ativos,
        SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados,
        SUM(CASE WHEN status = 'Perdido' THEN 1 ELSE 0 END) AS perdidos,
        COALESCE(SUM(CASE WHEN status = 'Ativo' THEN valor_estimado ELSE 0 END), 0) AS valor_pipeline
    FROM tbl_Leads;
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            if row:
                return {
                    "total": row["total"] or 0,
                    "ativos": row["ativos"] or 0,
                    "fechados": row["fechados"] or 0,
                    "perdidos": row["perdidos"] or 0,
                    "valor_pipeline": row["valor_pipeline"] or 0,
                }
    except sqlite3.Error:
        pass
    return {"total": 0, "ativos": 0, "fechados": 0, "perdidos": 0, "valor_pipeline": 0}


def get_leads_por_canal():
    """Retorna DataFrame com count de leads por canal (para grafico de origem)."""
    query = """
    SELECT origem_canal AS canal, COUNT(*) AS quantidade
    FROM tbl_Leads
    GROUP BY origem_canal
    ORDER BY quantidade DESC;
    """
    return _run_query_to_df(query)


def get_conversao_por_canal():
    """
    Retorna DataFrame: canal, total_leads, fechados, taxa_conversao.
    """
    query = """
    SELECT
        origem_canal AS canal,
        COUNT(*) AS total_leads,
        SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados
    FROM tbl_Leads
    GROUP BY origem_canal
    ORDER BY total_leads DESC;
    """
    df = _run_query_to_df(query)
    if not df.empty:
        df["taxa_conversao"] = (df["fechados"] / df["total_leads"] * 100).round(1)
    else:
        df = pd.DataFrame(columns=["canal", "total_leads", "fechados", "taxa_conversao"])
    return df
```

### Funcoes — Observacoes

```python
def salvar_observacao(id_lead, conteudo, tipo="nota"):
    """Insere nova observacao para um lead. Retorna (bool, str)."""
    query = """
    INSERT INTO tbl_Observacoes (id_lead, tipo, conteudo)
    VALUES (?, ?, ?);
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (id_lead, tipo, conteudo))
            conn.commit()
        return True, "Observacao salva com sucesso!"
    except sqlite3.Error as e:
        return False, f"Erro ao salvar observacao: {e}"


def get_observacoes_lead(id_lead):
    """Retorna DataFrame [created_at, tipo, conteudo] ordenado por data DESC."""
    query = """
    SELECT created_at, tipo, conteudo
    FROM tbl_Observacoes
    WHERE id_lead = ?
    ORDER BY created_at DESC;
    """
    return _run_query_to_df(query, (id_lead,))
```

### Funcoes — Configuracoes (Canais)

```python
def salvar_canal(nome_canal):
    """Insere novo canal. Retorna (bool, str)."""
    query = "INSERT INTO tbl_Canais (nome_canal) VALUES (?);"
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nome_canal,))
            conn.commit()
        return True, f"Canal '{nome_canal}' criado com sucesso!"
    except sqlite3.IntegrityError:
        return False, f"Erro: Canal '{nome_canal}' ja existe."
    except sqlite3.Error as e:
        return False, f"Erro ao salvar canal: {e}"


def atualizar_canal(id_canal, novo_nome):
    """Renomeia um canal. Retorna (bool, str)."""
    query = "UPDATE tbl_Canais SET nome_canal = ? WHERE id_canal = ?;"
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (novo_nome, id_canal))
            conn.commit()
        return True, f"Canal renomeado para '{novo_nome}'."
    except sqlite3.IntegrityError:
        return False, f"Erro: Canal '{novo_nome}' ja existe."
    except sqlite3.Error as e:
        return False, f"Erro ao atualizar canal: {e}"


def deletar_canal(id_canal):
    """
    Deleta canal SOMENTE se nao tiver leads ou campanhas vinculadas.
    Retorna (bool, str).
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            # Verificar leads vinculados
            cursor.execute("SELECT COUNT(*) FROM tbl_Leads WHERE id_canal = ?;", (id_canal,))
            leads_count = cursor.fetchone()[0]
            if leads_count > 0:
                return False, f"Nao eh possivel excluir: {leads_count} lead(s) vinculado(s) a este canal."

            # Verificar campanhas vinculadas
            cursor.execute("SELECT COUNT(*) FROM tbl_Campanhas WHERE id_canal = ?;", (id_canal,))
            campanhas_count = cursor.fetchone()[0]
            if campanhas_count > 0:
                return False, f"Nao eh possivel excluir: {campanhas_count} campanha(s) vinculada(s) a este canal."

            cursor.execute("DELETE FROM tbl_Canais WHERE id_canal = ?;", (id_canal,))
            conn.commit()
        return True, "Canal excluido com sucesso."
    except sqlite3.Error as e:
        return False, f"Erro ao excluir canal: {e}"
```

### Funcoes — Configuracoes (Campanhas)

```python
def salvar_campanha(nome, id_canal, publico_alvo=None, data_inicio=None, data_fim=None):
    """Insere nova campanha vinculada a um canal. Retorna (bool, str)."""
    query = """
    INSERT INTO tbl_Campanhas (nome_campanha, id_canal, publico_alvo, data_inicio, data_fim)
    VALUES (?, ?, ?, ?, ?);
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nome, id_canal, publico_alvo, data_inicio, data_fim))
            conn.commit()
        return True, f"Campanha '{nome}' criada com sucesso!"
    except sqlite3.IntegrityError:
        return False, f"Erro: Campanha '{nome}' ja existe."
    except sqlite3.Error as e:
        return False, f"Erro ao salvar campanha: {e}"


def atualizar_campanha(id_campanha, nome, publico_alvo=None, status="Ativa"):
    """Atualiza dados de uma campanha. Retorna (bool, str)."""
    query = """
    UPDATE tbl_Campanhas
    SET nome_campanha = ?, publico_alvo = ?, status = ?
    WHERE id_campanha = ?;
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nome, publico_alvo, status, id_campanha))
            conn.commit()
        return True, f"Campanha '{nome}' atualizada."
    except sqlite3.IntegrityError:
        return False, f"Erro: Campanha '{nome}' ja existe."
    except sqlite3.Error as e:
        return False, f"Erro ao atualizar campanha: {e}"


def deletar_campanha(id_campanha):
    """
    Deleta campanha SOMENTE se nao tiver leads vinculados.
    Retorna (bool, str).
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM tbl_Leads WHERE id_campanha = ?;", (id_campanha,))
            leads_count = cursor.fetchone()[0]
            if leads_count > 0:
                return False, f"Nao eh possivel excluir: {leads_count} lead(s) vinculado(s) a esta campanha."

            cursor.execute("DELETE FROM tbl_Campanhas WHERE id_campanha = ?;", (id_campanha,))
            conn.commit()
        return True, "Campanha excluida com sucesso."
    except sqlite3.Error as e:
        return False, f"Erro ao excluir campanha: {e}"
```

---

## 3. Deletar Formularios Antigos

Excluir os 3 arquivos de formularios antigos:

```bash
rm pages/FormColdEmail.py
rm pages/FormLinkedin.py
rm pages/FormTrafego.py
```

**Por que:** Esses formularios faziam lancamentos semanais em `tbl_Lancamentos`, que nao existe mais. Serao substituidos por `pages/FormLead.py` na Fase 2.

**Nota:** O `Dashboard.py` vai quebrar apos esta fase porque depende de funcoes que foram removidas do BackEnd. Isso eh esperado — sera reescrito na Fase 4.

---

## Criterios de Aceitacao

1. `python init_db.py` executa sem erros e cria `database.db` com 5 tabelas.
2. Todas as funcoes do BackEnd.py podem ser importadas sem erro: `python -c "import BackEnd"`.
3. Os 3 formularios antigos foram deletados.
4. As constantes `ETAPAS_PIPELINE` e `STATUS_LEAD` estao definidas no BackEnd.
5. `_get_db_connection()` ativa foreign keys (`PRAGMA foreign_keys = ON`).
6. `get_canais_dict()` retorna os 5 canais iniciais.
7. `salvar_lead()` insere um lead E uma observacao do tipo `resumo_empresa` na mesma transacao.
8. `deletar_canal()` impede exclusao se houver leads ou campanhas vinculadas.
9. `deletar_campanha()` impede exclusao se houver leads vinculados.
10. `get_pipeline_por_etapa()` retorna todas as 4 etapas ativas mesmo sem leads (com quantidade 0).

---

## Testes Manuais

### Teste 1 — Banco de dados
```bash
python init_db.py
python -c "
import sqlite3
conn = sqlite3.connect('database.db')
cursor = conn.cursor()
cursor.execute(\"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;\")
tabelas = [row[0] for row in cursor.fetchall()]
print('Tabelas:', tabelas)
assert len(tabelas) == 5, f'Esperava 5 tabelas, encontrei {len(tabelas)}'
print('OK: 5 tabelas criadas')
conn.close()
"
```

### Teste 2 — Importar BackEnd
```bash
python -c "
import BackEnd as bk
print('ETAPAS:', bk.ETAPAS_PIPELINE)
print('STATUS:', bk.STATUS_LEAD)
canais = bk.get_canais_dict()
print('Canais:', canais)
assert len(canais) == 5, f'Esperava 5 canais, encontrei {len(canais)}'
print('OK: BackEnd importa corretamente')
"
```

### Teste 3 — Salvar e buscar lead
```bash
python -c "
import BackEnd as bk
ok, msg = bk.salvar_lead(
    nome='Joao Silva', empresa='TechCorp', email='joao@tech.com',
    telefone='11999999999', origem_canal='LinkedIn', id_canal=3,
    id_campanha=None, etapa_atual='Reuniao Agendada',
    data_entrada='2026-03-09', valor_estimado=50000.0,
    resumo_empresa='Empresa de tecnologia, 50 funcionarios, busca automacao.'
)
print(f'salvar_lead: {ok} - {msg}')
assert ok, 'Falha ao salvar lead'

lead = bk.get_lead_por_id(1)
print(f'Lead encontrado: {lead[\"nome\"]} - {lead[\"empresa\"]}')

obs = bk.get_observacoes_lead(1)
print(f'Observacoes: {len(obs)} registro(s)')
print(f'Tipo: {obs.iloc[0][\"tipo\"]}')
assert obs.iloc[0]['tipo'] == 'resumo_empresa'
print('OK: Lead + observacao criados corretamente')
"
```

### Teste 4 — KPIs e pipeline
```bash
python -c "
import BackEnd as bk
kpis = bk.get_kpis_crm()
print('KPIs:', kpis)
assert kpis['total'] >= 1
assert kpis['ativos'] >= 1

pipeline = bk.get_pipeline_por_etapa()
print('Pipeline:')
print(pipeline.to_string())
assert len(pipeline) == 4, 'Pipeline deve ter 4 etapas ativas'
print('OK: KPIs e Pipeline funcionando')
"
```

### Teste 5 — Protecao de exclusao
```bash
python -c "
import BackEnd as bk
# Tentar deletar canal com lead vinculado
ok, msg = bk.deletar_canal(3)  # LinkedIn (tem lead vinculado)
print(f'deletar_canal com lead: {ok} - {msg}')
assert not ok, 'Deveria falhar ao deletar canal com leads'
print('OK: Protecao de exclusao funcionando')
"
```

---

## Ao Terminar Esta Fase

- O banco de dados esta pronto com o schema CRM.
- O BackEnd tem todas as funcoes necessarias para as proximas fases.
- Os formularios antigos foram removidos.
- O Dashboard.py vai estar quebrado — isso eh esperado e sera resolvido na Fase 4.
- Proximo passo: **Fase 2 — Entrada de Dados (FormLead + Configuracoes)**.
