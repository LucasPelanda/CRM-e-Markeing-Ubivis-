import streamlit as st
import plotly.express as px
import BackEnd as bk

st.set_page_config(page_title="Pipeline — Ubivis", layout="wide")

st.title("Pipeline de Vendas")
st.caption("Gerencie seus leads e acompanhe o funil comercial.")
st.markdown("---")


# ============================================================
# 1. KPI ROW
# ============================================================

kpis = bk.get_kpis_crm()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total de Leads", kpis["total"])
with col2:
    st.metric("Ativos", kpis["ativos"])
with col3:
    st.metric("Fechados", kpis["fechados"])
with col4:
    st.metric("Valor Pipeline", f"R$ {kpis['valor_pipeline']:,.2f}")

st.markdown("---")


# ============================================================
# 2. GRAFICO DE PIPELINE POR ETAPA
# ============================================================

df_pipeline = bk.get_pipeline_por_etapa()

if not df_pipeline.empty:
    fig = px.bar(
        df_pipeline,
        x="quantidade",
        y="etapa",
        orientation="h",
        title="Leads por Etapa do Pipeline",
        text="quantidade",
        color="quantidade",
        color_continuous_scale="Blues"
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        yaxis=dict(
            categoryorder="array",
            categoryarray=list(reversed(df_pipeline["etapa"].tolist()))
        ),
        showlegend=False,
        coloraxis_showscale=False,
        xaxis_title="Quantidade",
        yaxis_title=""
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Nenhum lead ativo no pipeline.")

st.markdown("---")


# ============================================================
# 3. FILTROS + TABELA DE LEADS
# ============================================================

st.subheader("Leads")

col_f1, col_f2, col_f3 = st.columns(3)

with col_f1:
    filtro_status = st.selectbox(
        "Status",
        options=["Todos"] + bk.STATUS_LEAD
    )
with col_f2:
    canais_dict = bk.get_canais_dict()
    filtro_canal = st.selectbox(
        "Canal",
        options=["Todos"] + list(canais_dict.keys())
    )
with col_f3:
    filtro_etapa = st.selectbox(
        "Etapa",
        options=["Todas"] + bk.ETAPAS_PIPELINE
    )

df_leads = bk.get_todos_leads(
    status_filtro=filtro_status,
    canal_filtro=filtro_canal,
    etapa_filtro=filtro_etapa
)

if df_leads.empty:
    st.info("Nenhum lead encontrado com os filtros aplicados.")
else:
    st.caption(f"{len(df_leads)} lead(s) encontrado(s)")

    colunas_exibir = [
        "id_lead", "nome", "empresa", "origem_canal",
        "etapa_atual", "status", "valor_estimado", "data_entrada"
    ]
    df_display = df_leads[colunas_exibir].copy()
    df_display["valor_estimado"] = df_display["valor_estimado"].apply(
        lambda v: f"R$ {v:,.2f}"
    )
    df_display.columns = [
        "ID", "Nome", "Empresa", "Canal",
        "Etapa", "Status", "Valor", "Data Entrada"
    ]

    event = st.dataframe(
        df_display,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="tabela_leads"
    )

    if event and event.selection and event.selection.rows:
        idx_selecionado = event.selection.rows[0]
        id_lead_selecionado = int(df_leads.iloc[idx_selecionado]["id_lead"])
        st.session_state["lead_dialog_id"] = id_lead_selecionado


# ============================================================
# 4. DIALOG DE DETALHES DO LEAD
# ============================================================

@st.dialog("Detalhes do Lead", width="large")
def dialog_detalhes_lead(id_lead):
    lead = bk.get_lead_por_id(id_lead)
    if not lead:
        st.error("Lead nao encontrado.")
        return

    # --- Cabecalho ---
    st.subheader(f"{lead['nome']} — {lead['empresa']}")
    st.caption(
        f"Canal: {lead['origem_canal']} | "
        f"Campanha: {lead['nome_campanha']} | "
        f"Entrada: {lead['data_entrada']} | "
        f"Atualizado: {lead['data_atualizacao'] or '-'}"
    )

    st.markdown("---")

    # --- SECAO 1: Edicao de dados basicos ---
    st.markdown("**Dados do Lead**")
    with st.form(key="form_editar_lead"):
        col1, col2 = st.columns(2)
        with col1:
            nome_edit = st.text_input("Nome", value=lead["nome"])
            email_edit = st.text_input("Email", value=lead["email"] or "")
        with col2:
            empresa_edit = st.text_input("Empresa", value=lead["empresa"])
            telefone_edit = st.text_input("Telefone", value=lead["telefone"] or "")

        valor_edit = st.number_input(
            "Valor Estimado (R$)",
            value=float(lead["valor_estimado"]),
            min_value=0.0, step=1000.0, format="%.2f"
        )

        if st.form_submit_button("Salvar Alteracoes"):
            ok, msg = bk.atualizar_lead(
                id_lead,
                nome_edit.strip(),
                empresa_edit.strip(),
                email_edit.strip() if email_edit else None,
                telefone_edit.strip() if telefone_edit else None,
                valor_edit
            )
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    st.markdown("---")

    # --- SECAO 2: Atualizacao de etapa ---
    st.markdown("**Etapa do Pipeline**")
    st.info(f"Etapa atual: **{lead['etapa_atual']}** | Status: **{lead['status']}**")

    with st.form(key="form_atualizar_etapa"):
        etapa_idx = 0
        if lead["etapa_atual"] in bk.ETAPAS_PIPELINE:
            etapa_idx = bk.ETAPAS_PIPELINE.index(lead["etapa_atual"])

        nova_etapa = st.selectbox(
            "Mover para etapa",
            options=bk.ETAPAS_PIPELINE,
            index=etapa_idx
        )

        if st.form_submit_button("Atualizar Etapa"):
            if nova_etapa == lead["etapa_atual"]:
                st.warning("Selecione uma etapa diferente da atual.")
            else:
                # Verificar retrocesso (constitution.md regra 2.2)
                idx_atual = bk.ETAPAS_PIPELINE.index(lead["etapa_atual"])
                idx_nova = bk.ETAPAS_PIPELINE.index(nova_etapa)

                ok, msg = bk.atualizar_etapa_lead(id_lead, nova_etapa)
                if ok:
                    if idx_nova < idx_atual:
                        st.warning(
                            f"Lead retrocedeu de '{lead['etapa_atual']}' para "
                            f"'{nova_etapa}'. Registre o motivo nas observacoes."
                        )
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    st.markdown("---")

    # --- SECAO 3: Observacoes (append-only, constitution.md regra 2.3) ---
    st.markdown("**Observacoes**")

    with st.form(key="form_nova_obs"):
        nova_obs = st.text_area(
            "Nova Observacao",
            placeholder="Registre aqui o que aconteceu com este lead...",
            height=80
        )
        if st.form_submit_button("Adicionar Observacao"):
            if nova_obs.strip():
                ok, msg = bk.salvar_observacao(id_lead, nova_obs.strip())
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
            else:
                st.error("Observacao nao pode ser vazia.")

    df_obs = bk.get_observacoes_lead(id_lead)
    if not df_obs.empty:
        for _, obs in df_obs.iterrows():
            tipo_label = "RESUMO DA EMPRESA" if obs["tipo"] == "resumo_empresa" else "Nota"
            st.markdown(f"**[{tipo_label}]** — {obs['created_at']}")
            st.markdown(f"> {obs['conteudo']}")
            st.markdown("")
    else:
        st.info("Nenhuma observacao registrada.")

    st.markdown("---")

    # --- SECAO 4: Exclusao com confirmacao (constitution.md regra 2.7) ---
    st.markdown("**Zona de Perigo**")
    st.warning(
        "Excluir este lead apagara TODAS as observacoes associadas (CASCADE). "
        "Esta acao eh irreversivel. Na duvida, prefira marcar como 'Perdido'."
    )

    confirmar_exclusao = st.checkbox(
        "Confirmo que desejo excluir este lead permanentemente",
        key="confirmar_del_lead"
    )

    if st.button("Excluir Lead", type="primary", disabled=not confirmar_exclusao):
        ok, msg = bk.deletar_lead(id_lead)
        if ok:
            st.success(msg)
            if "lead_dialog_id" in st.session_state:
                del st.session_state["lead_dialog_id"]
            st.rerun()
        else:
            st.error(msg)


# --- Abrir dialog quando um lead eh selecionado ---
if "lead_dialog_id" in st.session_state:
    dialog_detalhes_lead(st.session_state["lead_dialog_id"])
