# Fase 2 — Entrada de Dados (FormLead + Configuracoes)

## Objetivo

Criar as duas paginas que alimentam o sistema: `FormLead.py` para cadastrar leads individuais no CRM, e `Configuracoes.py` para gerenciar canais e campanhas. Sem estas paginas, nao entra dado nenhum no sistema.

## Pre-requisitos

- **Fase 1 completa**: banco de dados com 5 tabelas criado, BackEnd.py com todas as funcoes CRM funcionando.
- `python init_db.py` executado com sucesso.
- Formularios antigos deletados.

---

## Arquivos a Criar

| Arquivo | Acao | Descricao |
|---|---|---|
| `pages/FormLead.py` | **Criar** | Formulario de cadastro de novo lead |
| `pages/Configuracoes.py` | **Criar** | Gestao de canais e campanhas |

---

## 1. `pages/FormLead.py` — Cadastrar Novo Lead

### Objetivo da pagina

Formulario unico para o SDR cadastrar um lead em menos de 60 segundos (constitution.md, regra 2.1). Todo lead entra com etapa obrigatoria, canal de origem e resumo da empresa.

### Layout

- `layout="centered"` (constitution.md, regra 4.4)
- Titulo: "Cadastrar Novo Lead"
- Subtitulo com instrucao: "Preencha os dados do lead. Campos com * sao obrigatorios."

### Campos do formulario

Usar `st.form(key="form_novo_lead")`:

| Campo | Widget | Obrigatorio | Layout | Notas |
|---|---|---|---|---|
| Nome | `st.text_input` | Sim* | col1 (2 colunas) | Nome do contato |
| Empresa | `st.text_input` | Sim* | col2 (2 colunas) | Nome da empresa |
| Email | `st.text_input` | Nao | col1 (2 colunas) | - |
| Telefone | `st.text_input` | Nao | col2 (2 colunas) | - |
| Canal de Origem | `st.selectbox` | Sim* | col1 (2 colunas) | Alimentado por `get_canais_dict()` |
| Campanha | `st.selectbox` | Nao | col2 (2 colunas) | Filtrada por canal. Opcao "Nenhuma" como default |
| Etapa Inicial | `st.selectbox` | Sim | largura total | Default: "Reuniao Agendada". Opcoes: apenas etapas ativas |
| Data de Entrada | `st.date_input` | Sim | col1 (2 colunas) | Default: hoje |
| Valor Estimado | `st.number_input` | Nao | col2 (2 colunas) | R$, min 0, step 1000, default 0 |
| Resumo da Empresa | `st.text_area` | Sim* | largura total | Placeholder explicando o que escrever |

### Logica de filtragem dinamica da campanha

O campo "Campanha" deve atualizar quando o canal muda. Como estamos dentro de `st.form`, a filtragem nao pode ser reativa. Solucao: carregar todas as campanhas antes do form e filtrar no handler de submit.

**Alternativa mais simples (recomendada):** Colocar o selectbox de Canal FORA do form (antes dele), e o resto dentro. Isso permite usar `st.session_state` para filtrar campanhas dinamicamente.

### Codigo da pagina

```python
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
            st.rerun()  # Limpar formulario
        else:
            st.error(mensagem)
```

### Notas de implementacao

- O canal fica FORA do `st.form` para permitir filtragem dinamica das campanhas. Quando o usuario muda o canal, a pagina faz rerun e as campanhas atualizam.
- Validacao no Python, nao no banco (constitution.md, regra 3.3).
- Apos salvar com sucesso, `st.rerun()` limpa o formulario (constitution.md, regra 4.1).
- O `resumo_empresa` eh salvo como observacao tipo `resumo_empresa` automaticamente pela funcao `salvar_lead()` do BackEnd.

---

## 2. `pages/Configuracoes.py` — Gestao de Canais e Campanhas

### Objetivo da pagina

Permitir ao usuario gerenciar canais e campanhas sem tocar no banco diretamente. Proteger dados historicos: nao permitir excluir canais/campanhas com dependencias.

### Layout

- `layout="centered"` (constitution.md, regra 4.4)
- Titulo: "Configuracoes"
- Duas tabs: "Canais" e "Campanhas"

### Codigo da pagina

```python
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
        st.dataframe(
            df_campanhas[["nome_campanha", "nome_canal", "publico_alvo", "status"]],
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
                            novo_status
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
                        data_fim=data_fim.isoformat() if data_fim else None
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
```

### Notas de implementacao

