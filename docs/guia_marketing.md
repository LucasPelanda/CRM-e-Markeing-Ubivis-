# Guia de Preenchimento e Uso — Marketing Ubivis

## Visao Geral

O modulo de Marketing do CRM Ubivis conecta dados de campanhas de midia paga ao pipeline de vendas B2B. O objetivo principal e responder: **"Quantas reunioes cada campanha esta gerando e a que custo?"**

O fluxo e simples:
1. Voce preenche metricas diarias (~10 min/dia) no **Relatorio Diario**
2. O dashboard **Marketing** calcula tudo automaticamente

---

## 1. Configuracao Inicial (Configuracoes)

Antes de preencher qualquer metrica, configure canais e campanhas.

### 1.1 Canais

Canais sao as origens de trafego (Meta Ads, Google Ads, LinkedIn, etc). Os canais ja vem pre-cadastrados. So adicione novos se necessario.

### 1.2 Campanhas

Para cada campanha ativa, cadastre:

| Campo | Obrigatorio | Descricao |
|-------|-------------|-----------|
| Nome da Campanha | Sim | Nome identificavel (ex: "CP01 - Trafego Site") |
| Canal | Sim | Canal de origem (Meta Ads, Google Ads, etc) |
| Tipo de Canal | Sim | Define quais metricas aparecem no formulario diario |
| Publico-alvo | Nao | Descricao do publico (ex: "CTOs SaaS Brasil") |
| Data Inicio/Fim | Nao | Periodo da campanha |

**Tipos de Canal disponiveis:**

| Tipo | Quando usar |
|------|-------------|
| Meta Ads (Facebook/Instagram) | Campanhas no Facebook Ads ou Instagram Ads |
| Google Ads | Campanhas no Google Ads (Search, Display, YouTube) |
| LinkedIn Ads | Campanhas pagas no LinkedIn Campaign Manager |
| LinkedIn InMail | Campanhas de Sponsored InMail / Message Ads |
| Cold Email | Sequencias de cold email (Apollo, Instantly, etc) |

**IMPORTANTE:** O tipo de canal determina quais campos aparecem no Relatorio Diario. Se o tipo estiver errado, voce vai preencher metricas erradas.

---

## 2. Preenchimento Diario (Relatorio Diario)

Acesse a pagina **Relatorio Diario** todo dia util, idealmente no final do dia ou no dia seguinte.

### 2.1 Como preencher

1. Selecione a **data de referencia** (default: hoje)
2. Veja o indicador visual de quais campanhas ja foram preenchidas (check verde) ou nao (quadrado vazio)
3. Selecione a campanha no dropdown
4. Preencha os campos — copie os numeros direto do painel da plataforma
5. Clique **Salvar Metricas**
6. Repita para cada campanha ativa

Se voce ja preencheu uma campanha no dia, os campos vem pre-populados para edicao.

### 2.2 Campos por Plataforma

#### Meta Ads (Facebook/Instagram)

| Campo | De onde copiar | Exemplo |
|-------|---------------|---------|
| Custo R$ | Coluna "Valor gasto" no Ads Manager | 150,00 |
| Impressoes | Coluna "Impressoes" | 12.500 |
| Alcance (Reach) | Coluna "Alcance" | 8.200 |
| Cliques (totais) | Coluna "Cliques (todos)" — inclui curtidas, comentarios | 350 |
| Cliques no Link | Coluna "Cliques no link" — so cliques que saem do Facebook | 180 |
| Leads (form nativo) | Coluna "Leads" — formularios preenchidos dentro do Facebook | 5 |

**Metricas calculadas automaticamente (preview):**
- CTR = Cliques / Impressoes
- CPC = Custo / Cliques
- CPM = Custo / Impressoes x 1000
- CPL = Custo / Leads Form

---

#### Google Ads

