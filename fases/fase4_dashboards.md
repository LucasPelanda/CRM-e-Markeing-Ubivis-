# Fase 4 — Dashboards (Dashboard CRM + Visao CEO)

## Objetivo

Reescrever o Dashboard.py com metricas derivadas exclusivamente de `tbl_Leads` (sem lancamentos manuais), e criar a pagina VisaoCEO.py — uma visao read-only para o Paulo enxergar o pipeline em 3 segundos de leitura visual. Metricas derivam da realidade, nao de inputs manuais (constitution.md, regra 2.4).

## Pre-requisitos

- **Fase 1 completa**: BackEnd.py com funcoes `get_kpis_crm()`, `get_leads_por_canal()`, `get_pipeline_por_etapa()`, `get_conversao_por_canal()`, `get_todos_leads()`.
- **Fase 2 completa**: FormLead e Configuracoes funcionando.
- **Fase 3 completa**: Pipeline funcionando com leads cadastrados e movidos entre etapas.
- **Dados no banco**: pelo menos 5-10 leads com etapas variadas e canais diferentes para validar visualmente os dashboards.

---

## Arquivos a Modificar/Criar

| Arquivo | Acao | Descricao |
|---|---|---|
| `Dashboard.py` | **Reescrever** | Dashboard CRM com metricas derivadas de tbl_Leads |
| `pages/VisaoCEO.py` | **Criar** | Visao executiva read-only para o CEO |

---

## 1. `Dashboard.py` — Reescrever Completo

### Objetivo da pagina

Dashboard operacional do time. Mostra KPIs do CRM, distribuicao de leads por canal, funil do pipeline e taxa de conversao por canal. Tudo calculado em tempo real a partir de `tbl_Leads`. Substitui completamente o Dashboard antigo que dependia de `tbl_Lancamentos`.

### Layout

- `layout="wide"` (constitution.md, regra 4.4 — pagina de visualizacao)
- Titulo: "Dashboard Comercial — Ubivis"
- Subtitulo: "Metricas derivadas em tempo real do pipeline de leads"

### Estrutura visual

```
+------------------------------------------------------------------+
|  Dashboard Comercial — Ubivis                                     |
|  Metricas derivadas em tempo real do pipeline de leads            |
+------------------------------------------------------------------+
|  SECAO 1: KPIs CRM                                               |
|  [Total: 15] [Ativos: 10] [Fechados: 3] [Perdidos: 2]          |
|  [Pipeline: R$ 350.000] [Taxa Conversao: 20,0%]                 |
+------------------------------------------------------------------+
|  SECAO 2: Leads por Canal (grafico barras) | SECAO 3: Funil      |
|  LinkedIn ████████ 6                        | Reuniao Ag.  10    |
|  Meta Ads ██████ 4                          | Reuniao Tec.  5    |
|  Cold Email ████ 3                          | Proposta      3    |
|  Organico ██ 2                              | Negociacao    2    |
+------------------------------------------------------------------+
|  SECAO 4: Conversao por Canal (tabela)                           |
|  Canal | Total | Fechados | Taxa Conversao                       |
+------------------------------------------------------------------+
|  SECAO 5: Aviso CPL/CAC (futuro)                                 |
+------------------------------------------------------------------+
```

### Codigo

```python
import streamlit as st
import plotly.express as px
import BackEnd as bk

st.set_page_config(
    page_title="Dashboard Comercial — Ubivis",
    layout="wide"
)

st.title("Dashboard Comercial — Ubivis")
st.caption("Metricas derivadas em tempo real do pipeline de leads.")
st.markdown("---")


# ============================================================
# SECAO 1: KPIs CRM
# ============================================================

kpis = bk.get_kpis_crm()

# Calcular taxa de conversao (constitution.md regra 4.3: 0,0% se vazio, nunca erro)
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
    st.metric("Pipeline Ativo", f"R$ {kpis['valor_pipeline']:,.2f}")
with col6:
    st.metric("Taxa Conversao", f"{taxa_conversao:.1f}%")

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
    # Renomear colunas para exibicao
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

st.subheader("Custos por Canal (CPL / CAC)")
st.info(
    "As metricas de CPL (Custo por Lead) e CAC (Custo de Aquisicao por Cliente) "
    "serao calculadas automaticamente quando os custos mensais por canal forem inseridos. "
    "A estrutura ja esta pronta na tabela tbl_Custos_Canal — basta preencher os dados."
)

# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Dashboard Comercial (CRM)")
```

### Notas de implementacao