- Tab Canais: lista todos os canais com botoes de renomear e excluir inline.
- Tab Campanhas: tabela resumo + selectbox para editar/excluir + form para adicionar.
- Exclusao de canal bloqueada se tiver leads OU campanhas vinculadas (constitution.md, regra 2.6).
- Exclusao de campanha bloqueada se tiver leads vinculados (constitution.md, regra 2.6).
- Todo feedback com `st.success`, `st.error`, `st.warning` (constitution.md, regra 4.1).
- `st.rerun()` apos qualquer modificacao.

---

## Criterios de Aceitacao

1. `FormLead.py` abre sem erros no Streamlit.
2. Cadastrar lead com todos os campos obrigatorios (nome, empresa, resumo) funciona — lead aparece no banco.
3. Cadastrar lead sem nome ou empresa mostra erro de validacao (nao salva).
4. Cadastrar lead sem resumo da empresa mostra erro de validacao.
5. Selecionar canal filtra campanhas no dropdown.
6. Selecionar "Nenhuma" como campanha funciona (id_campanha = NULL no banco).
7. Apos salvar, formulario limpa (st.rerun).
8. `Configuracoes.py` abre sem erros.
9. Adicionar novo canal aparece na lista e no dropdown do FormLead.
10. Renomear canal funciona e persiste.
11. Excluir canal sem dependencias funciona.
12. Excluir canal com leads vinculados mostra erro.
13. Adicionar campanha vinculada a um canal funciona.
14. Excluir campanha com leads vinculados mostra erro.
15. Editar nome/publico/status de campanha funciona.

---

## Testes Manuais

### Teste 1 — Cadastrar lead completo
1. Abrir `streamlit run Dashboard.py` (vai dar erro, mas as pages funcionam no menu lateral).
   - Alternativa: `streamlit run pages/FormLead.py`
2. Selecionar canal "LinkedIn".
3. Preencher: Nome="Maria Costa", Empresa="Acme Corp", Email="maria@acme.com".
4. Preencher Resumo: "Empresa de SaaS B2B, 200 funcionarios, buscam solucao de automacao".
5. Clicar "Salvar Lead".
6. **Esperado:** `st.success("Lead salvo com sucesso!")`, formulario limpa.
7. Verificar no banco: `SELECT * FROM tbl_Leads;` e `SELECT * FROM tbl_Observacoes;`.

### Teste 2 — Validacao de campos obrigatorios
1. Tentar salvar lead sem nome.
2. **Esperado:** `st.error("Nome eh obrigatorio.")`.
3. Tentar salvar lead sem resumo da empresa.
4. **Esperado:** `st.error("Resumo da Empresa eh obrigatorio.")`.

### Teste 3 — Filtragem de campanhas
1. Criar campanha "SDR Ana" vinculada ao canal "LinkedIn" (na pagina Configuracoes).
2. No FormLead, selecionar canal "LinkedIn".
3. **Esperado:** Dropdown de campanhas mostra "Nenhuma" e "SDR Ana".
4. Selecionar canal "Meta Ads".
5. **Esperado:** Dropdown mostra apenas "Nenhuma" (nenhuma campanha de Meta Ads).

### Teste 4 — Configuracoes: canais
1. Adicionar canal "Indicacao".
2. **Esperado:** Aparece na lista de canais.
3. Renomear para "Indicacao Parceiros".
4. **Esperado:** Nome atualizado na lista.
5. Excluir "Indicacao Parceiros" (sem leads vinculados).
6. **Esperado:** Removido da lista.

### Teste 5 — Configuracoes: protecao de exclusao
1. Cadastrar um lead com canal "LinkedIn".
2. Ir em Configuracoes > Canais.
3. Tentar excluir "LinkedIn".
4. **Esperado:** Erro "Nao eh possivel excluir: X lead(s) vinculado(s) a este canal."

### Teste 6 — Campanha completa
1. Configuracoes > Campanhas > Adicionar: "Google Ads - Q1 2026", canal "Google Ads", publico "Empresas mid-market".
2. **Esperado:** Aparece na tabela de campanhas.
3. Editar status para "Pausada".
4. **Esperado:** Status atualizado.
5. Ir no FormLead > Selecionar canal "Google Ads".
6. **Esperado:** Campanha "Google Ads - Q1 2026" NAO aparece (status Pausada, nao Ativa).

---

## Ao Terminar Esta Fase

- O SDR consegue cadastrar leads pelo FormLead.
- Canais e campanhas podem ser gerenciados sem tocar no banco.
- Os dados estao entrando corretamente em `tbl_Leads` e `tbl_Observacoes`.
- Proximo passo: **Fase 3 — Pipeline (visualizacao e gestao de leads)**.
