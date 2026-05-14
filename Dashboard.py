import streamlit as st
import plotly.express as px
from datetime import date, timedelta
import BackEnd as bk

st.set_page_config(
    page_title="Dashboard Comercial — Ubivis",
    layout="wide"
)


# --- Helper de formatacao brasileira ---
def fmt_brl(valor):
    """R$ X.XXX,XX"""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(valor):
    """X,X%"""
    return f"{valor:.1f}%".replace(".", ",")


st.title("Dashboard Comercial — Ubivis")
st.caption("Metricas derivadas em tempo real do pipeline de leads.")
st.markdown("---")


# ============================================================
# SECAO 1: KPIs CRM
# ============================================================

kpis = bk.get_kpis_crm()

# Taxa de conversao (constitution.md regra 4.3: 0,0% se vazio, nunca erro)
taxa_conversao = 0.0
if kpis["total"] > 0:
    taxa_conversao = (kpis["fechados"] / kpis["total"]) * 100

col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    st.metric("Total de Leads", kpis["total"])
with col2:
    st.metric("Ativos", kpis["ativos"])
with col3:
    st.metric("Fechados", kpis["fechados"])
with col4:
    st.metric("Perdidos", kpis["perdidos"])
with col5:
    st.metric("Pipeline Ativo", fmt_brl(kpis["valor_pipeline"]))
with col6:
    st.metric("Taxa Conversao", fmt_pct(taxa_conversao))

st.markdown("---")


# ============================================================
# SECAO 2 e 3: Leads por Canal + Funil Pipeline (lado a lado)
# ============================================================

col_esq, col_dir = st.columns(2)

# --- SECAO 2: Leads por Canal ---
with col_esq:
    st.subheader("Leads por Canal de Origem")

    df_canais = bk.get_leads_por_canal()

    if not df_canais.empty:
        fig_canais = px.bar(
            df_canais,
            x="quantidade",
            y="canal",
            orientation="h",
            text="quantidade",
            title="Distribuicao de Leads por Canal",
            color="canal"
        )
        fig_canais.update_traces(textposition="outside")
        fig_canais.update_layout(
            showlegend=False,
            xaxis_title="Quantidade",
            yaxis_title=""
        )
        st.plotly_chart(fig_canais, use_container_width=True)
    else:
        st.info("Nenhum lead cadastrado ainda.")

# --- SECAO 3: Funil Pipeline ---
with col_dir:
    st.subheader("Funil do Pipeline")

    df_pipeline = bk.get_pipeline_por_etapa()

    if not df_pipeline.empty:
        fig_funil = px.funnel(
            df_pipeline,
            x="quantidade",
            y="etapa",
            title="Leads Ativos por Etapa"
        )
        fig_funil.update_layout(
            yaxis_title="",
            xaxis_title="Quantidade"
        )
        st.plotly_chart(fig_funil, use_container_width=True)
    else:
        st.info("Nenhum lead ativo no pipeline.")

st.markdown("---")


# ============================================================
# SECAO 4: Conversao por Canal
# ============================================================

st.subheader("Conversao por Canal")

df_conversao = bk.get_conversao_por_canal()

if not df_conversao.empty:
    df_conv_display = df_conversao.copy()
    df_conv_display.columns = ["Canal", "Total Leads", "Fechados", "Taxa Conversao (%)"]

    st.dataframe(
        df_conv_display.style.format({
            "Taxa Conversao (%)": "{:.1f}%"
        }),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Nenhum lead cadastrado para calcular conversao.")

st.markdown("---")


# ============================================================
# SECAO 5: Aviso CPL/CAC (futuro)
# ============================================================

st.subheader("Custos por Canal (CPL / Custo por Reuniao)")

if bk.tem_metricas_diarias():
    data_inicio_mes = date.today().replace(day=1).isoformat()
    data_fim_mes = date.today().isoformat()
    df_canal_custos = bk.get_metricas_por_canal(data_inicio_mes, data_fim_mes)

    if not df_canal_custos.empty:
        st.caption(f"Periodo: {data_inicio_mes} a {data_fim_mes}")
        df_custos_display = df_canal_custos[["canal", "custo_total", "leads", "cpl"]].copy()
        df_custos_display["custo_total"] = df_custos_display["custo_total"].apply(fmt_brl)
        df_custos_display["cpl"] = df_custos_display["cpl"].apply(
            lambda v: fmt_brl(v) if v and v > 0 else "-"
        )
        df_custos_display.columns = ["Canal", "Investimento", "Leads", "CPL"]
        st.dataframe(df_custos_display, use_container_width=True, hide_index=True)
        st.caption("Veja mais detalhes na pagina Marketing.")
    else:
        st.info("Sem dados de custo para o mes atual. Preencha o Relatorio Diario.")
else:
    st.info(
        "As metricas de CPL (Custo por Lead) e CAC (Custo de Aquisicao por Cliente) "
        "serao calculadas automaticamente quando o Relatorio Diario for preenchido."
    )

# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Dashboard Comercial (CRM)")
