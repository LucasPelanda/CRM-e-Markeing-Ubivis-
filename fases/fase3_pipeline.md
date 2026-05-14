# Fase 3 — Pipeline (Gestao de Leads)

## Objetivo

Criar a pagina Pipeline.py — o coracao operacional do CRM. Aqui o time visualiza todos os leads, filtra por status/canal/etapa, e ao clicar em um lead abre um dialog com detalhes completos: edicao de dados, atualizacao de etapa, observacoes e exclusao. Pipeline eh verdade, nao desejo (constitution.md, regra 2.2).

## Pre-requisitos

- **Fase 1 completa**: BackEnd.py com todas as funcoes CRM.
- **Fase 2 completa**: pelo menos 3-5 leads cadastrados via FormLead para testar o pipeline.
- Streamlit >= 1.36 instalado (necessario para `@st.dialog`).
- Verificar versao: `python -c "import streamlit; print(streamlit.__version__)"`.
- Se menor que 1.36: `pip install --upgrade streamlit`.

---

## Arquivos a Criar

| Arquivo | Acao | Descricao |
|---|---|---|
| `pages/Pipeline.py` | **Criar** | Pagina principal de gestao de leads com dialog de detalhes |

---

## `pages/Pipeline.py` — Codigo Completo

### Estrutura visual da pagina

```
+------------------------------------------------------------------+
|  Pipeline de Vendas                                               |
+------------------------------------------------------------------+
|  [Total: 12]  [Ativos: 8]  [Fechados: 3]  [Pipeline: R$ 450k]  |
+------------------------------------------------------------------+
|  Grafico barras horizontais por etapa                             |
|  Reuniao Agendada     ████████████ 5                             |
|  Reuniao Tecnica      ██████ 2                                   |
|  Proposta Enviada     ████ 1                                     |
|  Negociacao           ██ 0                                       |
+------------------------------------------------------------------+
|  Filtros: [Status v] [Canal v] [Etapa v]                        |
+------------------------------------------------------------------+
|  Tabela de leads (clique para abrir detalhes)                    |
|  ID | Nome | Empresa | Canal | Etapa | Status | Valor | Data    |
+------------------------------------------------------------------+
```

### Estrutura visual do dialog

```
+------------------------------------------------------------------+
|  Detalhes do Lead                                         [X]    |
+------------------------------------------------------------------+
|  Joao Silva — TechCorp                                           |
|  Canal: LinkedIn | Campanha: SDR Ana                             |
|  Entrada: 2026-03-01 | Ultima atualizacao: 2026-03-05           |
+------------------------------------------------------------------+
|  DADOS DO LEAD                                                    |
|  [Nome: ____] [Empresa: ____]                                    |
|  [Email: ____] [Telefone: ____]                                  |
|  [Valor Estimado: ____]                                          |
|  [Salvar Alteracoes]                                             |
+------------------------------------------------------------------+
|  ETAPA DO PIPELINE                                                |
|  Etapa atual: Reuniao Agendada | Status: Ativo                   |
|  [Mover para etapa: ____v]                                       |
|  [Atualizar Etapa]                                               |
+------------------------------------------------------------------+
|  OBSERVACOES                                                      |
|  [Nova observacao: ________________________]                      |
|  [Adicionar Observacao]                                          |
|                                                                   |
|  [RESUMO DA EMPRESA] — 2026-03-01 10:30:00                      |
|  > Empresa de tecnologia, 50 funcionarios...                     |
|                                                                   |
|  [Nota] — 2026-03-05 14:20:00                                   |
|  > Ligacao realizada, demonstrou interesse...                    |
+------------------------------------------------------------------+
|  ZONA DE PERIGO                                                   |
|  [ ] Confirmo que desejo excluir este lead permanentemente       |
|  [Excluir Lead] (desabilitado ate marcar checkbox)               |
+------------------------------------------------------------------+
```

### Codigo

