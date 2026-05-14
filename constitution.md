# Constituição Ubivis CRM

> Este documento define as regras de negócio, princípios de desenvolvimento e a mentalidade que guia cada linha de código do Ubivis. Toda decisão de produto e código deve passar pelo filtro desta constituição.

---

## 1. Mentalidade Fundadora

### O Código Serve a Venda
O Ubivis não é um software. É uma arma comercial. Cada tela, cada botão, cada métrica existe por um único motivo: **fazer o time vender mais e o CEO enxergar com clareza o que está acontecendo**. Se uma funcionalidade não ajuda a vender ou a tomar uma decisão, ela não deveria existir.

### Duas Perguntas Antes de Qualquer Feature
1. **"Isso ajuda o SDR a fechar mais rápido?"** — Se sim, prioriza.
2. **"Isso dá visibilidade pro Paulo tomar uma decisão?"** — Se sim, prioriza.
3. Se a resposta for "não" para ambas, não faz.

---

## 2. Regras de Negócio

### 2.1 — O Lead é Sagrado
- **Nenhum lead pode ser perdido por falha do sistema.** O formulário de cadastro deve ser simples o suficiente para que o SDR consiga registrar um lead em menos de 60 segundos.
- Todo lead entra no pipeline com etapa obrigatória. Não existe lead sem etapa.
- Todo lead tem uma origem (canal). Se não sabe de onde veio, marca como "Orgânico" — mas nunca fica sem canal.
- Todo lead deve ter pelo menos uma observação ao ser criado: o resumo da empresa. Isso garante contexto mínimo para qualquer pessoa do time que pegar aquele lead.

### 2.2 — Pipeline é Verdade, Não Desejo
- A etapa do lead reflete **onde ele realmente está**, não onde gostaríamos que estivesse.
- As etapas são fixas e em ordem:
  1. **Reunião Agendada** — primeiro contato marcado
  2. **Reunião Técnica/Validação** — aprofundamento técnico, descoberta de dor
  3. **Proposta Enviada** — proposta formal entregue ao decisor
  4. **Negociação** — discussão ativa de termos, preço, escopo
  5. **Fechado** — contrato assinado, deal ganho
  6. **Perdido** — deal morreu (registrar motivo nas observações)
- Um lead **nunca volta de etapa** silenciosamente. Se precisa retroceder, deve ser registrado com observação explicando o motivo.
- Lead "Perdido" não é vergonha — é dado. Perder rápido é melhor que arrastar um deal morto no pipeline.

### 2.3 — Observações Contam a História
- Cada observação é um registro imutável. Não se edita, não se deleta. O histórico é sagrado.
- A primeira observação é sempre o **resumo da empresa** — quem são, o que fazem, tamanho, contexto. Futuramente será gerado por IA, mas hoje é preenchido manualmente.
- Boas observações respondem: "Se eu saísse da empresa hoje e outra pessoa pegasse esse lead amanhã, ela teria contexto suficiente para dar continuidade?"
- Observações são append-only por design. Isso cria confiança no histórico e evita manipulação de dados retroativamente.

### 2.4 — Métricas Derivam da Realidade
- **Não existem inputs manuais de métricas.** Nada de "quantos leads geramos essa semana?" preenchido na mão.
- Toda métrica é calculada em tempo real a partir dos leads cadastrados:
  - Total de leads por canal = COUNT de tbl_Leads agrupado por canal
  - Taxa de conversão = Leads com status "Fechado" / Total de leads
  - Valor do pipeline = SUM de valor_estimado onde status = "Ativo"
  - Leads por etapa = COUNT agrupado por etapa_atual
- Quando os custos mensais forem inseridos (futuro), CPL e CAC serão calculados automaticamente. Até lá, essas métricas ficam como "a definir" — nunca inventamos números.

### 2.5 — O CEO Vê Tudo, Mas Só o Necessário
- A visão do CEO (VisaoCEO) é **read-only**. Ele não edita, não deleta, não cadastra.
- Mostra métricas agregadas: pipeline total, conversão, distribuição por canal.
- Mostra leads ativos com informações de negócio (empresa, etapa, valor). **Não mostra** email, telefone ou observações — esses são detalhes operacionais.
- A visão do CEO deve responder em 3 segundos de leitura visual:
  - "Quantos deals temos no pipeline?"
  - "Quanto vale o pipeline ativo?"
  - "Qual canal está performando melhor?"
  - "Tem algum deal travado em alguma etapa?"

### 2.6 — Canal e Campanha São Organizadores, Não Burocracia
- Canais existem para saber **de onde veio o lead**. Só isso.
- Campanhas existem para saber **qual ação específica gerou o lead**. São opcionais — nem todo lead vem de uma campanha específica.
- Não criar canais ou campanhas sem necessidade. Cada canal/campanha extra é mais complexidade no filtro e menos clareza no dashboard.
- Excluir canal ou campanha com leads vinculados é **bloqueado pelo sistema**. Dados históricos são inegociáveis.

### 2.7 — Exclusão é Irreversível e Consciente
- Deletar um lead exige confirmação explícita (checkbox + botão). Não existe "desfazer".
- O CASCADE apaga as observações junto. O usuário precisa saber disso antes de confirmar.
- Na dúvida entre deletar e marcar como "Perdido", **sempre prefira "Perdido"**. Um lead perdido ainda é dado. Um lead deletado é nada.

---

## 3. Princípios de Código