#### Diferenca do Dashboard antigo vs novo
- **Antigo**: dependia de `tbl_Lancamentos`, calculava CPL/CPAg/CAC de lancamentos semanais, tinha secoes separadas por canal (Trafego, LinkedIn, Apollo).
- **Novo**: tudo derivado de `tbl_Leads`. Sem lancamentos manuais. KPIs sao contagens e somas diretas do banco. CPL/CAC ficam como "a definir" ate tbl_Custos_Canal ser preenchida.

#### KPIs
- 6 metricas em uma unica row: Total, Ativos, Fechados, Perdidos, Pipeline R$, Taxa Conversao.
- Taxa de conversao = Fechados / Total * 100 (constitution.md regra 2.4).
- Se total = 0, taxa = 0.0% — sem divisao por zero (constitution.md regra 4.3).
- Formatacao brasileira com `R$` e `%`.

#### Leads por Canal
- Grafico de barras horizontais com `px.bar(orientation="h")`.
- Cada canal com cor diferente para distincao visual.
- Se nenhum lead, mostra st.info.

#### Funil Pipeline
- Usa `px.funnel()` — Plotly Express ja suporta nativamente.
- Dados de `get_pipeline_por_etapa()` que garante todas as 4 etapas ativas.
- Mostra apenas leads ativos (sem Fechado/Perdido).

#### Conversao por Canal
- Tabela com: Canal, Total Leads, Fechados, Taxa Conversao %.
- Dados de `get_conversao_por_canal()` (ja calcula a taxa no BackEnd).
- Formatacao de percentual com 1 casa decimal.

#### Aviso CPL/CAC
- `st.info` explicando que a estrutura esta pronta (tbl_Custos_Canal existe).
- Nao inventa numeros — constitution.md regra 2.4: "nunca inventamos numeros".

---

## 2. `pages/VisaoCEO.py` — Visao Executiva (Read-Only)

### Objetivo da pagina

Dar ao Paulo (CEO) uma visao clara e rapida do pipeline. Ele precisa responder 4 perguntas em 3 segundos de leitura visual (constitution.md, regra 2.5):

1. "Quantos deals temos no pipeline?"
2. "Quanto vale o pipeline ativo?"
3. "Qual canal esta performando melhor?"
4. "Tem algum deal travado em alguma etapa?"

**Regras especificas (constitution.md regra 2.5):**
- Read-only: nao edita, nao deleta, nao cadastra.
- Mostra metricas agregadas: pipeline total, conversao, distribuicao por canal.
- Mostra leads ativos com info de negocio (empresa, etapa, valor).
- NAO mostra email, telefone ou observacoes — sao detalhes operacionais.

### Layout

- `layout="wide"` (constitution.md, regra 4.4 — pagina de visualizacao)
- Titulo: "Visao CEO — Pipeline Ubivis"
- Subtitulo: "Visao executiva do pipeline comercial"

### Estrutura visual

```
+------------------------------------------------------------------+
|  Visao CEO — Pipeline Ubivis                                      |
|  Visao executiva do pipeline comercial                            |
+------------------------------------------------------------------+
|  HEADER: 4 KPIs grandes                                          |
|  [Total Leads: 15]  [Pipeline: R$ 350k]                         |
|  [Fechados: 3]      [Conversao: 20,0%]                          |
+------------------------------------------------------------------+
|  CANAIS (lado a lado)                                             |
|  Grafico de pizza/barras    |  Tabela conversao por canal        |
|  por canal                  |  Canal | Total | Fechados | Taxa   |
+------------------------------------------------------------------+
|  FUNIL POR ETAPA                                                  |
|  Grafico funil horizontal                                         |
+------------------------------------------------------------------+
|  LEADS ATIVOS NO PIPELINE                                         |
|  Empresa | Nome | Canal | Etapa | Valor | Data Entrada           |
|  (sem email, telefone ou observacoes)                             |
+------------------------------------------------------------------+
```

### Codigo

```python
import streamlit as st
import plotly.express as px
import BackEnd as bk

st.set_page_config(
    page_title="Visao CEO — Ubivis",
    layout="wide"
)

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
    st.metric("Pipeline Ativo", f"R$ {kpis['valor_pipeline']:,.2f}")
with col3:
    st.metric("Deals Fechados", kpis["fechados"])
with col4:
    st.metric("Taxa de Conversao", f"{taxa_conversao:.1f}%")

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
            hole=0.4  # Donut chart — mais limpo visualmente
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

    # Formatar valor
    df_ceo["valor_estimado"] = df_ceo["valor_estimado"].apply(
        lambda v: f"R$ {v:,.2f}"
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


# --- Rodape ---
st.markdown("---")
st.caption("Ubivis — Visao CEO (read-only)")
```

### Notas de implementacao

