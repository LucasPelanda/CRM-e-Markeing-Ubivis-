"""
Migração do banco de dados — Marketing B2B por plataforma.

Atualiza tbl_Metricas_Diarias de schema genérico para schema
com colunas específicas por plataforma (Meta Ads, Google Ads,
LinkedIn Ads, LinkedIn InMail, Cold Email).

Preserva todos os dados existentes.
Uso: python migrar_db.py
"""

import sqlite3
import sys

DB_FILE = "database.db"

NEW_METRICAS = """
CREATE TABLE tbl_Metricas_Diarias_new (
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

COPY_DATA = """
INSERT INTO tbl_Metricas_Diarias_new (
    id_metrica, id_campanha, data_referencia, custo,
    impressoes, cliques,
    email_enviados, email_abertos, email_respostas,
    observacao, created_at
)
SELECT
    id_metrica, id_campanha, data_referencia, custo,
    impressoes, cliques,
    emails_enviados, emails_abertos, emails_respondidos,
    observacao, created_at
FROM tbl_Metricas_Diarias;
"""


def migrar():
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("PRAGMA foreign_keys = OFF;")
        cursor = conn.cursor()

        # Verificar se a migração já foi feita
        cursor.execute("PRAGMA table_info(tbl_Metricas_Diarias)")
        colunas = {row[1] for row in cursor.fetchall()}
        if "alcance" in colunas:
            print("Banco ja esta no schema novo. Nada a fazer.")
            return

        print("Iniciando migracao...")

        # 1. Criar tabela nova
        cursor.execute(NEW_METRICAS)
        print("  tbl_Metricas_Diarias_new criada.")

        # 2. Copiar dados existentes
        cursor.execute(COPY_DATA)
        rows = cursor.rowcount
        print(f"  {rows} registro(s) copiado(s).")

        # 3. Remover tabela antiga e renomear
        cursor.execute("DROP TABLE tbl_Metricas_Diarias;")
        cursor.execute("ALTER TABLE tbl_Metricas_Diarias_new RENAME TO tbl_Metricas_Diarias;")
        print("  Tabela renomeada.")

        # 4. Migrar tipo_canal: 'ads' → 'meta_ads'
        cursor.execute("UPDATE tbl_Campanhas SET tipo_canal = 'meta_ads' WHERE tipo_canal = 'ads';")
        updated = cursor.rowcount
        print(f"  {updated} campanha(s) migrada(s) de 'ads' para 'meta_ads'.")

        # 5. Adicionar canal LinkedIn InMail
        cursor.execute("INSERT OR IGNORE INTO tbl_Canais (nome_canal) VALUES ('LinkedIn InMail');")
        if cursor.rowcount > 0:
            print("  Canal 'LinkedIn InMail' adicionado.")

        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON;")
        print("\nMigracao concluida com sucesso!")

    except Exception as e:
        print(f"ERRO na migracao: {e}")
        if conn:
            conn.rollback()
        sys.exit(1)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    migrar()