| Campo | De onde copiar | Exemplo |
|-------|---------------|---------|
| Custo R$ | Coluna "Custo" | 85,00 |
| Impressoes | Coluna "Impressoes" | 5.000 |
| Cliques | Coluna "Cliques" | 420 |
| Conversoes | Coluna "Conversoes" — depende da meta configurada (visita ao site, formulario, etc) | 380 |
| Impression Share (%) | Coluna "Parcela de impressoes" — porcentagem de 0 a 100 | 45,2 |

**Metricas calculadas automaticamente:**
- CTR = Cliques / Impressoes
- CPC = Custo / Cliques
- Taxa de Conversao = Conversoes / Cliques
- CPA = Custo / Conversoes

**Nota sobre Conversoes:** O que conta como "conversao" depende de como voce configurou o Google Ads. Se o objetivo da campanha e trafego no site, conversao = visita ao site. Se e geracao de leads, conversao = formulario preenchido.

---

#### LinkedIn Ads

| Campo | De onde copiar | Exemplo |
|-------|---------------|---------|
| Custo R$ | Coluna "Total gasto" no Campaign Manager | 200,00 |
| Impressoes | Coluna "Impressoes" | 3.000 |
| Cliques | Coluna "Cliques" | 45 |
| Leads (Lead Gen Form) | Coluna "Leads" — formularios preenchidos no LinkedIn | 8 |
| Aberturas do Form | Coluna "Aberturas de formulario de lead" | 15 |
| Conclusoes do Form | Coluna "Conclusoes de formulario" | 8 |
| Acoes Sociais | Coluna "Acoes sociais" — curtidas, comentarios, compartilhamentos | 12 |

**Metricas calculadas automaticamente:**
- CTR = Cliques / Impressoes
- CPC = Custo / Cliques
- CPM = Custo / Impressoes x 1000
- CPL = Custo / Leads Form

---

#### LinkedIn InMail (Sponsored Messaging)

| Campo | De onde copiar | Exemplo |
|-------|---------------|---------|
| Custo R$ | Coluna "Total gasto" | 300,00 |
| Envios | Coluna "Envios" — mensagens enviadas | 500 |
| Aberturas | Coluna "Aberturas" — mensagens abertas | 280 |
| Cliques | Coluna "Cliques" — cliques no CTA da mensagem | 45 |

**Metricas calculadas automaticamente:**
- Open Rate = Aberturas / Envios
- CTR = Cliques / Aberturas
- CPS (Cost Per Send) = Custo / Envios

---

#### Cold Email (Apollo, Instantly, etc)

| Campo | De onde copiar | Exemplo |
|-------|---------------|---------|
| Custo R$ | Custo da ferramenta rateado por dia, ou custo por lead list | 25,00 |
| Enviados | Total de emails enviados no dia | 200 |
| Entregues | Emails entregues (enviados - bounces) | 190 |
| Abertos | Emails abertos (unique opens) | 80 |
| Respostas | Total de respostas recebidas | 12 |
| Respostas Positivas | Respostas com interesse (excluindo "nao tenho interesse") | 3 |
| Bounces | Emails que voltaram (hard + soft bounce) | 10 |

**Metricas calculadas automaticamente:**
- Open Rate = Abertos / Entregues
- Reply Rate = Respostas / Entregues
- Bounce Rate = Bounces / Enviados

**ALERTA:** Se o Bounce Rate passar de 2%, o sistema mostra um aviso. Bounce alto prejudica a reputacao do dominio.

---

## 3. Dashboard Marketing

O dashboard tem 7 secoes. Todas respondem ao filtro de **Periodo** e **Campanha** no topo.

### 3.1 KPIs Marketing (topo)

Linha 1:
| KPI | O que significa |
|-----|-----------------|
| Investimento | Soma de todo custo no periodo |
| Impressoes | Total de impressoes (Meta + Google + LinkedIn Ads) |
| Cliques | Total de cliques (Meta + Google + LinkedIn Ads) |
| CTR | Click-Through Rate = Cliques / Impressoes |