#### Read-only
- A pagina inteira NAO tem nenhum formulario, botao de acao, ou campo editavel.
- Nao tem filtros — o CEO ve tudo de uma vez. Se o pipeline crescer muito, podemos adicionar filtros no futuro, mas por enquanto simplicidade prevalece.

#### KPIs do Header
- 4 metricas que respondem as 4 perguntas da constitution.md:
  - "Quantos deals temos?" → Total de Leads
  - "Quanto vale?" → Pipeline Ativo R$
  - "Quantos fechamos?" → Deals Fechados
  - "Qual a eficiencia?" → Taxa de Conversao %

#### Canais — Grafico de pizza (donut)
- Para a VisaoCEO usamos `px.pie(hole=0.4)` (donut chart) ao inves de barras.
- Donut eh mais visual para proporcoes — o CEO quer ver "qual canal domina", nao comparar numeros absolutos.
- `textinfo="label+value+percent"` mostra o nome do canal, quantidade e percentual.
- No Dashboard operacional usamos barras (mais adequado para o time comparar numeros).

#### Tabela de conversao
- Mesma funcao `get_conversao_por_canal()` usada no Dashboard.
- Mostra: Canal, Total Leads, Fechados, Taxa %.
- Taxa formatada com 1 casa decimal.

#### Funil
- Mesmo `px.funnel()` do Dashboard — consistencia visual.
- Mostra as 4 etapas ativas. "Tem algum deal travado?" — se uma etapa tem muitos leads parados, fica visivel.

#### Tabela de leads ativos
- Usa `get_todos_leads(status_filtro="Ativo")`.
- Colunas exibidas: Empresa, Contato, Canal, Etapa, Valor Estimado, Data Entrada.
- **NAO mostra**: email, telefone, observacoes (constitution.md regra 2.5).
- Empresa vem antes do nome do contato — para o CEO, a empresa eh mais relevante.
- Ordenado por data de entrada DESC (mais recente primeiro).

---

## Criterios de Aceitacao

### Dashboard.py
1. Abre sem erros com `layout="wide"`.
2. KPIs mostram: Total, Ativos, Fechados, Perdidos, Pipeline R$, Taxa Conversao.
3. Leads por Canal: grafico de barras horizontais com todos os canais que tem leads.
4. Funil Pipeline: grafico funnel com 4 etapas ativas (mesmo com 0 leads).
5. Conversao por Canal: tabela com Canal, Total, Fechados, Taxa %.
6. Aviso CPL/CAC: st.info explicando que sera calculado quando custos forem inseridos.
7. Dashboard vazio (sem leads): todos os KPIs mostram 0, graficos mostram st.info, taxa = 0.0%.
8. Nao depende de nenhuma funcao do BackEnd antigo (sem lancamentos).

### VisaoCEO.py
9. Abre sem erros com `layout="wide"`.
10. Header: 4 KPIs — Total Leads, Pipeline R$, Fechados, Taxa Conversao.
11. Canais: grafico donut + tabela de conversao lado a lado.
12. Funil: grafico funnel com etapas do pipeline.
13. Tabela de leads ativos: mostra Empresa, Contato, Canal, Etapa, Valor, Data.
14. Tabela NAO mostra email, telefone ou observacoes.
15. Pagina inteira eh read-only: nenhum botao, form, input ou acao editavel.
16. Com banco vazio: KPIs todos 0, mensagens informativas, zero erros.

---

## Testes Manuais

### Teste 1 — Dashboard com dados
1. Ter pelo menos 5 leads cadastrados com canais e etapas variados.
2. Abrir `streamlit run Dashboard.py`.
3. **Esperado:**
   - KPIs refletem os leads do banco.
   - Grafico de barras mostra canais com leads.
   - Funil mostra distribuicao por etapa.
   - Tabela de conversao mostra taxas corretas.

### Teste 2 — Dashboard vazio
1. Rodar `python init_db.py` para banco limpo (sem leads).
2. Abrir Dashboard.
3. **Esperado:**
   - Total=0, Ativos=0, Fechados=0, Perdidos=0, Pipeline=R$ 0,00, Taxa=0,0%.
   - Graficos mostram st.info (nenhum lead).
   - Tabela de conversao mostra st.info.
   - NENHUM erro de divisao por zero ou excecao.

### Teste 3 — VisaoCEO com dados
1. Ter leads variados no banco.
2. Abrir VisaoCEO.
3. **Esperado:**
   - Header com 4 KPIs corretos.
   - Donut chart mostra proporcao por canal.
   - Tabela de conversao ao lado.
   - Funil mostra etapas.
   - Tabela de leads ativos mostra apenas Empresa, Contato, Canal, Etapa, Valor, Data.

