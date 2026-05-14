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

PLATFORM_FIELDS = {
    "meta_ads":        ["custo", "impressoes", "alcance", "cliques", "cliques_link", "leads_form"],
    "google_ads":      ["custo", "impressoes", "cliques", "conversoes", "impression_share"],
    "linkedin_ads":    ["custo", "impressoes", "cliques", "leads_form", "aberturas_form", "conclusoes_form", "acoes_sociais"],
    "linkedin_inmail": ["custo", "inmail_envios", "inmail_aberturas", "inmail_cliques"],
    "cold_email":      ["custo", "email_enviados", "email_entregues", "email_abertos", "email_respostas", "email_respostas_positivas", "email_bounces"],
}

PLATFORM_LABELS = {
    "meta_ads": "Meta Ads (Facebook/Instagram)",
    "google_ads": "Google Ads",
    "linkedin_ads": "LinkedIn Ads",
    "linkedin_inmail": "LinkedIn InMail",
    "cold_email": "Cold Email",
}


def calcular_taxa(numerador, denominador, multiplicador=100):
    return (numerador / denominador * multiplicador) if denominador > 0 else 0


# --- HELPERS ---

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


# --- DROPDOWNS ---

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
           c.tipo_canal, c.data_inicio, c.data_fim
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    ORDER BY c.nome_campanha;
    """
    return _run_query_to_df(query)


# --- LEADS (ESCRITA) ---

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


# --- LEADS (LEITURA) ---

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
    Inclui TODAS as etapas ativas, mesmo com zero leads.
    """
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


# --- OBSERVACOES ---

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


# --- CONFIGURACOES (CANAIS) ---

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


# --- CONFIGURACOES (CAMPANHAS) ---

def salvar_campanha(nome, id_canal, publico_alvo=None, data_inicio=None,
                    data_fim=None, tipo_canal="meta_ads"):
    """Insere nova campanha vinculada a um canal. Retorna (bool, str)."""
    query = """
    INSERT INTO tbl_Campanhas (nome_campanha, id_canal, publico_alvo, data_inicio, data_fim, tipo_canal)
    VALUES (?, ?, ?, ?, ?, ?);
    """
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (nome, id_canal, publico_alvo, data_inicio, data_fim, tipo_canal))
            conn.commit()
        return True, f"Campanha '{nome}' criada com sucesso!"
    except sqlite3.IntegrityError:
        return False, f"Erro: Campanha '{nome}' ja existe."
    except sqlite3.Error as e:
        return False, f"Erro ao salvar campanha: {e}"


def atualizar_campanha(id_campanha, nome, publico_alvo=None, status="Ativa",
                       tipo_canal=None):
    """Atualiza dados de uma campanha. Retorna (bool, str)."""
    if tipo_canal:
        query = """
        UPDATE tbl_Campanhas
        SET nome_campanha = ?, publico_alvo = ?, status = ?, tipo_canal = ?
        WHERE id_campanha = ?;
        """
        params = (nome, publico_alvo, status, tipo_canal, id_campanha)
    else:
        query = """
        UPDATE tbl_Campanhas
        SET nome_campanha = ?, publico_alvo = ?, status = ?
        WHERE id_campanha = ?;
        """
        params = (nome, publico_alvo, status, id_campanha)
    try:
        with _get_db_connection() as conn:
            conn.execute(query, params)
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


# --- METRICAS DIARIAS (ESCRITA) ---