```python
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

# Filtros em 3 colunas (constitution.md regra 4.2: default "Todos/Todas")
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

# Buscar leads filtrados
df_leads = bk.get_todos_leads(
    status_filtro=filtro_status,
    canal_filtro=filtro_canal,
    etapa_filtro=filtro_etapa
)

if df_leads.empty:
    st.info("Nenhum lead encontrado com os filtros aplicados.")
else:
    st.caption(f"{len(df_leads)} lead(s) encontrado(s)")

    # Preparar colunas para exibicao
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

    # Tabela com selecao de linha (clique para abrir dialog)
    event = st.dataframe(
        df_display,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key="tabela_leads"
    )

    # Detectar lead selecionado na tabela
    if event and event.selection and event.selection.rows:
        idx_selecionado = event.selection.rows[0]
        id_lead_selecionado = int(df_leads.iloc[idx_selecionado]["id_lead"])
        st.session_state["lead_dialog_id"] = id_lead_selecionado


# ============================================================
# 4. DIALOG DE DETALHES DO LEAD
# ============================================================

@st.dialog("Detalhes do Lead", width="large")
def dialog_detalhes_lead(id_lead):
    """
    Dialog completo com:
    - Cabecalho com info do lead
    - Form de edicao de dados basicos
    - Form de atualizacao de etapa (com alerta de retrocesso)
    - Secao de observacoes (append-only)
    - Zona de perigo: exclusao com confirmacao
    """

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
        # Encontrar indice da etapa atual no selectbox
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

    # Form para nova observacao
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

    # Listar observacoes existentes (mais recente primeiro)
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
```

### Notas de implementacao

#### KPI Row
- Usa `get_kpis_crm()` do BackEnd (definido na Fase 1).
- Formatacao brasileira: `R$ 1.234,56` (constitution.md regra 4.3).
- Zero eh valor valido — mostra "0", nao esconde o card.

#### Grafico de barras horizontais
- Usa `get_pipeline_por_etapa()` que garante todas as 4 etapas ativas (mesmo com 0 leads).
- Ordem: Reuniao Agendada no topo, Negociacao embaixo (ordem natural do funil).
- NAO mostra "Fechado" e "Perdido" — essas nao sao etapas ativas.
- Plotly Express com `orientation="h"` e `color_continuous_scale="Blues"`.

#### Filtros
- 3 selectboxes: Status, Canal, Etapa (constitution.md regra 4.2).
- Default sempre "Todos/Todas" — o filtro restringe, nunca esconde por padrao.
- Filtros se combinam: Canal "LinkedIn" + Etapa "Negociacao" = leads do LinkedIn em negociacao.
- A funcao `get_todos_leads()` do BackEnd ja aceita os 3 filtros.

#### Tabela de leads
- `st.dataframe` com `on_select="rerun"` e `selection_mode="single-row"`.
- Ao clicar em uma linha, o `id_lead` vai para `session_state["lead_dialog_id"]`.
- Colunas exibidas: ID, Nome, Empresa, Canal, Etapa, Status, Valor, Data Entrada.
- Valor formatado como `R$ X.XXX,XX`.

#### Dialog (@st.dialog)
- **Requer Streamlit >= 1.36**. O decorator `@st.dialog` substitui `st.experimental_dialog`.
- `width="large"` para dar espaco aos formularios.
- 4 secoes dentro do dialog:
  1. Edicao de dados basicos (nome, empresa, email, telefone, valor)
  2. Atualizacao de etapa com deteccao de retrocesso
  3. Observacoes: nova + lista existente (append-only)
  4. Exclusao com checkbox de confirmacao

#### Logica de retrocesso de etapa
- Constitution.md regra 2.2: "Um lead nunca volta de etapa silenciosamente".
- Se `idx_nova < idx_atual`, mostra warning pedindo que registre o motivo.
- A etapa eh atualizada mesmo assim — o aviso eh informativo, nao bloqueante.
- A funcao `atualizar_etapa_lead()` auto-atualiza o status (Fechado/Perdido/Ativo).

#### Exclusao
- Constitution.md regra 2.7: confirmacao explicita (checkbox + botao).
- Botao desabilitado ate marcar o checkbox.
- Warning explica que CASCADE apaga observacoes.
- Apos exclusao, limpa `session_state` e faz `st.rerun()`.

---

## Criterios de Aceitacao

1. `Pipeline.py` abre sem erros com `layout="wide"`.
2. KPIs no topo mostram valores corretos derivados de `tbl_Leads`.
3. Grafico de barras horizontais mostra 4 etapas ativas (mesmo com 0 leads).
4. Filtro por Status funciona (Todos, Ativo, Fechado, Perdido).
5. Filtro por Canal funciona (Todos + canais cadastrados).
6. Filtro por Etapa funciona (Todas + 6 etapas).
7. Filtros combinam corretamente (ex: LinkedIn + Negociacao).
8. Clicar em lead na tabela abre dialog de detalhes.
9. Dialog mostra cabecalho com nome, empresa, canal, campanha, datas.
10. Editar dados basicos (nome, empresa, email, telefone, valor) salva corretamente.
11. Atualizar etapa para "Fechado" auto-atualiza status para "Fechado".
12. Atualizar etapa para "Perdido" auto-atualiza status para "Perdido".
13. Retroceder etapa mostra warning pedindo justificativa nas observacoes.
14. Adicionar observacao aparece na lista imediatamente (apos rerun).
15. Observacoes ordenadas por data DESC (mais recente primeiro).
16. Primeira observacao (resumo_empresa) aparece com label "[RESUMO DA EMPRESA]".
17. Excluir lead exige checkbox marcado + clique no botao.
18. Apos exclusao, lead desaparece da tabela e observacoes sao apagadas (CASCADE).

