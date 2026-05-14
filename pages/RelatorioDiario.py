import streamlit as st
from datetime import date
import BackEnd as bk

st.set_page_config(page_title="Relatorio Diario — Ubivis", layout="centered")

st.title("Relatorio Diario de Marketing")
st.caption("Preencha as metricas do dia para cada campanha ativa.")
st.markdown("---")


# --- Seletor de data ---
data_ref = st.date_input("Data de referencia", value=date.today())
data_ref_str = data_ref.isoformat()

# --- Campanhas ativas ---
df_campanhas = bk.get_campanhas_ativas_com_tipo()

if df_campanhas.empty:
    st.warning("Nenhuma campanha ativa. Cadastre campanhas em Configuracoes.")
    st.stop()

# Campanhas que ja tem relatorio no dia
campanhas_com_relatorio = bk.get_campanhas_com_relatorio(data_ref_str)

# --- Indicador visual ---
st.subheader("Campanhas Ativas")
for _, camp in df_campanhas.iterrows():
    tipo_label = bk.PLATFORM_LABELS.get(camp["tipo_canal"], camp["tipo_canal"])
    ja_preencheu = camp["id_campanha"] in campanhas_com_relatorio
    icone = "✅" if ja_preencheu else "⬜"
    st.markdown(f"{icone} **{camp['nome_campanha']}** ({camp['nome_canal']} — {tipo_label})")

st.markdown("---")

# --- Seletor de campanha ---
opcoes_campanhas = {
    row["nome_campanha"]: row for _, row in df_campanhas.iterrows()
}
campanha_nome = st.selectbox(
    "Selecione a campanha para preencher",
    options=list(opcoes_campanhas.keys())
)

