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
    if "msg_canal" in st.session_state:
        tipo, msg = st.session_state.pop("msg_canal")
        if tipo == "success":
            st.success(msg)
        else:
            st.error(msg)

    st.subheader("Canais de Origem")

    df_canais = bk.get_canais_lista()

    if not df_canais.empty:
        for _, row in df_canais.iterrows():
            id_canal = int(row["id_canal"])
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.text(row["nome_canal"])
            with col2:
                if st.button("Renomear", key=f"ren_canal_{id_canal}"):
                    st.session_state[f"edit_canal_{id_canal}"] = True
                    st.rerun()
            with col3:
                if st.button("Excluir", key=f"del_canal_{id_canal}"):
                    ok, msg = bk.deletar_canal(id_canal)
                    st.session_state["msg_canal"] = ("success" if ok else "error", msg)
                    st.rerun()

            if st.session_state.get(f"edit_canal_{id_canal}", False):
                with st.form(key=f"form_ren_canal_{id_canal}"):
                    novo_nome = st.text_input(
                        "Novo nome", value=row["nome_canal"],
                        key=f"input_ren_canal_{id_canal}"
                    )
                    col_salvar, col_cancelar = st.columns(2)
                    salvar = col_salvar.form_submit_button("Salvar")
                    cancelar = col_cancelar.form_submit_button("Cancelar")

                if cancelar:
                    st.session_state[f"edit_canal_{id_canal}"] = False
                    st.rerun()
                elif salvar:
                    if not novo_nome.strip():
                        st.error("Nome do canal eh obrigatorio.")
                    else:
                        ok, msg = bk.atualizar_canal(id_canal, novo_nome.strip())
                        if ok:
                            st.session_state[f"edit_canal_{id_canal}"] = False
                            st.session_state["msg_canal"] = ("success", msg)
                            st.rerun()
                        else:
                            st.error(msg)
    else:
        st.info("Nenhum canal cadastrado.")

    st.markdown("---")
    st.subheader("Adicionar Canal")
    with st.form(key="form_novo_canal"):
        nome_canal = st.text_input("Nome do Canal")
        if st.form_submit_button("Adicionar Canal"):
            if nome_canal.strip():
                ok, msg = bk.salvar_canal(nome_canal.strip())
                if ok:
                    st.session_state["msg_canal"] = ("success", msg)
                    st.rerun()
                else:
                    st.error(msg)
            else:
                st.error("Nome do canal eh obrigatorio.")


# ============================================================
# TAB CAMPANHAS
# ============================================================
with tab_campanhas:
    if "msg_campanha" in st.session_state:
        tipo, msg = st.session_state.pop("msg_campanha")
        if tipo == "success":
            st.success(msg)
        else:
            st.error(msg)

    st.subheader("Campanhas")

    df_campanhas = bk.get_campanhas_lista()

    if not df_campanhas.empty:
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

        # Selecionar por id (evita ambiguidade com nomes repetidos)
        opcoes_camp = df_campanhas[["id_campanha", "nome_campanha"]].to_dict("records")
        id_selecionado = st.selectbox(
            "Selecione uma campanha",
            options=[int(c["id_campanha"]) for c in opcoes_camp],
            format_func=lambda i: next(
                (c["nome_campanha"] for c in opcoes_camp if int(c["id_campanha"]) == i),
                str(i)
            ),
            key="select_campanha_gerenciar"
        )

        if id_selecionado is not None:
            row = df_campanhas[df_campanhas["id_campanha"] == id_selecionado].iloc[0]
            camp_id = int(row["id_campanha"])
            nome_atual = row["nome_campanha"]

            col_edit, col_del = st.columns(2)

            # ===== EDITAR =====
            with col_edit:
                with st.form(key=f"form_editar_{camp_id}"):
                    st.markdown(f"**Editar: {nome_atual}**")

                    novo_nome_camp = st.text_input(
                        "Nome", value=nome_atual,
                        key=f"edit_nome_{camp_id}"
                    )
                    novo_publico = st.text_input(
                        "Publico-alvo",
                        value=row["publico_alvo"] if row["publico_alvo"] else "",
                        key=f"edit_publico_{camp_id}"
                    )
                    tipos_canal = list(bk.PLATFORM_LABELS.keys())
                    tipo_atual = row.get("tipo_canal", "meta_ads") or "meta_ads"
                    novo_tipo = st.selectbox(
                        "Tipo de Canal",
                        options=tipos_canal,
                        format_func=lambda x: bk.PLATFORM_LABELS.get(x, x),
                        index=tipos_canal.index(tipo_atual) if tipo_atual in tipos_canal else 0,
                        key=f"edit_tipo_{camp_id}"
                    )
                    status_opts = ["Ativa", "Pausada", "Encerrada"]
                    novo_status = st.selectbox(
                        "Status",
                        options=status_opts,
                        index=status_opts.index(row["status"]) if row["status"] in status_opts else 0,
                        key=f"edit_status_{camp_id}"
                    )
                    submit_edit = st.form_submit_button("Salvar Alteracoes")

                if submit_edit:
                    if not novo_nome_camp.strip():
                        st.error("Nome da campanha eh obrigatorio.")
                    else:
                        ok, msg = bk.atualizar_campanha(
                            camp_id, novo_nome_camp.strip(),
                            novo_publico.strip() if novo_publico else None,
                            novo_status, novo_tipo
                        )
                        if ok:
                            st.session_state["msg_campanha"] = ("success", msg)
                            st.rerun()
                        else:
                            st.error(msg)

            # ===== EXCLUIR =====
            # Checkbox e botao dentro do MESMO form pra evitar reruns
            # intermediarios que desmarcariam o checkbox.
            with col_del:
                with st.form(key=f"form_excluir_{camp_id}"):
                    st.markdown(f"**Excluir: {nome_atual}**")
                    st.warning("Exclusao so eh permitida se nao houver leads ou metricas vinculados.")
                    confirmar = st.checkbox(
                        "Confirmo que desejo excluir esta campanha",
                        key=f"confirmar_del_{camp_id}"
                    )
                    submit_del = st.form_submit_button("Excluir Campanha")

                if submit_del:
                    if not confirmar:
                        st.warning("Marque a confirmacao antes de excluir.")
                    else:
                        ok, msg = bk.deletar_campanha(camp_id)
                        st.session_state["msg_campanha"] = ("success" if ok else "error", msg)
                        st.rerun()
    else:
        st.info("Nenhuma campanha cadastrada.")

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

            submit_nova = st.form_submit_button("Adicionar Campanha")

        if submit_nova:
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
                    st.session_state["msg_campanha"] = ("success", msg)
                    st.rerun()
                else:
                    st.error(msg)
            else:
                st.error("Nome da campanha eh obrigatorio.")
    else:
        st.error("Cadastre pelo menos um canal antes de criar campanhas.")