### Teste 4 — VisaoCEO: verificar ausencia de dados operacionais
1. Abrir VisaoCEO.
2. Verificar tabela de leads ativos.
3. **Esperado:** NAO ha coluna de Email, Telefone, ou Observacoes.
4. NAO ha nenhum botao, link ou form na pagina inteira.

### Teste 5 — VisaoCEO vazia
1. Banco limpo.
2. Abrir VisaoCEO.
3. **Esperado:** KPIs todos 0. Mensagens informativas. Zero erros.

### Teste 6 — Consistencia entre Dashboard e VisaoCEO
1. Abrir Dashboard e VisaoCEO em abas separadas.
2. **Esperado:**
   - Total de Leads identico em ambos.
   - Pipeline R$ identico em ambos.
   - Fechados identico em ambos.
   - Taxa de conversao identica em ambos.
   - Funil identico em ambos.

### Teste 7 — KPIs batem com tbl_Leads
1. No terminal: `python -c "import BackEnd as bk; print(bk.get_kpis_crm())"`.
2. Comparar com os KPIs exibidos no Dashboard e na VisaoCEO.
3. **Esperado:** Numeros identicos.

### Teste 8 — Taxa de conversao com cenarios
1. Cadastrar 10 leads, fechar 2.
2. **Esperado:** Taxa = 20.0% (2/10 * 100).
3. Fechar mais 1 lead.
4. **Esperado:** Taxa = 30.0% (3/10 * 100).
5. Marcar 1 lead como Perdido.
6. **Esperado:** Taxa = 30.0% (3/10 * 100 — perdido conta no total mas nao muda fechados).

### Teste 9 — Navegacao completa do sistema
1. Cadastrar lead no FormLead.
2. Ver lead aparecer no Pipeline.
3. Mover lead para "Proposta Enviada" no Pipeline.
4. Verificar que Dashboard atualiza (etapa muda no funil).
5. Verificar que VisaoCEO mostra o lead na etapa correta.
6. Fechar o lead no Pipeline (etapa "Fechado").
7. Verificar que lead some da tabela de ativos na VisaoCEO.
8. Verificar que KPI "Fechados" incrementa em Dashboard e VisaoCEO.
9. **Esperado:** Fluxo completo sem erros — dados consistentes em todas as paginas.

---

## Ao Terminar Esta Fase

### O sistema esta completo. Recapitulando o que funciona:

| Pagina | Funcao | Status |
|---|---|---|
| `init_db.py` | Cria banco com 5 tabelas + canais iniciais | Fase 1 |
| `BackEnd.py` | Todas as funcoes CRM (leitura + escrita) | Fase 1 |
| `pages/FormLead.py` | Cadastrar novo lead (< 60s) | Fase 2 |
| `pages/Configuracoes.py` | Gerenciar canais e campanhas | Fase 2 |
| `pages/Pipeline.py` | Visualizar/editar/mover leads + dialog detalhes | Fase 3 |
| `Dashboard.py` | Dashboard operacional com KPIs derivados | Fase 4 |
| `pages/VisaoCEO.py` | Visao executiva read-only | Fase 4 |

### Arquivos deletados (Fase 1):
- `pages/FormColdEmail.py`
- `pages/FormLinkedin.py`
- `pages/FormTrafego.py`

### Regras da constitution.md atendidas:
- 2.1: Lead eh sagrado — formulario simples, campos obrigatorios validados.
- 2.2: Pipeline eh verdade — etapas fixas, retrocesso alertado.
- 2.3: Observacoes contam a historia — append-only, resumo obrigatorio.
- 2.4: Metricas derivam da realidade — tudo calculado de tbl_Leads.
- 2.5: CEO ve tudo mas so o necessario — VisaoCEO read-only, sem dados operacionais.
- 2.6: Canal e campanha sao organizadores — exclusao bloqueada com dependencias.
- 2.7: Exclusao eh irreversivel e consciente — checkbox + botao + warning.
- 3.1: Apenas Streamlit, Plotly, Pandas, NumPy, SQLite3.
- 3.2: Padroes respeitados — (bool, str) para escrita, DataFrame para leitura.
- 4.1: Feedback imediato — st.success/error/warning em toda acao.
- 4.2: Filtros no Pipeline — Status, Canal, Etapa.
- 4.3: Formatacao brasileira — R$, %, zeros validos.
- 4.4: Layout wide para dashboards, centered para formularios.

### Nao implementado (conforme constitution.md secao 7 — Visao de Futuro):
- Resumo por IA
- CPL/CAC automatico (estrutura pronta em tbl_Custos_Canal)
- Notificacoes de leads parados
- Export PDF
- Integracao WhatsApp
- Controle de acesso
- Motivo de perda categorizado
