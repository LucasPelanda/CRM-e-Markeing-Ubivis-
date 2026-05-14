import streamlit as st
import BackEnd as bk

st.set_page_config(page_title="Configuracoes — Ubivis", layout="centered")

st.title("Configuracoes")
st.caption("Gerencie canais de origem e campanhas.")
st.markdown("---")

tab_canais, tab_campanhas = st.tabs(["Canais", "Campanhas"])

# ============================================================
# TAB CANAIS
# ============================================================
with tab_canais:
    st.subheader("Canais de Origem")

    # --- Listar canais existentes ---
    df_canais = bk.get_canais_lista()

    if not df_canais.empty:
        for _, row in df_canais.iterrows():
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.text(row["nome_canal"])
            with col2:
                if st.button("Renomear", key=f"ren_canal_{row['id_canal']}"):
                    st.session_state[f"edit_canal_{row['id_canal']}"] = True
            with col3:
                if st.button("Excluir", key=f"del_canal_{row['id_canal']}"):
                    ok, msg = bk.deletar_canal(row["id_canal"])
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            # Formulario inline de renomear (aparece ao clicar)
            if st.session_state.get(f"edit_canal_{row['id_canal']}", False):
                with st.form(key=f"form_ren_canal_{row['id_canal']}"):
                    novo_nome = st.text_input(
                        "Novo nome", value=row["nome_canal"],
                        key=f"input_ren_canal_{row['id_canal']}"
                    )
                    col_salvar, col_cancelar = st.columns(2)
                    with col_salvar:
                        if st.form_submit_button("Salvar"):
                            ok, msg = bk.atualizar_canal(row["id_canal"], novo_nome.strip())
                            if ok:
                                st.success(msg)
                                st.session_state[f"edit_canal_{row['id_canal']}"] = False
                                st.rerun()
                            else:
                                st.error(msg)
                    with col_cancelar:
                        if st.form_submit_button("Cancelar"):
                            st.session_state[f"edit_canal_{row['id_canal']}"] = False
                            st.rerun()
    else:
        st.info("Nenhum canal cadastrado.")

    # --- Adicionar novo canal ---
    st.markdown("---")
    st.subheader("Adicionar Canal")
    with st.form(key="form_novo_canal"):
        nome_canal = st.text_input("Nome do Canal")
        if st.form_submit_button("Adicionar Canal"):
            if nome_canal.strip():
                ok, msg = bk.salvar_canal(nome_canal.strip())
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
            else:
                st.error("Nome do canal eh obrigatorio.")


# ============================================================
# TAB CAMPANHAS
# ============================================================
with tab_campanhas:
    st.subheader("Campanhas")

    # --- Listar campanhas existentes ---
    df_campanhas = bk.get_campanhas_lista()

    if not df_campanhas.empty:
        # Mostrar tabela resumo
        cols_display = ["nome_campanha", "nome_canal", "publico_alvo", "status"]
        if "tipo_canal" in df_campanhas.columns:
            cols_display.insert(2, "tipo_canal")
        st.dataframe(
            df_campanhas[cols_display],
            use_container_width=True,
            hide_index=True
        )

        st.markdown("---")
        st.subheader("Gerenciar Campanhas")

        # Selecionar campanha para editar/excluir
        campanhas_nomes = df_campanhas["nome_campanha"].tolist()
        campanha_selecionada = st.selectbox(
            "Selecione uma campanha",
            options=campanhas_nomes
        )

        if campanha_selecionada:
            row = df_campanhas[df_campanhas["nome_campanha"] == campanha_selecionada].iloc[0]

            col_edit, col_del = st.columns(2)

            with col_edit:
                with st.form(key="form_editar_campanha"):
                    st.markdown(f"**Editar: {campanha_selecionada}**")
                    novo_nome_camp = st.text_input("Nome", value=row["nome_campanha"])
                    novo_publico = st.text_input(
                        "Publico-alvo",
                        value=row["publico_alvo"] if row["publico_alvo"] else ""
                    )
                    tipos_canal = list(bk.PLATFORM_LABELS.keys())
                    tipo_atual = row.get("tipo_canal", "meta_ads") or "meta_ads"
                    novo_tipo = st.selectbox(
                        "Tipo de Canal",
                        options=tipos_canal,
                        format_func=lambda x: bk.PLATFORM_LABELS.get(x, x),
                        index=tipos_canal.index(tipo_atual) if tipo_atual in tipos_canal else 0
                    )
                    novo_status = st.selectbox(
                        "Status",
                        options=["Ativa", "Pausada", "Encerrada"],
                        index=["Ativa", "Pausada", "Encerrada"].index(row["status"])
                              if row["status"] in ["Ativa", "Pausada", "Encerrada"] else 0
                    )
                    if st.form_submit_button("Salvar Alteracoes"):
                        ok, msg = bk.atualizar_campanha(
                            row["id_campanha"], novo_nome_camp.strip(),
                            novo_publico.strip() if novo_publico else None,
                            novo_status, novo_tipo
                        )
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

            with col_del:
                st.markdown(f"**Excluir: {campanha_selecionada}**")
                st.warning("Exclusao so eh permitida se nao houver leads vinculados.")
                if st.button("Excluir Campanha", key="btn_del_campanha"):
                    ok, msg = bk.deletar_campanha(row["id_campanha"])
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
    else:
        st.info("Nenhuma campanha cadastrada.")

    # --- Adicionar nova campanha ---
    st.markdown("---")
    st.subheader("Adicionar Campanha")

    canais_dict = bk.get_canais_dict()
    if canais_dict:
        with st.form(key="form_nova_campanha"):
            nome_campanha = st.text_input("Nome da Campanha *")
            canal_campanha = st.selectbox("Canal *", options=list(canais_dict.keys()))
            tipo_canal_novo = st.selectbox(
                "Tipo de Canal *",
                options=list(bk.PLATFORM_LABELS.keys()),
                format_func=lambda x: bk.PLATFORM_LABELS.get(x, x)
            )
            publico_alvo = st.text_input("Publico-alvo (opcional)")
            col_di, col_df = st.columns(2)
            with col_di:
                data_inicio = st.date_input("Data Inicio (opcional)", value=None)
            with col_df:
                data_fim = st.date_input("Data Fim (opcional)", value=None)

            if st.form_submit_button("Adicionar Campanha"):
                if nome_campanha.strip():
                    ok, msg = bk.salvar_campanha(
                        nome=nome_campanha.strip(),
                        id_canal=canais_dict[canal_campanha],
                        publico_alvo=publico_alvo.strip() if publico_alvo else None,
                        data_inicio=data_inicio.isoformat() if data_inicio else None,
                        data_fim=data_fim.isoformat() if data_fim else None,
                        tipo_canal=tipo_canal_novo
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.error("Nome da campanha eh obrigatorio.")
    else:
        st.error("Cadastre pelo menos um canal antes de criar campanhas.")