def salvar_metrica_diaria(id_campanha, data_referencia, tipo_canal, valores, observacao=None):
    """Insere ou atualiza metrica diaria para campanha+dia. Retorna (bool, str)."""
    campos = PLATFORM_FIELDS.get(tipo_canal, [])
    if not campos:
        return False, f"Tipo de canal desconhecido: {tipo_canal}"

    all_cols = ["id_campanha", "data_referencia"] + campos + ["observacao"]
    placeholders = ", ".join(["?"] * len(all_cols))
    col_names = ", ".join(all_cols)
    update_set = ", ".join(f"{c} = excluded.{c}" for c in campos + ["observacao"])

    query = f"""
    INSERT INTO tbl_Metricas_Diarias ({col_names})
    VALUES ({placeholders})
    ON CONFLICT(id_campanha, data_referencia) DO UPDATE SET {update_set};
    """
    params = [id_campanha, data_referencia] + [valores.get(c, 0) for c in campos] + [observacao]
    try:
        with _get_db_connection() as conn:
            conn.execute(query, params)
            conn.commit()
        return True, "Metricas salvas com sucesso!"
    except sqlite3.Error as e:
        return False, f"Erro ao salvar metricas: {e}"


def get_metrica_diaria(id_campanha, data_referencia):
    """Retorna dict com metricas do dia para pre-popular formulario, ou None."""
    query = """
    SELECT * FROM tbl_Metricas_Diarias
    WHERE id_campanha = ? AND data_referencia = ?;
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (id_campanha, data_referencia))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    except sqlite3.Error:
        return None


def get_metricas_periodo(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com metricas diarias no periodo, com JOIN em Campanhas e Canais."""
    query = """
    SELECT m.*, c.nome_campanha, c.tipo_canal, ca.nome_canal
    FROM tbl_Metricas_Diarias m
    JOIN tbl_Campanhas c ON m.id_campanha = c.id_campanha
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    WHERE m.data_referencia BETWEEN ? AND ?
    """
    params = [data_inicio, data_fim]
    if id_campanha:
        query += " AND m.id_campanha = ?"
        params.append(id_campanha)
    query += " ORDER BY m.data_referencia DESC, c.nome_campanha;"
    return _run_query_to_df(query, tuple(params))


def deletar_metrica_diaria(id_metrica):
    """Deleta registro de metrica diaria. Retorna (bool, str)."""
    query = "DELETE FROM tbl_Metricas_Diarias WHERE id_metrica = ?;"
    try:
        with _get_db_connection() as conn:
            conn.execute(query, (id_metrica,))
            conn.commit()
        return True, "Metrica excluida com sucesso."
    except sqlite3.Error as e:
        return False, f"Erro ao excluir metrica: {e}"


