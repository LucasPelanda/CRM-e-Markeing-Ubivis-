import streamlit as st
import plotly.express as px
from datetime import date
import BackEnd as bk

st.set_page_config(
    page_title="Visao CEO — Ubivis",
    layout="wide"
)


# --- Helper de formatacao brasileira ---
def fmt_brl(valor):
    """R$ X.XXX,XX"""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(valor):
    """X,X%"""
    return f"{valor:.1f}%".replace(".", ",")


st.title("Visao CEO — Pipeline Ubivis")
st.caption("Visao executiva do pipeline comercial. Dados atualizados em tempo real.")
st.markdown("---")


# ============================================================
# SECAO 1: HEADER — 4 KPIs Principais
# ============================================================

kpis = bk.get_kpis_crm()

# Taxa de conversao (0.0% se vazio — constitution.md regra 4.3)
taxa_conversao = 0.0
if kpis["total"] > 0:
    taxa_conversao = (kpis["fechados"] / kpis["total"]) * 100

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total de Leads", kpis["total"])
with col2:
    st.metric("Pipeline Ativo", fmt_brl(kpis["valor_pipeline"]))
with col3:
    st.metric("Deals Fechados", kpis["fechados"])
with col4:
    st.metric("Taxa de Conversao", fmt_pct(taxa_conversao))

st.markdown("---")


# ============================================================
# SECAO 2: CANAIS — Grafico + Tabela de Conversao
# ============================================================

st.subheader("Performance por Canal")

col_grafico, col_tabela = st.columns(2)

# --- Grafico: distribuicao de leads por canal ---
with col_grafico:
    df_canais = bk.get_leads_por_canal()

    if not df_canais.empty:
        fig_canais = px.pie(
            df_canais,
            values="quantidade",
            names="canal",
            title="Distribuicao de Leads por Canal",
            hole=0.4
        )
        fig_canais.update_traces(textinfo="label+value+percent")
        st.plotly_chart(fig_canais, use_container_width=True)
    else:
        st.info("Nenhum lead cadastrado.")

# --- Tabela: conversao por canal ---
with col_tabela:
    df_conversao = bk.get_conversao_por_canal()

    if not df_conversao.empty:
        st.markdown("**Conversao por Canal**")
        df_conv_display = df_conversao.copy()
        df_conv_display.columns = ["Canal", "Total Leads", "Fechados", "Taxa (%)"]

        st.dataframe(
            df_conv_display.style.format({
                "Taxa (%)": "{:.1f}%"
            }),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("Nenhum dado de conversao disponivel.")

st.markdown("---")


# ============================================================
# SECAO 3: FUNIL POR ETAPA
# ============================================================

st.subheader("Funil do Pipeline")

df_pipeline = bk.get_pipeline_por_etapa()

if not df_pipeline.empty:
    fig_funil = px.funnel(
        df_pipeline,
        x="quantidade",
        y="etapa",
        title="Leads Ativos por Etapa do Pipeline"
    )
    fig_funil.update_layout(
        yaxis_title="",
        xaxis_title="Quantidade de Leads"
    )
    st.plotly_chart(fig_funil, use_container_width=True)
else:
    st.info("Nenhum lead ativo no pipeline.")

st.markdown("---")


# ============================================================
# SECAO 4: TABELA DE LEADS ATIVOS
# (sem email, telefone, observacoes — constitution.md regra 2.5)
# ============================================================

st.subheader("Leads Ativos no Pipeline")

df_leads_ativos = bk.get_todos_leads(status_filtro="Ativo")

if not df_leads_ativos.empty:
    st.caption(f"{len(df_leads_ativos)} lead(s) ativo(s) no pipeline")

    # Selecionar apenas colunas de negocio (SEM email, telefone, observacoes)
    colunas_ceo = ["empresa", "nome", "origem_canal", "etapa_atual", "valor_estimado", "data_entrada"]
    df_ceo = df_leads_ativos[colunas_ceo].copy()

    # Formatar valor para padrao brasileiro
    df_ceo["valor_estimado"] = df_ceo["valor_estimado"].apply(
        lambda v: f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )

    # Renomear colunas para exibicao
    df_ceo.columns = ["Empresa", "Contato", "Canal", "Etapa", "Valor Estimado", "Data Entrada"]

    st.dataframe(
        df_ceo,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Nenhum lead ativo no pipeline no momento.")


# ============================================================
# SECAO 5: EFICIENCIA DE AQUISICAO (condicional)
# ============================================================

if bk.tem_metricas_diarias():
    data_inicio_mes = date.today().replace(day=1).isoformat()
    data_fim_mes = date.today().isoformat()
    kpis_mkt = bk.get_kpis_marketing(data_inicio_mes, data_fim_mes)

    if kpis_mkt["investimento_total"] > 0:
        st.markdown("---")
        st.subheader("Eficiencia de Aquisicao (Mes Atual)")
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric("Investimento", fmt_brl(kpis_mkt["investimento_total"]))
        with col_m2:
            st.metric("CPL", fmt_brl(kpis_mkt["cpl"]) if kpis_mkt["cpl"] > 0 else "-")
        with col_m3:
            st.metric("Custo/Reuniao", fmt_brl(kpis_mkt["custo_por_reuniao"]) if kpis_mkt["custo_por_reuniao"] > 0 else "-")
        with col_m4:
            st.metric("ROI", fmt_pct(kpis_mkt["roi"]) if kpis_mkt["investimento_total"] > 0 else "-")


# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Visao CEO (read-only)")
