import streamlit as st
import plotly.express as px
import pandas as pd
from datetime import date, timedelta
import BackEnd as bk

st.set_page_config(page_title="Marketing — Ubivis", layout="wide")


def fmt_brl(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(valor):
    return f"{valor:.1f}%".replace(".", ",")



st.title("Marketing — Ubivis")
st.caption("Inteligencia de marketing vinculada ao pipeline de vendas.")
st.markdown("---")


# ============================================================
# FILTROS
# ============================================================

col_filtro1, col_filtro2, col_filtro3 = st.columns([2, 2, 2])

with col_filtro1:
    periodo = st.selectbox(
        "Periodo",
        options=["Ultimos 7 dias", "Ultimos 15 dias", "Ultimos 30 dias",
                 "Este mes", "Personalizado"],
        index=2
    )

with col_filtro2:
    if periodo == "Personalizado":
        range_datas = st.date_input(
            "Periodo personalizado",
            value=(date.today() - timedelta(days=30), date.today()),
        )
        if isinstance(range_datas, tuple) and len(range_datas) == 2:
            data_inicio = range_datas[0].isoformat()
            data_fim = range_datas[1].isoformat()
        else:
            data_inicio = (date.today() - timedelta(days=30)).isoformat()
            data_fim = date.today().isoformat()
    else:
        if periodo == "Ultimos 7 dias":
            dias = 7
        elif periodo == "Ultimos 15 dias":
            dias = 15
        elif periodo == "Ultimos 30 dias":
            dias = 30
        else:  # Este mes
            dias = date.today().day
        data_inicio = (date.today() - timedelta(days=dias)).isoformat()
        data_fim = date.today().isoformat()
        st.caption(f"{data_inicio} a {data_fim}")

with col_filtro3:
    df_camp_ativas = bk.get_campanhas_ativas_com_tipo()
    opcoes_campanha = (
        ["Todas"] + df_camp_ativas["nome_campanha"].tolist()
        if not df_camp_ativas.empty else ["Todas"]
    )
    filtro_campanha = st.selectbox("Campanha", options=opcoes_campanha)

id_campanha_filtro = None
if filtro_campanha != "Todas" and not df_camp_ativas.empty:
    match = df_camp_ativas[df_camp_ativas["nome_campanha"] == filtro_campanha]
    if not match.empty:
        id_campanha_filtro = int(match["id_campanha"].iloc[0])

st.markdown("---")

tem_dados = bk.tem_metricas_diarias()


# ============================================================
# SECAO 1: KPIs MARKETING
# ============================================================

if tem_dados:
    kpis = bk.get_kpis_marketing(data_inicio, data_fim, id_campanha_filtro)

    row1 = st.columns(4)
    with row1[0]:
        st.metric("Investimento", fmt_brl(kpis["investimento_total"]))
    with row1[1]:
        st.metric("Impressoes", f"{kpis['impressoes_total']:,}".replace(",", "."))
    with row1[2]:
        st.metric("Cliques", f"{kpis['cliques_total']:,}".replace(",", "."))
    with row1[3]:
        st.metric("CTR", fmt_pct(kpis["ctr"]))

    row2 = st.columns(4)
    with row2[0]:
        st.metric("Reunioes (Leads)", kpis["leads_total"])
    with row2[1]:
        st.metric("CPL (Custo/Reuniao)", fmt_brl(kpis["cpl"]) if kpis["cpl"] > 0 else "-")
    with row2[2]:
        st.metric("CAC", fmt_brl(kpis["cac"]) if kpis["cac"] > 0 else "-")
    with row2[3]:
        st.metric("ROI", fmt_pct(kpis["roi"]) if kpis["investimento_total"] > 0 else "-")

    st.markdown("---")
else:
    st.info(
        "Nenhuma metrica diaria registrada ainda. "
        "Preencha o Relatorio Diario para ver os KPIs de marketing."
    )


# ============================================================
# SECAO 2: GERACAO DE REUNIAO POR CAMPANHA (prioridade #1 CEO)
# ============================================================

st.subheader("Geracao de Reuniao por Campanha")

df_reunioes = bk.get_reunioes_por_campanha(data_inicio, data_fim, id_campanha_filtro)

if not df_reunioes.empty:
    col_tab, col_graf = st.columns([1, 1])

    with col_tab:
        df_display = df_reunioes.copy()
        df_display["custo_total"] = df_display["custo_total"].apply(fmt_brl)
        df_display["custo_por_reuniao"] = df_display["custo_por_reuniao"].apply(
            lambda v: fmt_brl(v) if pd.notna(v) else "-"
        )
        df_display.columns = ["Campanha", "Canal", "Reunioes", "Custo Total", "Custo/Reuniao"]
        st.dataframe(df_display, use_container_width=True, hide_index=True)

    with col_graf:
        fig = px.bar(
            df_reunioes, x="campanha", y="reunioes",
            color="canal", text="reunioes",
            title="Reunioes Agendadas por Campanha"
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(xaxis_title="", yaxis_title="Reunioes")
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Nenhuma reuniao registrada no periodo selecionado.")

st.markdown("---")


# ============================================================
# SECAO 3: FUNIL COMPLETO POR CAMPANHA
# ============================================================

st.subheader("Funil Completo por Campanha")

if not df_camp_ativas.empty:
    campanha_funil = st.selectbox(
        "Selecione a campanha para ver o funil",
        options=df_camp_ativas["nome_campanha"].tolist(),
        key="funil_campanha"
    )

    if campanha_funil:
        id_camp_funil = int(
            df_camp_ativas[df_camp_ativas["nome_campanha"] == campanha_funil]["id_campanha"].iloc[0]
        )
        tipo_camp = df_camp_ativas[df_camp_ativas["nome_campanha"] == campanha_funil]["tipo_canal"].iloc[0]
        funil = bk.get_funil_campanha(id_camp_funil, data_inicio, data_fim)

        if funil:
            def _v(key):
                return funil.get(key, 0) or 0

            etapas_pipeline = ["Leads", "Reuniao Tecnica", "Proposta", "Negociacao", "Fechados"]
            valores_pipeline = [
                _v("leads_total"), _v("reuniao_tecnica"),
                _v("proposta"), _v("negociacao"), _v("fechados"),
            ]

            if tipo_camp == "meta_ads":
                etapas_topo = ["Impressoes", "Cliques", "Cliques Link", "Leads Form"]
                valores_topo = [_v("impressoes"), _v("cliques"),
                                _v("cliques_link"), _v("leads_form")]
            elif tipo_camp == "google_ads":
                etapas_topo = ["Impressoes", "Cliques", "Conversoes"]
                valores_topo = [_v("impressoes"), _v("cliques"), _v("conversoes")]
            elif tipo_camp == "linkedin_ads":
                etapas_topo = ["Impressoes", "Cliques", "Leads Form"]
                valores_topo = [_v("impressoes"), _v("cliques"), _v("leads_form")]
            elif tipo_camp == "linkedin_inmail":
                etapas_topo = ["Envios", "Aberturas", "Cliques"]
                valores_topo = [_v("inmail_envios"), _v("inmail_aberturas"),
                                _v("inmail_cliques")]
            else:  # cold_email
                etapas_topo = ["Enviados", "Entregues", "Abertos", "Respostas"]
                valores_topo = [_v("email_enviados"), _v("email_entregues"),
                                _v("email_abertos"), _v("email_respostas")]

            etapas_funil = etapas_topo + etapas_pipeline
            valores_funil = valores_topo + valores_pipeline

            df_funil = pd.DataFrame({"etapa": etapas_funil, "quantidade": valores_funil})

            col_funil, col_taxas = st.columns([2, 1])

            with col_funil:
                fig_funil = px.funnel(
                    df_funil, x="quantidade", y="etapa",
                    title=f"Funil: {campanha_funil}"
                )
                fig_funil.update_layout(yaxis_title="", xaxis_title="Quantidade")
                st.plotly_chart(fig_funil, use_container_width=True)

            with col_taxas:
                st.markdown("**Taxas de conversao entre etapas:**")
                for i in range(1, len(valores_funil)):
                    if valores_funil[i - 1] > 0:
                        taxa = valores_funil[i] / valores_funil[i - 1] * 100
                        st.caption(
                            f"{etapas_funil[i-1]} → {etapas_funil[i]}: "
                            f"**{fmt_pct(taxa)}**"
                        )

                st.markdown("---")
                st.caption(f"Perdidos no periodo: **{_v('perdidos')}**")
                if _v("custo_total") > 0:
                    st.caption(f"Custo total: **{fmt_brl(_v('custo_total'))}**")
                if _v("receita") > 0:
                    st.caption(f"Receita fechada: **{fmt_brl(_v('receita'))}**")
        else:
            st.info("Sem dados de funil para esta campanha no periodo.")
else:
    st.info("Nenhuma campanha ativa cadastrada.")

st.markdown("---")


# ============================================================
# SECAO 4: ONDE OS LEADS MORREM (ciclo de vida)
# ============================================================

st.subheader("Onde os Leads Morrem por Campanha")

df_ciclo = bk.get_ciclo_vida_leads_por_campanha(data_inicio, data_fim, id_campanha_filtro)

if not df_ciclo.empty:
    fig_ciclo = px.bar(
        df_ciclo, x="campanha", y="quantidade", color="etapa",
        barmode="stack",
        title="Distribuicao de Leads por Etapa e Campanha",
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig_ciclo.update_layout(xaxis_title="", yaxis_title="Leads", legend_title="Etapa")
    st.plotly_chart(fig_ciclo, use_container_width=True)

    st.dataframe(
        df_ciclo.pivot_table(
            index="campanha", columns="etapa", values="quantidade",
            fill_value=0, aggfunc="sum"
        ),
        use_container_width=True
    )
else:
    st.info("Nenhum lead com campanha vinculada no periodo.")

st.markdown("---")


# ============================================================
# SECAO 5: TENDENCIA DIARIA
# ============================================================

st.subheader("Tendencia Diaria")

if tem_dados:
    opcoes_tendencia = {
        "leads": "Leads (Reunioes)",
        "impressoes": "Impressoes",
        "cliques": "Cliques",
        "custo": "Custo R$",
        "alcance": "Alcance (Meta)",
        "cliques_link": "Cliques no Link (Meta)",
        "leads_form": "Leads Form (Meta/LinkedIn)",
        "conversoes": "Conversoes (Google)",
        "email_enviados": "Emails Enviados",
        "email_abertos": "Emails Abertos",
        "email_respostas": "Respostas Email",
        "inmail_envios": "InMail Envios",
    }
    metrica_tendencia = st.selectbox(
        "Metrica",
        options=list(opcoes_tendencia.keys()),
        format_func=lambda x: opcoes_tendencia.get(x, x)
    )

    df_tendencia = bk.get_tendencia_diaria(data_inicio, data_fim, metrica_tendencia, id_campanha_filtro)

    if not df_tendencia.empty:
        fig_tend = px.line(
            df_tendencia, x="dia", y="valor",
            title=f"Tendencia Diaria: {metrica_tendencia.replace('_', ' ').title()}",
            markers=True
        )
        fig_tend.update_layout(xaxis_title="Dia", yaxis_title="Valor")
        st.plotly_chart(fig_tend, use_container_width=True)
    else:
        st.info("Sem dados para o periodo selecionado.")
else:
    st.info("Preencha o Relatorio Diario para ver tendencias.")

st.markdown("---")


# ============================================================
# SECAO 6: EFICIENCIA FINANCEIRA
# ============================================================

st.subheader("Eficiencia Financeira por Campanha")

if tem_dados:
    df_cpl = bk.get_cpl_por_campanha(data_inicio, data_fim, id_campanha_filtro)
    df_cac = bk.get_cac_por_campanha(data_inicio, data_fim, id_campanha_filtro)
    df_roi = bk.get_roi_por_campanha(data_inicio, data_fim, id_campanha_filtro)

    if not df_cpl.empty:
        df_eficiencia = df_cpl[["campanha", "canal", "custo", "leads"]].copy()
        df_eficiencia["cpl"] = df_cpl.get("cpl", pd.Series([None] * len(df_cpl)))

        if not df_cac.empty and "clientes" in df_cac.columns and "cac" in df_cac.columns:
            df_eficiencia = df_eficiencia.merge(
                df_cac[["campanha", "clientes", "cac"]],
                on="campanha", how="left"
            )
        else:
            df_eficiencia["clientes"] = 0
            df_eficiencia["cac"] = None

        if not df_roi.empty and "receita" in df_roi.columns and "roi" in df_roi.columns:
            df_eficiencia = df_eficiencia.merge(
                df_roi[["campanha", "receita", "roi"]],
                on="campanha", how="left"
            )
        else:
            df_eficiencia["receita"] = 0
            df_eficiencia["roi"] = None

        df_ef_display = df_eficiencia.copy()
        df_ef_display["custo"] = df_ef_display["custo"].apply(fmt_brl)
        df_ef_display["cpl"] = df_ef_display["cpl"].apply(
            lambda v: fmt_brl(v) if pd.notna(v) else "-"
        )
        df_ef_display["cac"] = df_ef_display["cac"].apply(
            lambda v: fmt_brl(v) if pd.notna(v) else "-"
        )
        df_ef_display["receita"] = df_ef_display["receita"].apply(
            lambda v: fmt_brl(v) if pd.notna(v) else "-"
        )
        df_ef_display["roi"] = df_ef_display["roi"].apply(
            lambda v: fmt_pct(v) if pd.notna(v) else "-"
        )

        df_ef_display.columns = ["Campanha", "Canal", "Investimento", "Leads",
                                  "CPL", "Clientes", "CAC", "Receita", "ROI"]
        st.dataframe(df_ef_display, use_container_width=True, hide_index=True)

        # Grafico ROI
        if not df_roi.empty and df_roi["roi"].notna().any():
            fig_roi = px.bar(
                df_roi.dropna(subset=["roi"]),
                x="campanha", y="roi", color="canal",
                text="roi", title="ROI por Campanha (%)"
            )
            fig_roi.update_traces(
                texttemplate="%{text:.1f}%", textposition="outside"
            )
            fig_roi.update_layout(xaxis_title="", yaxis_title="ROI %")
            st.plotly_chart(fig_roi, use_container_width=True)

    # Agregado por canal
    st.markdown("##### Agregado por Canal")
    df_canal = bk.get_metricas_por_canal(data_inicio, data_fim, id_campanha_filtro)
    if not df_canal.empty:
        df_canal_display = df_canal.copy()
        df_canal_display["custo_total"] = df_canal_display["custo_total"].apply(fmt_brl)
        df_canal_display["cpl"] = df_canal_display["cpl"].apply(
            lambda v: fmt_brl(v) if pd.notna(v) else "-"
        )
        df_canal_display["ctr"] = df_canal_display["ctr"].apply(
            lambda v: fmt_pct(v) if pd.notna(v) else "-"
        )
        df_canal_display.columns = ["Canal", "Impressoes", "Cliques",
                                     "Investimento", "Leads", "Fechados", "CPL", "CTR"]
        st.dataframe(df_canal_display, use_container_width=True, hide_index=True)
    else:
        st.info("Sem dados agregados por canal.")
else:
    st.info("Preencha o Relatorio Diario para ver eficiencia financeira.")

st.markdown("---")


# ============================================================
# SECAO 7: COLD EMAIL
# ============================================================

st.subheader("Cold Email")

df_cold = bk.get_metricas_cold_email(data_inicio, data_fim, id_campanha_filtro)

if not df_cold.empty:
    df_cold_display = df_cold.copy()
    df_cold_display["custo"] = df_cold_display["custo"].apply(fmt_brl)
    df_cold_display["taxa_abertura"] = df_cold_display["taxa_abertura"].apply(fmt_pct)
    df_cold_display["taxa_resposta"] = df_cold_display["taxa_resposta"].apply(fmt_pct)
    df_cold_display["taxa_bounce"] = df_cold_display["taxa_bounce"].apply(fmt_pct)
    df_cold_display.columns = ["Campanha", "Enviados", "Entregues", "Abertos",
                                "Respostas", "Resp. Positivas", "Bounces",
                                "Custo", "Leads", "Taxa Abertura", "Taxa Resposta",
                                "Taxa Bounce"]
    st.dataframe(df_cold_display, use_container_width=True, hide_index=True)
else:
    st.info("Nenhuma campanha de Cold Email com dados no periodo.")


# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Marketing Intelligence")