def get_campanhas_com_relatorio(data_referencia):
    """Retorna set de id_campanha que ja tem relatorio no dia."""
    query = """
    SELECT id_campanha FROM tbl_Metricas_Diarias
    WHERE data_referencia = ?;
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (data_referencia,))
            return {row[0] for row in cursor.fetchall()}
    except sqlite3.Error:
        return set()


# --- ANALYTICS MARKETING ---

def get_reunioes_por_campanha(data_inicio, data_fim, id_campanha=None):
    """
    PRIORIDADE #1 DO CEO.
    Retorna DataFrame: campanha, canal, reunioes_agendadas, custo_total, custo_por_reuniao.
    """
    query = """
    SELECT
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        COUNT(l.id_lead) AS reunioes,
        COALESCE(mc.custo_total, 0) AS custo_total
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN tbl_Leads l ON l.id_campanha = c.id_campanha
        AND l.data_entrada BETWEEN ? AND ?
    LEFT JOIN (
        SELECT id_campanha, SUM(custo) AS custo_total
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?
        GROUP BY id_campanha
    ) mc ON mc.id_campanha = c.id_campanha
    WHERE c.status = 'Ativa'
    """
    params = [data_inicio, data_fim, data_inicio, data_fim]
    if id_campanha:
        query += " AND c.id_campanha = ?"
        params.append(id_campanha)
    query += """
    GROUP BY c.id_campanha
    HAVING reunioes > 0 OR custo_total > 0
    ORDER BY reunioes DESC;
    """
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["custo_por_reuniao"] = df.apply(
            lambda r: r["custo_total"] / r["reunioes"] if r["reunioes"] > 0 else None, axis=1
        )
    return df


def get_funil_campanha(id_campanha, data_inicio, data_fim):
    """
    Retorna dict com funil completo de uma campanha.
    Inclui todas as colunas de metricas (plataforma-especificas) + pipeline.
    """
    query_topo = """
    SELECT
        COALESCE(SUM(custo), 0) AS custo_total,
        COALESCE(SUM(impressoes), 0) AS impressoes,
        COALESCE(SUM(cliques), 0) AS cliques,
        COALESCE(SUM(alcance), 0) AS alcance,
        COALESCE(SUM(cliques_link), 0) AS cliques_link,
        COALESCE(SUM(leads_form), 0) AS leads_form,
        COALESCE(SUM(conversoes), 0) AS conversoes,
        COALESCE(AVG(impression_share), 0) AS impression_share,
        COALESCE(SUM(aberturas_form), 0) AS aberturas_form,
        COALESCE(SUM(conclusoes_form), 0) AS conclusoes_form,
        COALESCE(SUM(acoes_sociais), 0) AS acoes_sociais,
        COALESCE(SUM(inmail_envios), 0) AS inmail_envios,
        COALESCE(SUM(inmail_aberturas), 0) AS inmail_aberturas,
        COALESCE(SUM(inmail_cliques), 0) AS inmail_cliques,
        COALESCE(SUM(email_enviados), 0) AS email_enviados,
        COALESCE(SUM(email_entregues), 0) AS email_entregues,
        COALESCE(SUM(email_abertos), 0) AS email_abertos,
        COALESCE(SUM(email_respostas), 0) AS email_respostas,
        COALESCE(SUM(email_respostas_positivas), 0) AS email_respostas_positivas,
        COALESCE(SUM(email_bounces), 0) AS email_bounces
    FROM tbl_Metricas_Diarias
    WHERE id_campanha = ? AND data_referencia BETWEEN ? AND ?;
    """
    query_pipeline = """
    SELECT
        COUNT(*) AS leads_total,
        COALESCE(SUM(CASE WHEN etapa_atual = 'Reuniao Agendada' THEN 1 ELSE 0 END), 0) AS reuniao_agendada,
        COALESCE(SUM(CASE WHEN etapa_atual = 'Reuniao Tecnica/Validacao' THEN 1 ELSE 0 END), 0) AS reuniao_tecnica,
        COALESCE(SUM(CASE WHEN etapa_atual = 'Proposta Enviada' THEN 1 ELSE 0 END), 0) AS proposta,
        COALESCE(SUM(CASE WHEN etapa_atual = 'Negociacao' THEN 1 ELSE 0 END), 0) AS negociacao,
        COALESCE(SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END), 0) AS fechados,
        COALESCE(SUM(CASE WHEN status = 'Perdido' THEN 1 ELSE 0 END), 0) AS perdidos,
        COALESCE(SUM(CASE WHEN status = 'Fechado' THEN valor_estimado ELSE 0 END), 0) AS receita
    FROM tbl_Leads
    WHERE id_campanha = ? AND data_entrada BETWEEN ? AND ?;
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_topo, (id_campanha, data_inicio, data_fim))
            topo = dict(cursor.fetchone())
            cursor.execute(query_pipeline, (id_campanha, data_inicio, data_fim))
            pipeline = dict(cursor.fetchone())
            return {**topo, **pipeline}
    except sqlite3.Error:
        return {}


