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
    tipo_canal    TEXT    DEFAULT 'meta_ads',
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

CREATE_METRICAS_DIARIAS = """
CREATE TABLE IF NOT EXISTS tbl_Metricas_Diarias (
    id_metrica       INTEGER PRIMARY KEY AUTOINCREMENT,
    id_campanha      INTEGER NOT NULL REFERENCES tbl_Campanhas(id_campanha),
    data_referencia  DATE    NOT NULL,

    custo            REAL    NOT NULL DEFAULT 0,

    impressoes       INTEGER DEFAULT 0,
    cliques          INTEGER DEFAULT 0,

    alcance          INTEGER DEFAULT 0,
    cliques_link     INTEGER DEFAULT 0,
    leads_form       INTEGER DEFAULT 0,

    conversoes       INTEGER DEFAULT 0,
    impression_share REAL    DEFAULT 0,

    aberturas_form   INTEGER DEFAULT 0,
    conclusoes_form  INTEGER DEFAULT 0,
    acoes_sociais    INTEGER DEFAULT 0,

    inmail_envios    INTEGER DEFAULT 0,
    inmail_aberturas INTEGER DEFAULT 0,
    inmail_cliques   INTEGER DEFAULT 0,

    email_enviados           INTEGER DEFAULT 0,
    email_entregues          INTEGER DEFAULT 0,
    email_abertos            INTEGER DEFAULT 0,
    email_respostas          INTEGER DEFAULT 0,
    email_respostas_positivas INTEGER DEFAULT 0,
    email_bounces            INTEGER DEFAULT 0,

    observacao       TEXT,
    created_at       TIMESTAMP DEFAULT (datetime('now')),
    UNIQUE(id_campanha, data_referencia)
);
"""

CANAIS_INICIAIS = [
    ('Meta Ads',),
    ('Google Ads',),
    ('LinkedIn',),
    ('LinkedIn InMail',),
    ('Cold Email',),
    ('Organico',),
]


def inicializar_banco():
    """
    Cria o banco de dados com o schema CRM de 6 tabelas.
    Usa CREATE TABLE IF NOT EXISTS — seguro para rodar em banco existente.
    """
    if os.path.exists(DB_FILE):
        print(f"Banco '{DB_FILE}' ja existe. Criando tabelas faltantes (se houver).")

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

        cursor.execute(CREATE_METRICAS_DIARIAS)
        print("tbl_Metricas_Diarias criada.")

        # Inserir canais iniciais (ignorar duplicatas)
        cursor.executemany(
            "INSERT OR IGNORE INTO tbl_Canais (nome_canal) VALUES (?);",
            CANAIS_INICIAIS
        )
        print(f"Canais iniciais verificados ({len(CANAIS_INICIAIS)}).")

        conn.commit()
        print(f"\nBanco '{DB_FILE}' inicializado com sucesso. 6 tabelas criadas.")

    except Exception as e:
        print(f"Erro ao inicializar banco: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    inicializar_banco()