Linha 2:
| KPI | O que significa |
|-----|-----------------|
| Reunioes (Leads) | Quantidade de leads que entraram no pipeline no periodo |
| CPL (Custo/Reuniao) | Custo por Lead = Investimento / Leads |
| CAC | Custo de Aquisicao por Cliente = Investimento / Clientes Fechados |
| ROI | Retorno sobre Investimento = (Receita - Investimento) / Investimento |

**Nota:** CPL e Custo/Reuniao sao a mesma metrica neste sistema, porque todo lead que entra no CRM ja teve uma reuniao agendada (primeira etapa do pipeline).

### 3.2 Geracao de Reuniao por Campanha

**A secao mais importante para o CEO.**

Mostra tabela e grafico com:
- Quantas reunioes cada campanha gerou
- Quanto custou no total
- Custo por reuniao

Use para responder: "Qual campanha esta gerando mais reunioes pelo menor custo?"

### 3.3 Funil Completo por Campanha

Selecione uma campanha e veja o funil completo do topo (metricas de midia) ate o fundo (pipeline de vendas).

O funil muda de acordo com o tipo de canal:
- **Meta Ads:** Impressoes > Cliques > Cliques Link > Leads Form > [Pipeline]
- **Google Ads:** Impressoes > Cliques > Conversoes > [Pipeline]
- **LinkedIn Ads:** Impressoes > Cliques > Leads Form > [Pipeline]
- **LinkedIn InMail:** Envios > Aberturas > Cliques > [Pipeline]
- **Cold Email:** Enviados > Entregues > Abertos > Respostas > [Pipeline]

Pipeline (igual para todos): Leads > Reuniao Tecnica > Proposta > Negociacao > Fechados

As taxas de conversao entre cada etapa sao calculadas automaticamente ao lado do funil.

### 3.4 Onde os Leads Morrem

Grafico empilhado que mostra em qual etapa do pipeline os leads de cada campanha estao parados. Use para identificar gargalos: se muitos leads ficam em "Proposta Enviada" e poucos avancam para "Negociacao", o problema pode estar na proposta.

### 3.5 Tendencia Diaria

Grafico de linha com serie temporal. Escolha a metrica no dropdown:
- Leads (Reunioes), Impressoes, Cliques, Custo
- Metricas especificas: Alcance (Meta), Cliques no Link (Meta), Conversoes (Google), etc

Responde ao filtro de campanha — se voce selecionar uma campanha especifica no topo, ve so os dados dela.

### 3.6 Eficiencia Financeira por Campanha

Tabela consolidada com CPL, CAC e ROI lado a lado para cada campanha. Abaixo, grafico de ROI por campanha. Tambem mostra agregado por canal.

### 3.7 Cold Email

Secao dedicada a campanhas de cold email com metricas especificas: enviados, entregues, abertos, respostas, respostas positivas, bounces, e as taxas calculadas.

---

## 4. Rotina Recomendada

| Quando | O que fazer | Tempo |
|--------|-------------|-------|
| Todo dia util (fim do dia) | Preencher Relatorio Diario para cada campanha ativa | ~10 min |
| Semanal (segunda-feira) | Revisar dashboard Marketing com periodo "Ultimos 7 dias" | ~5 min |
| Mensal (dia 1) | Revisar "Este mes" anterior, comparar CPL e ROI entre campanhas | ~15 min |
| Ao criar nova campanha | Cadastrar em Configuracoes com tipo de canal correto | ~2 min |

---

## 5. Glossario

| Sigla | Significado | Formula |
|-------|-------------|---------|
| CTR | Click-Through Rate | Cliques / Impressoes x 100 |
| CPC | Custo por Clique | Custo / Cliques |
| CPM | Custo por Mil Impressoes | Custo / Impressoes x 1000 |
| CPL | Custo por Lead | Custo / Leads |
| CPA | Custo por Aquisicao/Conversao | Custo / Conversoes |
| CPS | Custo por Envio (InMail) | Custo / Envios |
| CAC | Custo de Aquisicao por Cliente | Investimento total / Clientes fechados |
| ROI | Retorno sobre Investimento | (Receita - Investimento) / Investimento x 100 |

---

*Ubivis — Marketing Intelligence*