def get_funil_por_campanha(data_inicio, data_fim):
    """Retorna DataFrame com funil de TODAS as campanhas ativas para comparacao."""
    query = """
    SELECT
        c.id_campanha,
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        c.tipo_canal,
        COALESCE(m.impressoes, 0) AS impressoes,
        COALESCE(m.cliques, 0) AS cliques,
        COALESCE(m.custo_total, 0) AS custo_total,
        COALESCE(l.leads_total, 0) AS leads,
        COALESCE(l.fechados, 0) AS fechados,
        COALESCE(l.perdidos, 0) AS perdidos,
        COALESCE(l.receita, 0) AS receita
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN (
        SELECT id_campanha,
               SUM(impressoes) AS impressoes,
               SUM(cliques) AS cliques,
               SUM(custo) AS custo_total
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?
        GROUP BY id_campanha
    ) m ON m.id_campanha = c.id_campanha
    LEFT JOIN (
        SELECT id_campanha,
               COUNT(*) AS leads_total,
               SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados,
               SUM(CASE WHEN status = 'Perdido' THEN 1 ELSE 0 END) AS perdidos,
               COALESCE(SUM(CASE WHEN status = 'Fechado' THEN valor_estimado ELSE 0 END), 0) AS receita
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?
        GROUP BY id_campanha
    ) l ON l.id_campanha = c.id_campanha
    WHERE c.status = 'Ativa'
    ORDER BY leads DESC;
    """
    return _run_query_to_df(query, (data_inicio, data_fim, data_inicio, data_fim))


