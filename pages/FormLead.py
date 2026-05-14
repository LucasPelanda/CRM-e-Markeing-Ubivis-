import streamlit as st
import datetime
import BackEnd as bk

st.set_page_config(page_title="Cadastrar Lead — Ubivis", layout="centered")

st.title("Cadastrar Novo Lead")
st.caption("Preencha os dados do lead. Campos com * sao obrigatorios.")
st.markdown("---")

# --- Carregar dados para dropdowns ---
canais_dict = bk.get_canais_dict()

if not canais_dict:
    st.error("Nenhum canal encontrado. Execute init_db.py primeiro.")
    st.stop()

# Canal FORA do form para filtragem dinamica
canal_selecionado = st.selectbox(
    "Canal de Origem *",
    options=list(canais_dict.keys())
)
id_canal_selecionado = canais_dict[canal_selecionado]

# Campanhas filtradas pelo canal
campanhas_dict = bk.get_campanhas_dict(id_canal=id_canal_selecionado)
opcoes_campanha = ["Nenhuma"] + list(campanhas_dict.keys())

# Etapas ativas (sem Fechado/Perdido — lead novo nao entra fechado)
etapas_ativas = [e for e in bk.ETAPAS_PIPELINE if e not in ("Fechado", "Perdido")]

# --- Formulario ---
with st.form(key="form_novo_lead"):
    col1, col2 = st.columns(2)
    with col1:
        nome = st.text_input("Nome *")
    with col2:
        empresa = st.text_input("Empresa *")

    col3, col4 = st.columns(2)
    with col3:
        email = st.text_input("Email")
    with col4:
        telefone = st.text_input("Telefone")

    campanha_selecionada = st.selectbox("Campanha", options=opcoes_campanha)

    etapa_inicial = st.selectbox(
        "Etapa Inicial",
        options=etapas_ativas,
        index=0  # Default: Reuniao Agendada
    )

    col5, col6 = st.columns(2)
    with col5:
        data_entrada = st.date_input("Data de Entrada", value=datetime.date.today())
    with col6:
        valor_estimado = st.number_input(
            "Valor Estimado (R$)", min_value=0.0, step=1000.0, format="%.2f"
        )

    resumo_empresa = st.text_area(
        "Resumo da Empresa *",
        placeholder="Quem sao, o que fazem, tamanho, contexto relevante para a venda...",
        height=120
    )

    submitted = st.form_submit_button("Salvar Lead")

# --- Handler de submit ---
if submitted:
    # Validacoes (constitution.md: lead eh sagrado, campos obrigatorios)
    erros = []
    if not nome.strip():
        erros.append("Nome eh obrigatorio.")
    if not empresa.strip():
        erros.append("Empresa eh obrigatoria.")
    if not resumo_empresa.strip():
        erros.append("Resumo da Empresa eh obrigatorio.")

    if erros:
        for erro in erros:
            st.error(erro)
    else:
        # Determinar id_campanha
        id_campanha = None
        if campanha_selecionada != "Nenhuma":
            id_campanha = campanhas_dict[campanha_selecionada]

        sucesso, mensagem = bk.salvar_lead(
            nome=nome.strip(),
            empresa=empresa.strip(),
            email=email.strip() if email else None,
            telefone=telefone.strip() if telefone else None,
            origem_canal=canal_selecionado,
            id_canal=id_canal_selecionado,
            id_campanha=id_campanha,
            etapa_atual=etapa_inicial,
            data_entrada=data_entrada.isoformat(),
            valor_estimado=valor_estimado,
            resumo_empresa=resumo_empresa.strip()
        )

        if sucesso:
            st.success(mensagem)
            st.rerun()
        else:
            st.error(mensagem)
