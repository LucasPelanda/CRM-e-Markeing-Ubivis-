# Prompt: Redesenhar e Implementar Dashboard de Marketing B2B — CRM-Ubivis

## Contexto

Você está trabalhando no CRM-Ubivis (`/Users/lucaspelanda/Desktop/CRM-Ubivis/`), um pseudo-CRM em Streamlit/Python/SQLite3. O sistema tem 4 fases completas (banco, formulários, pipeline de vendas, dashboards). Uma sessão anterior tentou adicionar um **dashboard de marketing B2B** mas cometeu um erro fundamental: tratou todas as plataformas de anúncios como iguais, usando um formulário genérico com "impressões/cliques/sessões/tempo" para tudo. Na realidade, cada plataforma tem métricas muito diferentes.

## Antes de codar, leia estes arquivos:
- `constitution.md` — regras de negócio invioláveis do sistema
- `plan.md` — plano original do CRM
- `BackEnd.py` — todas as funções (originais + ~20 de marketing que podem precisar refazer)
- `init_db.py` — schema do banco (tem tbl_Metricas_Diarias genérica que PRECISA ser redesenhada)
- Todas as páginas em `pages/` — entender o estado atual

## O PROBLEMA CENTRAL

A tabela `tbl_Metricas_Diarias` atual é genérica demais:
```sql
-- ERRADO: trata todas as plataformas iguais
impressoes, cliques, sessoes_site, tempo_medio_seg,
emails_enviados, emails_abertos, emails_respondidos, custo
```

Cada plataforma tem métricas ESPECÍFICAS:

### Meta Ads (Facebook/Instagram)
Métricas core diárias: **Spend (R$), Impressões, Alcance (Reach), Cliques no Link, CTR, CPC, CPM, Leads (form nativo), CPL**
- "Alcance" é exclusivo do Meta (pessoas únicas vs impressões totais)
- "Cliques no Link" ≠ "Todos os Cliques" (importante diferenciar)
- Não tem "sessões no site" nem "tempo no site" — isso vem do GA4

### Google Ads
Métricas core diárias: **Spend (R$), Impressões, Cliques, CTR, CPC, Conversões, Taxa de Conversão, CPA, Impression Share**
- "Conversões" e "CPA" são core (não existem no Meta da mesma forma)
- "Impression Share" é exclusivo do Google (% do mercado capturado)
- Sessões e tempo no site vêm do GA4, não do Google Ads

### LinkedIn Ads
Métricas core diárias: **Spend (R$), Impressões, Cliques, CTR, CPC, CPM, Leads, CPL, Taxa Abertura Form, Taxa Conclusão Form**
- Lead Gen Forms nativos com taxa de abertura/conclusão
- Ações Sociais (reações + comentários + compartilhamentos)

### LinkedIn InMail (Sponsored Messaging) — DIFERENTE de LinkedIn Ads
Métricas: **Envios, Aberturas, Open Rate, Cliques, CTR, CPS (Cost Per Send)**
- Totalmente diferente de ads tradicionais — é messaging, não display

### Cold Email (Apollo/Lemlist/Instantly)
Métricas: **Enviados, Entregues, Abertos, Open Rate, Respostas, Reply Rate, Respostas Positivas, Bounces, Bounce Rate**
- "Taxa de Bounce" é crítica (saúde do domínio — max 2%)
- "Respostas Positivas" vs totais é importante separar

## DECISÕES DO CEO (Paulo)

- **Prioridade #1**: "Quantas reuniões cada campanha está gerando e a que custo?"
- Dados por CAMPANHA por DIA, preenchidos manualmente no final do dia (~10 min)
- Todos os campos obrigatórios (exceto observação)
- 1-3 campanhas ativas simultâneas
- Time misto: tráfego cuida de anúncios, SDR cuida do pipeline
- Orgânico: sem relatório diário
- Funil completo: Métricas de topo → Lead (Reunião Agendada) → Pipeline → Fechado
- Filtro de período: 7d, 15d, 30d, mês, customizado
- Visualização: funil visual + tabela drill-down + seção "onde leads morrem"
- CPL, CAC, ROI por campanha

## SEU TRABALHO

### 1. Redesenhar o schema de métricas
A abordagem recomendada (mas você pode propor outra): expandir `tipo_canal` de `tbl_Campanhas` para valores específicos: `meta_ads`, `google_ads`, `linkedin_ads`, `linkedin_inmail`, `cold_email`. E redesenhar `tbl_Metricas_Diarias` para acomodar métricas por plataforma.

Opções de design:
- **A) Tabela única com todos os campos** — simples, mas muitas colunas NULL
- **B) Tabelas separadas por plataforma** — mais limpo, mas mais tabelas
- **C) Campos comuns + JSON/TEXT para específicos** — flexível, mas SQLite não tem JSON nativo bom
- **D) Key-value (metrica_nome, metrica_valor)** — máxima flexibilidade, queries mais complexas

Escolha a que melhor equilibra simplicidade (constitution.md regra 3.1) com completude.

### 2. Adaptar o formulário diário (`pages/RelatorioDiario.py`)
- Deve mostrar campos DIFERENTES por tipo de plataforma
- Meta Ads: campos de Alcance, Cliques no Link, CPM, etc.
- Google Ads: campos de Conversões, CPA, Impression Share, etc.
- LinkedIn Ads: campos de Lead Gen Form, Ações Sociais, etc.
- Cold Email: campos de Entregues, Respostas Positivas, Bounces, etc.
- CTR, CPC, CPL devem ser CALCULADOS automaticamente, não inseridos

### 3. Atualizar BackEnd.py
- Funções de CRUD de métricas precisam refletir novo schema
- Funções de analytics podem precisar ajuste nas queries
- Manter padrão: (bool, str) para escrita, DataFrame/dict para leitura

### 4. Revisar Marketing.py
- As 7 seções do dashboard precisam funcionar com o novo schema
- Funil completo deve usar métricas reais da plataforma (não genéricas)
- Seção de Cold Email já existe — verificar se funciona

### 5. Verificar Dashboard.py e VisaoCEO.py
- Seção 5 do Dashboard (CPL/CAC condicional) — pode precisar ajuste
- Seção 5 do VisaoCEO (eficiência) — pode precisar ajuste

## REGRAS INVIOLÁVEIS

- Só usar: Streamlit, Plotly Express, Pandas, NumPy, SQLite3 (ZERO dependências novas)
- Formatação brasileira: R$ X.XXX,XX e X,X%
- Zero = válido, nunca N/A ou divisão por zero
- Layout="wide" para dashboards, "centered" para formulários
- BackEnd retorna (bool, str) para escrita, DataFrame/dict para leitura
- **NÃO crie venv, NÃO rode pip install, NÃO inicie o Streamlit** — o usuário faz isso pelo VSCode

## PLANO DE AÇÃO SUGERIDO

1. Ler todos os arquivos e entender o estado atual
2. Propor o novo schema (me perguntar antes de implementar)
3. Migrar o banco existente (ALTER TABLE / CREATE TABLE)
4. Atualizar BackEnd.py
5. Reescrever RelatorioDiario.py com formulários por plataforma
6. Revisar Marketing.py
7. Verificar Dashboard.py e VisaoCEO.py
8. Me avisar para testar