def get_ciclo_vida_leads_por_campanha(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com distribuicao de leads por etapa para cada campanha."""
    filtro_camp = " AND l.id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        l.etapa_atual AS etapa,
        COUNT(*) AS quantidade
    FROM tbl_Leads l
    JOIN tbl_Campanhas c ON l.id_campanha = c.id_campanha
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    WHERE l.data_entrada BETWEEN ? AND ?{filtro_camp}
    GROUP BY c.id_campanha, l.etapa_atual
    ORDER BY c.nome_campanha, l.etapa_atual;
    """
    params = [data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    return _run_query_to_df(query, tuple(params))


def get_tempo_fechamento_por_canal():
    """Retorna DataFrame com tempo medio de fechamento por canal em dias."""
    query = """
    SELECT
        origem_canal AS canal,
        ROUND(AVG(julianday(data_atualizacao) - julianday(data_entrada)), 1) AS dias_medio,
        ROUND(MIN(julianday(data_atualizacao) - julianday(data_entrada)), 1) AS dias_min,
        ROUND(MAX(julianday(data_atualizacao) - julianday(data_entrada)), 1) AS dias_max,
        COUNT(*) AS fechados
    FROM tbl_Leads
    WHERE status = 'Fechado' AND data_atualizacao IS NOT NULL
    GROUP BY origem_canal
    ORDER BY dias_medio;
    """
    return _run_query_to_df(query)


def get_tempo_fechamento_por_campanha():
    """Retorna DataFrame com tempo medio de fechamento por campanha em dias."""
    query = """
    SELECT
        COALESCE(c.nome_campanha, 'Sem Campanha') AS campanha,
        ca.nome_canal AS canal,
        ROUND(AVG(julianday(l.data_atualizacao) - julianday(l.data_entrada)), 1) AS dias_medio,
        COUNT(*) AS fechados
    FROM tbl_Leads l
    LEFT JOIN tbl_Campanhas c ON l.id_campanha = c.id_campanha
    LEFT JOIN tbl_Canais ca ON l.id_canal = ca.id_canal
    WHERE l.status = 'Fechado' AND l.data_atualizacao IS NOT NULL
    GROUP BY l.id_campanha
    ORDER BY dias_medio;
    """
    return _run_query_to_df(query)


def get_valor_fechado_por_canal():
    """Retorna DataFrame com receita de deals fechados por canal."""
    query = """
    SELECT
        origem_canal AS canal,
        COUNT(*) AS fechados,
        COALESCE(SUM(valor_estimado), 0) AS valor_total
    FROM tbl_Leads
    WHERE status = 'Fechado'
    GROUP BY origem_canal
    ORDER BY valor_total DESC;
    """
    return _run_query_to_df(query)


# --- ANALYTICS MARKETING (FINANCEIRAS) ---

def get_cpl_por_campanha(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com CPL por campanha no periodo."""
    filtro_camp = " AND c.id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        COALESCE(m.custo_total, 0) AS custo,
        COALESCE(l.leads_total, 0) AS leads
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN (
        SELECT id_campanha, SUM(custo) AS custo_total
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?
        GROUP BY id_campanha
    ) m ON m.id_campanha = c.id_campanha
    LEFT JOIN (
        SELECT id_campanha, COUNT(*) AS leads_total
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?
        GROUP BY id_campanha
    ) l ON l.id_campanha = c.id_campanha
    WHERE c.status = 'Ativa' AND (COALESCE(m.custo_total, 0) > 0 OR COALESCE(l.leads_total, 0) > 0){filtro_camp}
    ORDER BY custo DESC;
    """
    params = [data_inicio, data_fim, data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["cpl"] = df.apply(
            lambda r: r["custo"] / r["leads"] if r["leads"] > 0 else None, axis=1
        )
    return df


def get_cac_por_campanha(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com CAC por campanha no periodo."""
    filtro_camp = " AND c.id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        COALESCE(m.custo_total, 0) AS custo,
        COALESCE(l.fechados, 0) AS clientes
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN (
        SELECT id_campanha, SUM(custo) AS custo_total
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?
        GROUP BY id_campanha
    ) m ON m.id_campanha = c.id_campanha
    LEFT JOIN (
        SELECT id_campanha,
               SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?
        GROUP BY id_campanha
    ) l ON l.id_campanha = c.id_campanha
    WHERE c.status = 'Ativa' AND (COALESCE(m.custo_total, 0) > 0 OR COALESCE(l.fechados, 0) > 0){filtro_camp}
    ORDER BY custo DESC;
    """
    params = [data_inicio, data_fim, data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["cac"] = df.apply(
            lambda r: r["custo"] / r["clientes"] if r["clientes"] > 0 else None, axis=1
        )
    return df


def get_roi_por_campanha(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com ROI por campanha no periodo."""
    filtro_camp = " AND c.id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        c.nome_campanha AS campanha,
        ca.nome_canal AS canal,
        COALESCE(m.custo_total, 0) AS investimento,
        COALESCE(l.receita, 0) AS receita
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN (
        SELECT id_campanha, SUM(custo) AS custo_total
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?
        GROUP BY id_campanha
    ) m ON m.id_campanha = c.id_campanha
    LEFT JOIN (
        SELECT id_campanha,
               COALESCE(SUM(CASE WHEN status = 'Fechado' THEN valor_estimado ELSE 0 END), 0) AS receita
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?
        GROUP BY id_campanha
    ) l ON l.id_campanha = c.id_campanha
    WHERE c.status = 'Ativa' AND COALESCE(m.custo_total, 0) > 0{filtro_camp}
    ORDER BY receita DESC;
    """
    params = [data_inicio, data_fim, data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["roi"] = df.apply(
            lambda r: ((r["receita"] - r["investimento"]) / r["investimento"] * 100)
            if r["investimento"] > 0 else None, axis=1
        )
    return df


def get_kpis_marketing(data_inicio, data_fim, id_campanha=None):
    """Retorna dict com KPIs agregados de marketing no periodo."""
    filtro_m = " AND id_campanha = ?" if id_campanha else ""
    filtro_l = " AND id_campanha = ?" if id_campanha else " AND id_campanha IS NOT NULL"
    query_metricas = f"""
    SELECT
        COALESCE(SUM(impressoes), 0) AS impressoes_total,
        COALESCE(SUM(cliques), 0) AS cliques_total,
        COALESCE(SUM(custo), 0) AS investimento_total
    FROM tbl_Metricas_Diarias
    WHERE data_referencia BETWEEN ? AND ?{filtro_m};
    """
    query_leads = f"""
    SELECT
        COUNT(*) AS leads_total,
        SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados_total,
        COALESCE(SUM(CASE WHEN status = 'Fechado' THEN valor_estimado ELSE 0 END), 0) AS receita_total
    FROM tbl_Leads
    WHERE data_entrada BETWEEN ? AND ?{filtro_l};
    """
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            params_m = (data_inicio, data_fim, id_campanha) if id_campanha else (data_inicio, data_fim)
            cursor.execute(query_metricas, params_m)
            metricas = dict(cursor.fetchone())
            params_l = (data_inicio, data_fim, id_campanha) if id_campanha else (data_inicio, data_fim)
            cursor.execute(query_leads, params_l)
            leads = dict(cursor.fetchone())

            impressoes = metricas["impressoes_total"] or 0
            cliques = metricas["cliques_total"] or 0
            investimento = metricas["investimento_total"] or 0
            leads_total = leads["leads_total"] or 0
            fechados = leads["fechados_total"] or 0
            receita = leads["receita_total"] or 0

            return {
                "investimento_total": investimento,
                "impressoes_total": impressoes,
                "cliques_total": cliques,
                "ctr": calcular_taxa(cliques, impressoes),
                "leads_total": leads_total,
                "fechados_total": fechados,
                "receita_total": receita,
                "cpl": calcular_taxa(investimento, leads_total, 1),
                "cac": calcular_taxa(investimento, fechados, 1),
                "custo_por_reuniao": calcular_taxa(investimento, leads_total, 1),
                "roi": calcular_taxa(receita - investimento, investimento) if investimento > 0 else 0,
            }
    except sqlite3.Error:
        return {
            "investimento_total": 0, "impressoes_total": 0, "cliques_total": 0,
            "ctr": 0, "leads_total": 0, "fechados_total": 0,
            "receita_total": 0, "cpl": 0, "cac": 0, "custo_por_reuniao": 0, "roi": 0,
        }


def get_metricas_por_canal(data_inicio, data_fim, id_campanha=None):
    """Agrega metricas de todas as campanhas por canal."""
    filtro_m = " AND m.id_campanha = ?" if id_campanha else ""
    filtro_l = " AND id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        ca.nome_canal AS canal,
        SUM(m.impressoes) AS impressoes,
        SUM(m.cliques) AS cliques,
        SUM(m.custo) AS custo_total,
        COALESCE(l.leads_total, 0) AS leads,
        COALESCE(l.fechados, 0) AS fechados
    FROM tbl_Metricas_Diarias m
    JOIN tbl_Campanhas c ON m.id_campanha = c.id_campanha
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    LEFT JOIN (
        SELECT id_canal,
               COUNT(*) AS leads_total,
               SUM(CASE WHEN status = 'Fechado' THEN 1 ELSE 0 END) AS fechados
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?{filtro_l}
        GROUP BY id_canal
    ) l ON l.id_canal = ca.id_canal
    WHERE m.data_referencia BETWEEN ? AND ?{filtro_m}
    GROUP BY ca.id_canal
    ORDER BY custo_total DESC;
    """
    params = [data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    params.extend([data_inicio, data_fim])
    if id_campanha:
        params.append(id_campanha)
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["cpl"] = df.apply(
            lambda r: r["custo_total"] / r["leads"] if r["leads"] > 0 else None, axis=1
        )
        df["ctr"] = df.apply(
            lambda r: r["cliques"] / r["impressoes"] * 100 if r["impressoes"] > 0 else None, axis=1
        )
    return df


METRICAS_TENDENCIA_VALIDAS = {
    "impressoes", "cliques", "custo", "alcance", "cliques_link", "leads_form",
    "conversoes", "aberturas_form", "conclusoes_form", "acoes_sociais",
    "inmail_envios", "inmail_aberturas", "inmail_cliques",
    "email_enviados", "email_entregues", "email_abertos", "email_respostas",
    "email_respostas_positivas", "email_bounces",
}


def get_tendencia_diaria(data_inicio, data_fim, metrica="leads", id_campanha=None):
    """Retorna DataFrame com serie temporal diaria para grafico de linha."""
    params = [data_inicio, data_fim]
    filtro_camp_leads = " AND id_campanha = ?" if id_campanha else " AND id_campanha IS NOT NULL"
    filtro_camp_metricas = " AND id_campanha = ?" if id_campanha else ""
    if id_campanha:
        params.append(id_campanha)

    if metrica == "leads":
        query = f"""
        SELECT data_entrada AS dia, COUNT(*) AS valor
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?{filtro_camp_leads}
        GROUP BY data_entrada ORDER BY dia;
        """
    elif metrica in METRICAS_TENDENCIA_VALIDAS:
        query = f"""
        SELECT data_referencia AS dia, SUM({metrica}) AS valor
        FROM tbl_Metricas_Diarias
        WHERE data_referencia BETWEEN ? AND ?{filtro_camp_metricas}
        GROUP BY data_referencia ORDER BY dia;
        """
    else:
        return pd.DataFrame(columns=["dia", "valor"])
    return _run_query_to_df(query, tuple(params))


def get_metricas_cold_email(data_inicio, data_fim, id_campanha=None):
    """Retorna DataFrame com metricas especificas de campanhas cold email."""
    filtro_camp = " AND c.id_campanha = ?" if id_campanha else ""
    query = f"""
    SELECT
        c.nome_campanha AS campanha,
        SUM(m.email_enviados) AS enviados,
        SUM(m.email_entregues) AS entregues,
        SUM(m.email_abertos) AS abertos,
        SUM(m.email_respostas) AS respostas,
        SUM(m.email_respostas_positivas) AS respostas_positivas,
        SUM(m.email_bounces) AS bounces,
        SUM(m.custo) AS custo,
        COALESCE(l.leads_total, 0) AS leads
    FROM tbl_Metricas_Diarias m
    JOIN tbl_Campanhas c ON m.id_campanha = c.id_campanha
    LEFT JOIN (
        SELECT id_campanha, COUNT(*) AS leads_total
        FROM tbl_Leads
        WHERE data_entrada BETWEEN ? AND ?
        GROUP BY id_campanha
    ) l ON l.id_campanha = c.id_campanha
    WHERE c.tipo_canal = 'cold_email'
      AND m.data_referencia BETWEEN ? AND ?{filtro_camp}
    GROUP BY c.id_campanha
    ORDER BY enviados DESC;
    """
    params = [data_inicio, data_fim, data_inicio, data_fim]
    if id_campanha:
        params.append(id_campanha)
    df = _run_query_to_df(query, tuple(params))
    if not df.empty:
        df["taxa_abertura"] = df.apply(
            lambda r: calcular_taxa(r["abertos"], r["entregues"]), axis=1
        ).round(1)
        df["taxa_resposta"] = df.apply(
            lambda r: calcular_taxa(r["respostas"], r["entregues"]), axis=1
        ).round(1)
        df["taxa_bounce"] = df.apply(
            lambda r: calcular_taxa(r["bounces"], r["enviados"]), axis=1
        ).round(1)
    return df


def get_campanhas_ativas_com_tipo():
    """Retorna DataFrame de campanhas ativas com tipo_canal e nome do canal."""
    query = """
    SELECT c.id_campanha, c.nome_campanha, c.tipo_canal, ca.nome_canal, ca.id_canal
    FROM tbl_Campanhas c
    JOIN tbl_Canais ca ON c.id_canal = ca.id_canal
    WHERE c.status = 'Ativa'
    ORDER BY c.nome_campanha;
    """
    return _run_query_to_df(query)


def tem_metricas_diarias():
    """Retorna True se existe pelo menos um registro em tbl_Metricas_Diarias."""
    query = "SELECT COUNT(*) AS total FROM tbl_Metricas_Diarias;"
    try:
        with _get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            row = cursor.fetchone()
            return (row[0] or 0) > 0
    except sqlite3.Error:
        return False