if campanha_nome:
    campanha = opcoes_campanhas[campanha_nome]
    id_campanha = int(campanha["id_campanha"])
    tipo_canal = campanha["tipo_canal"] or "meta_ads"

    existente = bk.get_metrica_diaria(id_campanha, data_ref_str)

    st.subheader(f"Metricas: {campanha_nome}")
    st.caption(f"Canal: {campanha['nome_canal']} | Tipo: {bk.PLATFORM_LABELS.get(tipo_canal, tipo_canal)}")

    if existente:
        st.info("Ja existe registro para esta campanha neste dia. Os campos estao pre-populados para edicao.")

    def _val(campo, default=0):
        if existente:
            return existente.get(campo, default)
        return default

    def _val_float(campo):
        return float(_val(campo, 0.0))

    with st.form(key=f"form_metrica_{id_campanha}"):
        valores = {}

        if tipo_canal == "meta_ads":
            col1, col2 = st.columns(2)
            with col1:
                valores["custo"] = st.number_input("Custo R$ *", min_value=0.0, step=0.01, format="%.2f", value=_val_float("custo"))
                valores["impressoes"] = st.number_input("Impressoes *", min_value=0, step=1, value=_val("impressoes"))
                valores["alcance"] = st.number_input("Alcance (Reach) *", min_value=0, step=1, value=_val("alcance"))
            with col2:
                valores["cliques"] = st.number_input("Cliques (totais) *", min_value=0, step=1, value=_val("cliques"))
                valores["cliques_link"] = st.number_input("Cliques no Link *", min_value=0, step=1, value=_val("cliques_link"))
                valores["leads_form"] = st.number_input("Leads (form nativo) *", min_value=0, step=1, value=_val("leads_form"))

            previews = []
            if valores["impressoes"] > 0:
                previews.append(f"CTR: {bk.calcular_taxa(valores['cliques'], valores['impressoes']):.1f}%")
                previews.append(f"CPM: R$ {bk.calcular_taxa(valores['custo'], valores['impressoes'], 1000):.2f}")
            if valores["cliques"] > 0:
                previews.append(f"CPC: R$ {bk.calcular_taxa(valores['custo'], valores['cliques'], 1):.2f}")
            if valores["leads_form"] > 0:
                previews.append(f"CPL: R$ {bk.calcular_taxa(valores['custo'], valores['leads_form'], 1):.2f}")
            if previews:
                st.caption(" | ".join(previews).replace(".", ","))

        elif tipo_canal == "google_ads":
            col1, col2 = st.columns(2)
            with col1:
                valores["custo"] = st.number_input("Custo R$ *", min_value=0.0, step=0.01, format="%.2f", value=_val_float("custo"))
                valores["impressoes"] = st.number_input("Impressoes *", min_value=0, step=1, value=_val("impressoes"))
                valores["cliques"] = st.number_input("Cliques *", min_value=0, step=1, value=_val("cliques"))
            with col2:
                valores["conversoes"] = st.number_input("Conversoes *", min_value=0, step=1, value=_val("conversoes"))
                valores["impression_share"] = st.number_input("Impression Share (%) *", min_value=0.0, max_value=100.0, step=0.1, format="%.1f", value=_val_float("impression_share"))

            previews = []
            if valores["impressoes"] > 0:
                previews.append(f"CTR: {bk.calcular_taxa(valores['cliques'], valores['impressoes']):.1f}%")
            if valores["cliques"] > 0:
                previews.append(f"CPC: R$ {bk.calcular_taxa(valores['custo'], valores['cliques'], 1):.2f}")
                previews.append(f"Taxa Conv: {bk.calcular_taxa(valores['conversoes'], valores['cliques']):.1f}%")
            if valores["conversoes"] > 0:
                previews.append(f"CPA: R$ {bk.calcular_taxa(valores['custo'], valores['conversoes'], 1):.2f}")
            if previews:
                st.caption(" | ".join(previews).replace(".", ","))

        elif tipo_canal == "linkedin_ads":
            col1, col2 = st.columns(2)
            with col1:
                valores["custo"] = st.number_input("Custo R$ *", min_value=0.0, step=0.01, format="%.2f", value=_val_float("custo"))
                valores["impressoes"] = st.number_input("Impressoes *", min_value=0, step=1, value=_val("impressoes"))
                valores["cliques"] = st.number_input("Cliques *", min_value=0, step=1, value=_val("cliques"))
                valores["leads_form"] = st.number_input("Leads (Lead Gen Form) *", min_value=0, step=1, value=_val("leads_form"))
            with col2:
                valores["aberturas_form"] = st.number_input("Aberturas do Form *", min_value=0, step=1, value=_val("aberturas_form"))
                valores["conclusoes_form"] = st.number_input("Conclusoes do Form *", min_value=0, step=1, value=_val("conclusoes_form"))
                valores["acoes_sociais"] = st.number_input("Acoes Sociais *", min_value=0, step=1, value=_val("acoes_sociais"))

            previews = []
            if valores["impressoes"] > 0:
                previews.append(f"CTR: {bk.calcular_taxa(valores['cliques'], valores['impressoes']):.1f}%")
                previews.append(f"CPM: R$ {bk.calcular_taxa(valores['custo'], valores['impressoes'], 1000):.2f}")
            if valores["cliques"] > 0:
                previews.append(f"CPC: R$ {bk.calcular_taxa(valores['custo'], valores['cliques'], 1):.2f}")
            if valores["leads_form"] > 0:
                previews.append(f"CPL: R$ {bk.calcular_taxa(valores['custo'], valores['leads_form'], 1):.2f}")
            if previews:
                st.caption(" | ".join(previews).replace(".", ","))

        elif tipo_canal == "linkedin_inmail":
            col1, col2 = st.columns(2)
            with col1:
                valores["custo"] = st.number_input("Custo R$ *", min_value=0.0, step=0.01, format="%.2f", value=_val_float("custo"))
                valores["inmail_envios"] = st.number_input("Envios *", min_value=0, step=1, value=_val("inmail_envios"))
            with col2:
                valores["inmail_aberturas"] = st.number_input("Aberturas *", min_value=0, step=1, value=_val("inmail_aberturas"))
                valores["inmail_cliques"] = st.number_input("Cliques *", min_value=0, step=1, value=_val("inmail_cliques"))

            previews = []
            if valores["inmail_envios"] > 0:
                previews.append(f"Open Rate: {bk.calcular_taxa(valores['inmail_aberturas'], valores['inmail_envios']):.1f}%")
                previews.append(f"CPS: R$ {bk.calcular_taxa(valores['custo'], valores['inmail_envios'], 1):.2f}")
            if valores["inmail_aberturas"] > 0:
                previews.append(f"CTR: {bk.calcular_taxa(valores['inmail_cliques'], valores['inmail_aberturas']):.1f}%")
            if previews:
                st.caption(" | ".join(previews).replace(".", ","))

        elif tipo_canal == "cold_email":
            col1, col2 = st.columns(2)
            with col1:
                valores["custo"] = st.number_input("Custo R$ *", min_value=0.0, step=0.01, format="%.2f", value=_val_float("custo"))
                valores["email_enviados"] = st.number_input("Enviados *", min_value=0, step=1, value=_val("email_enviados"))
                valores["email_entregues"] = st.number_input("Entregues *", min_value=0, step=1, value=_val("email_entregues"))
                valores["email_abertos"] = st.number_input("Abertos *", min_value=0, step=1, value=_val("email_abertos"))
            with col2:
                valores["email_respostas"] = st.number_input("Respostas *", min_value=0, step=1, value=_val("email_respostas"))
                valores["email_respostas_positivas"] = st.number_input("Respostas Positivas *", min_value=0, step=1, value=_val("email_respostas_positivas"))
                valores["email_bounces"] = st.number_input("Bounces *", min_value=0, step=1, value=_val("email_bounces"))

            previews = []
            if valores["email_enviados"] > 0:
                taxa_bounce = bk.calcular_taxa(valores["email_bounces"], valores["email_enviados"])
                previews.append(f"Bounce Rate: {taxa_bounce:.1f}%")
                if taxa_bounce > 2:
                    st.warning("Bounce rate acima de 2% — risco para saude do dominio!")
            if valores["email_entregues"] > 0:
                previews.append(f"Open Rate: {bk.calcular_taxa(valores['email_abertos'], valores['email_entregues']):.1f}%")
                previews.append(f"Reply Rate: {bk.calcular_taxa(valores['email_respostas'], valores['email_entregues']):.1f}%")
            if previews:
                st.caption(" | ".join(previews).replace(".", ","))

        else:
            st.error(f"Tipo de canal desconhecido: {tipo_canal}")

        observacao = st.text_area(
            "Observacao (opcional)",
            value=(existente.get("observacao") or "") if existente else ""
        )

        if st.form_submit_button("Salvar Metricas"):
            ok, msg = bk.salvar_metrica_diaria(
                id_campanha=id_campanha,
                data_referencia=data_ref_str,
                tipo_canal=tipo_canal,
                valores=valores,
                observacao=observacao.strip() if observacao else None
            )
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Relatorio Diario de Marketing")