### 3.1 — Simplicidade Acima de Tudo
- Usamos **apenas** as bibliotecas já utilizadas: Streamlit, Plotly Express, Pandas, NumPy, SQLite3.
- Não adicionar dependências novas. Se não dá pra fazer com o que temos, simplifica o requisito.
- Código legível vale mais que código "elegante". Se um estagiário não entende o que a função faz em 30 segundos, a função está complexa demais.
- Funções do BackEnd retornam sempre `(bool, str)` para escrita e `DataFrame` ou `dict` para leitura. Sem exceções, sem variações.

### 3.2 — Padrões São Lei
- Todo formulário segue a mesma estrutura: `st.set_page_config` → carregar dados → `st.form` → handler de submit.
- Toda função de escrita no BackEnd: abre conexão, executa query, retorna `(True, "Sucesso")` ou `(False, "Erro: ...")`.
- Toda função de leitura: usa `_run_query_to_df()` e retorna DataFrame. Não inventa outro formato.
- Nomes de tabelas: `tbl_NomeNoSingular` (ex: `tbl_Leads`, `tbl_Observacoes`).
- Nomes de funções: `verbo_substantivo` em português (ex: `salvar_lead`, `get_todos_leads`, `deletar_canal`).

### 3.3 — SQLite é Suficiente
- Não precisamos de PostgreSQL, MySQL ou qualquer banco externo enquanto o time for pequeno (< 10 usuários simultâneos).
- Foreign keys sempre ativadas (`PRAGMA foreign_keys = ON`).
- `ON DELETE CASCADE` onde faz sentido (observações dependem de leads).
- Validação de dados no código Python, não no SQLite. O banco armazena, o código valida.

### 3.4 — Denormalização Quando Faz Sentido
- `origem_canal` em `tbl_Leads` é denormalizado de propósito. Evita JOIN em toda query de listagem.
- Se uma query precisa de 3+ JOINs para funcionar, provavelmente o schema precisa de um campo denormalizado.
- Denormalizar para leitura, normalizar para escrita. Leads são lidos 100x mais do que escritos.

### 3.5 — Não Otimizar Antes da Hora
- 100 leads? SQLite sem índice roda em milissegundos.
- 1.000 leads? Ainda roda sem problema.
- 10.000 leads? Aí sim pensamos em índices e cache.
- Não adicionar complexidade para problemas que não existem. O código que funciona hoje é mais valioso que o código "preparado pro futuro" que nunca chega.

---

## 4. Regras de Interface

### 4.1 — Feedback Imediato
- Toda ação do usuário recebe feedback visual: `st.success`, `st.error`, ou `st.warning`.
- Nunca deixar o usuário sem saber se a ação funcionou ou não.
- Após qualquer modificação (salvar, atualizar, deletar), a tela atualiza automaticamente (`st.rerun()`).

### 4.2 — Filtros São Poder
- Toda tabela de leads deve ter filtros por: Status, Canal e Etapa.
- O padrão é "Todos/Todas" — o filtro restringe, nunca esconde por padrão.
- Filtros não se combinam de forma exclusiva. Canal "LinkedIn" + Etapa "Negociação" = leads do LinkedIn que estão em negociação.

### 4.3 — Números Contam Histórias
- Métricas sempre com formatação brasileira: `R$ 1.234,56` para valores, `12,5%` para percentuais.
- Zero é um número válido. Se não tem leads, mostra "0" — não mostra "N/A" ou esconde o card.
- Taxa de conversão com pipeline vazio = `0,0%`, não erro ou divisão por zero.

### 4.4 — Layout Wide para Trabalho, Centered para Formulários
- Páginas de visualização (Dashboard, Pipeline, VisaoCEO): `layout="wide"`.
- Páginas de formulário (FormLead, Configurações): `layout="centered"`.
- Isso respeita o fluxo natural: dashboards precisam de espaço, formulários precisam de foco.

---

## 5. Regras de Prioridade

Quando houver conflito entre funcionalidades, priorize nesta ordem:

1. **Integridade dos dados** — Nunca perder ou corromper dados de leads.
2. **Visibilidade do CEO** — Paulo precisa enxergar o pipeline a qualquer momento.
3. **Velocidade do SDR** — O time precisa cadastrar e atualizar leads rápido.
4. **Beleza visual** — Interface limpa é importante, mas vem depois da funcionalidade.
5. **Performance** — Otimização só quando necessário. Funcionar > funcionar rápido.

---

## 6. O que Este Sistema NÃO É

- **Não é um CRM completo.** Não tem automação de emails, integração com calendário, scoring automático de leads, ou chatbot. É um pseudo-CRM focado em visibilidade e controle.
- **Não é um sistema de marketing.** Não rastreia impressões, cliques, ou métricas de topo de funil. As métricas começam quando o lead entra no pipeline (reunião agendada).
- **Não é multi-tenant.** Todos os usuários veem tudo. Não existe controle de acesso por papel (ainda).
- **Não substitui um CRM profissional a longo prazo.** É uma ferramenta de transição que resolve o problema de hoje: dar visibilidade ao pipeline e padronizar o processo comercial.

---

## 7. Visão de Futuro (Não Implementar Agora)

Registrado aqui para contexto, mas **nada disso deve ser implementado no momento**:

- Resumo da empresa gerado por IA automaticamente ao cadastrar um lead.
- Custos mensais por canal → cálculo automático de CPL e CAC.
- Notificações de leads parados em uma etapa por mais de X dias.
- Export de relatórios em PDF para reuniões de board.
- Integração com WhatsApp para notificar o SDR sobre leads novos.
- Controle de acesso: CEO vê tudo, SDR vê só seus leads.
- Motivo de perda categorizado (preço, timing, concorrência, sem budget, etc).

---

*Esta constituição deve ser lida por qualquer pessoa (humana ou IA) que for escrever código para o Ubivis. Se uma decisão de código contradiz este documento, o documento prevalece.*