---

## Testes Manuais

### Teste 1 — KPIs refletem realidade
1. Cadastrar 3 leads via FormLead com valores R$ 10.000, R$ 20.000, R$ 30.000.
2. Abrir Pipeline.
3. **Esperado:** Total=3, Ativos=3, Fechados=0, Valor Pipeline=R$ 60.000,00.

### Teste 2 — Grafico de pipeline
1. Com 3 leads em "Reuniao Agendada" (default).
2. **Esperado:** Barra de "Reuniao Agendada" mostra 3. Demais etapas mostram 0.
3. Mover 1 lead para "Proposta Enviada" (via dialog).
4. **Esperado:** Reuniao Agendada=2, Proposta Enviada=1.

### Teste 3 — Filtros combinados
1. Cadastrar: 2 leads do LinkedIn, 1 do Meta Ads.
2. Filtro Canal="LinkedIn".
3. **Esperado:** So 2 leads.
4. Filtro Canal="LinkedIn" + Etapa="Reuniao Agendada".
5. **Esperado:** So leads do LinkedIn em Reuniao Agendada.
6. Filtro Status="Todos" + Canal="Todos" + Etapa="Todas".
7. **Esperado:** Todos os leads.

### Teste 4 — Dialog: editar dados basicos
1. Clicar em um lead.
2. Dialog abre com dados corretos pre-preenchidos.
3. Mudar nome de "Maria" para "Maria Silva".
4. Clicar "Salvar Alteracoes".
5. **Esperado:** st.success, tabela atualiza com novo nome.

### Teste 5 — Dialog: atualizar etapa + status automatico
1. Lead em "Reuniao Agendada" (status "Ativo").
2. Mudar para "Fechado".
3. **Esperado:** Etapa = "Fechado", Status = "Fechado", KPI Fechados incrementa.
4. Lead some do grafico de pipeline (so mostra ativos).

### Teste 6 — Dialog: retrocesso de etapa
1. Lead em "Proposta Enviada".
2. Mudar para "Reuniao Agendada" (retrocesso).
3. **Esperado:** Warning "Lead retrocedeu... Registre o motivo nas observacoes."
4. Etapa atualiza normalmente.

### Teste 7 — Dialog: observacoes
1. Abrir dialog de um lead.
2. Primeira observacao mostra "[RESUMO DA EMPRESA]" com o texto do cadastro.
3. Digitar "Reuniao realizada, cliente pediu proposta."
4. Clicar "Adicionar Observacao".
5. **Esperado:** Nova observacao aparece no topo da lista (data mais recente).
6. Tentar adicionar observacao vazia.
7. **Esperado:** st.error("Observacao nao pode ser vazia.").

### Teste 8 — Dialog: exclusao com confirmacao
1. Abrir dialog de um lead.
2. Botao "Excluir Lead" esta desabilitado (cinza).
3. Marcar checkbox "Confirmo que desejo excluir...".
4. Botao habilita. Clicar.
5. **Esperado:** Lead desaparece da tabela. st.success.
6. Verificar no banco: `SELECT * FROM tbl_Observacoes WHERE id_lead = X;` retorna vazio.

### Teste 9 — Pipeline vazio
1. Deletar todos os leads (ou usar banco limpo).
2. Abrir Pipeline.
3. **Esperado:** KPIs todos zero. Mensagem "Nenhum lead ativo no pipeline." no grafico. "Nenhum lead encontrado..." na tabela. Nenhum erro.

---

## Ao Terminar Esta Fase

- O time consegue gerenciar todo o ciclo de vida de um lead: visualizar, filtrar, editar, mover entre etapas, registrar observacoes, fechar, perder e excluir.
- O pipeline reflete a realidade do funil comercial em tempo real.
- Os dados estao prontos para alimentar os dashboards.
- Proximo passo: **Fase 4 — Dashboards (Dashboard CRM + Visao CEO)**.
