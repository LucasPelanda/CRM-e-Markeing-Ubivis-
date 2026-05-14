"""
Testes de aceitação — Marketing B2B do CRM-Ubivis.

Cada teste simula um cenário real de uso e valida que o sistema
funciona ponta-a-ponta. Rodar com: python test_marketing.py

O teste cria um banco temporário (test_database.db) e apaga no final.
"""

import sqlite3
import os
import sys
import pandas as pd
from datetime import date, timedelta

# Forçar o BackEnd a usar banco de teste
TEST_DB = "test_database.db"

# Remover banco de teste anterior se existir
if os.path.exists(TEST_DB):
    os.remove(TEST_DB)

# Patch o DB_FILE ANTES de importar BackEnd
import BackEnd as bk
bk.DB_FILE = TEST_DB

# Importar init_db e patch também
import init_db
init_db.DB_FILE = TEST_DB

# Criar banco limpo
init_db.inicializar_banco()

# ============================================================
# HELPERS DE TESTE
# ============================================================

passed = 0
failed = 0
errors = []


def assert_true(condition, test_name):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ✅ {test_name}")
    else:
        failed += 1
        errors.append(test_name)
        print(f"  ❌ {test_name}")


def assert_equal(actual, expected, test_name):
    if actual == expected:
        assert_true(True, test_name)
    else:
        assert_true(False, f"{test_name} — esperado {expected!r}, obteve {actual!r}")


def assert_close(actual, expected, test_name, tol=0.01):
    if abs(actual - expected) <= tol:
        assert_true(True, test_name)
    else:
        assert_true(False, f"{test_name} — esperado ~{expected}, obteve {actual}")


# ============================================================
# SETUP: Criar dados de teste realistas
# ============================================================
print("\n📦 SETUP: Criando dados de teste...")

# Criar campanhas (uma de cada tipo)
ok, _ = bk.salvar_campanha("Meta - Webinar Maio", 1, tipo_canal="meta_ads")
assert_true(ok, "Criar campanha Meta Ads")

ok, _ = bk.salvar_campanha("Google - Search Brand", 2, tipo_canal="google_ads")
assert_true(ok, "Criar campanha Google Ads")

ok, _ = bk.salvar_campanha("LinkedIn - Decision Makers", 3, tipo_canal="linkedin_ads")
assert_true(ok, "Criar campanha LinkedIn Ads")

ok, _ = bk.salvar_campanha("InMail - CFOs", 3, tipo_canal="linkedin_inmail")
assert_true(ok, "Criar campanha LinkedIn InMail")

ok, _ = bk.salvar_campanha("Apollo - Cold Outbound", 4, tipo_canal="cold_email")
assert_true(ok, "Criar campanha Cold Email")

hoje = date.today().isoformat()
ontem = (date.today() - timedelta(days=1)).isoformat()
d30 = (date.today() - timedelta(days=30)).isoformat()

print("\n" + "=" * 60)
print("FASE 1: TESTES DE SCHEMA E MIGRAÇÃO")
print("=" * 60)

# T1.1 — Tabela tbl_Metricas_Diarias tem todas as colunas necessárias
conn = sqlite3.connect(TEST_DB)
cursor = conn.cursor()
cursor.execute("PRAGMA table_info(tbl_Metricas_Diarias)")
colunas_db = {row[1] for row in cursor.fetchall()}
conn.close()

colunas_esperadas = {
    "id_metrica", "id_campanha", "data_referencia", "custo", "observacao", "created_at",
    "impressoes", "cliques", "alcance", "cliques_link", "leads_form",
    "conversoes", "impression_share",
    "aberturas_form", "conclusoes_form", "acoes_sociais",
    "inmail_envios", "inmail_aberturas", "inmail_cliques",
    "email_enviados", "email_entregues", "email_abertos",
    "email_respostas", "email_respostas_positivas", "email_bounces",
}
assert_true(colunas_esperadas.issubset(colunas_db), "T1.1 — Schema tem todas as colunas de plataforma")

# T1.2 — Colunas antigas NÃO existem
colunas_removidas = {"sessoes_site", "tempo_medio_seg", "emails_enviados", "emails_abertos", "emails_respondidos"}
assert_true(colunas_removidas.isdisjoint(colunas_db), "T1.2 — Colunas antigas foram removidas")

# T1.3 — tipo_canal default é meta_ads
conn = sqlite3.connect(TEST_DB)
cursor = conn.cursor()
cursor.execute("SELECT tipo_canal FROM tbl_Campanhas WHERE nome_campanha = 'Meta - Webinar Maio'")
tipo = cursor.fetchone()[0]
conn.close()
assert_equal(tipo, "meta_ads", "T1.3 — tipo_canal salvo corretamente")

# T1.4 — Canal LinkedIn InMail existe
canais = bk.get_canais_dict()
assert_true("LinkedIn InMail" in canais, "T1.4 — Canal LinkedIn InMail existe")

# T1.5 — PLATFORM_FIELDS tem 5 plataformas
assert_equal(len(bk.PLATFORM_FIELDS), 5, "T1.5 — PLATFORM_FIELDS tem 5 plataformas")

# T1.6 — PLATFORM_LABELS tem 5 plataformas
assert_equal(len(bk.PLATFORM_LABELS), 5, "T1.6 — PLATFORM_LABELS tem 5 plataformas")


print("\n" + "=" * 60)
print("FASE 2: TESTES DE ESCRITA — salvar_metrica_diaria()")
print("=" * 60)

# T2.1 — Salvar métrica Meta Ads
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=1, data_referencia=hoje, tipo_canal="meta_ads",
    valores={"custo": 150.0, "impressoes": 5000, "alcance": 3000,
             "cliques": 200, "cliques_link": 120, "leads_form": 5}
)
assert_true(ok, f"T2.1 — Salvar metrica Meta Ads ({msg})")

# T2.2 — Salvar métrica Google Ads
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=2, data_referencia=hoje, tipo_canal="google_ads",
    valores={"custo": 200.0, "impressoes": 8000, "cliques": 400,
             "conversoes": 15, "impression_share": 42.5}
)
assert_true(ok, f"T2.2 — Salvar metrica Google Ads ({msg})")

# T2.3 — Salvar métrica LinkedIn Ads
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=3, data_referencia=hoje, tipo_canal="linkedin_ads",
    valores={"custo": 300.0, "impressoes": 10000, "cliques": 150,
             "leads_form": 3, "aberturas_form": 50, "conclusoes_form": 8, "acoes_sociais": 25}
)
assert_true(ok, f"T2.3 — Salvar metrica LinkedIn Ads ({msg})")

# T2.4 — Salvar métrica LinkedIn InMail
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=4, data_referencia=hoje, tipo_canal="linkedin_inmail",
    valores={"custo": 100.0, "inmail_envios": 200, "inmail_aberturas": 120, "inmail_cliques": 30}
)
assert_true(ok, f"T2.4 — Salvar metrica LinkedIn InMail ({msg})")

# T2.5 — Salvar métrica Cold Email
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=5, data_referencia=hoje, tipo_canal="cold_email",
    valores={"custo": 50.0, "email_enviados": 500, "email_entregues": 480,
             "email_abertos": 200, "email_respostas": 30,
             "email_respostas_positivas": 10, "email_bounces": 20}
)
assert_true(ok, f"T2.5 — Salvar metrica Cold Email ({msg})")

# T2.6 — UPSERT funciona (atualizar mesma campanha+dia)
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=1, data_referencia=hoje, tipo_canal="meta_ads",
    valores={"custo": 175.0, "impressoes": 6000, "alcance": 3500,
             "cliques": 250, "cliques_link": 150, "leads_form": 7}
)
assert_true(ok, "T2.6 — UPSERT atualiza sem erro")

# Verificar que o valor foi atualizado
metrica = bk.get_metrica_diaria(1, hoje)
assert_equal(metrica["custo"], 175.0, "T2.6b — UPSERT atualizou custo para 175")
assert_equal(metrica["impressoes"], 6000, "T2.6c — UPSERT atualizou impressoes para 6000")

# T2.7 — tipo_canal inválido retorna erro
ok, msg = bk.salvar_metrica_diaria(
    id_campanha=1, data_referencia=hoje, tipo_canal="tiktok_ads",
    valores={"custo": 100}
)
assert_true(not ok, "T2.7 — Tipo canal invalido retorna False")

# T2.8 — Campos de outra plataforma ficam zerados (Meta Ads não polui Cold Email)
metrica_meta = bk.get_metrica_diaria(1, hoje)
assert_equal(metrica_meta["email_enviados"], 0, "T2.8 — Meta Ads nao tem email_enviados")
assert_equal(metrica_meta["inmail_envios"], 0, "T2.8b — Meta Ads nao tem inmail_envios")


print("\n" + "=" * 60)
print("FASE 3: TESTES DE LEITURA — get_metrica_diaria()")
print("=" * 60)

# T3.1 — Leitura retorna todos os campos
metrica = bk.get_metrica_diaria(2, hoje)
assert_true(metrica is not None, "T3.1 — get_metrica_diaria retorna dados")
assert_equal(metrica["conversoes"], 15, "T3.1b — Conversoes = 15")
assert_close(metrica["impression_share"], 42.5, "T3.1c — Impression Share = 42.5")

# T3.2 — Dia inexistente retorna None
metrica_none = bk.get_metrica_diaria(1, "2020-01-01")
assert_true(metrica_none is None, "T3.2 — Dia inexistente retorna None")

# T3.3 — Cold Email leitura completa
metrica_cold = bk.get_metrica_diaria(5, hoje)
assert_equal(metrica_cold["email_enviados"], 500, "T3.3 — Cold Email enviados = 500")
assert_equal(metrica_cold["email_bounces"], 20, "T3.3b — Cold Email bounces = 20")
assert_equal(metrica_cold["email_respostas_positivas"], 10, "T3.3c — Cold Email resp positivas = 10")


print("\n" + "=" * 60)
print("FASE 4: TESTES calcular_taxa()")
print("=" * 60)

# T4.1 — CTR normal
assert_close(bk.calcular_taxa(250, 6000), 4.17, "T4.1 — CTR = 250/6000 * 100 = 4.17%", tol=0.1)

# T4.2 — Divisão por zero retorna 0
assert_equal(bk.calcular_taxa(100, 0), 0, "T4.2 — Divisao por zero = 0")

# T4.3 — Multiplicador customizado (CPC = custo/cliques * 1)
assert_close(bk.calcular_taxa(175, 250, 1), 0.70, "T4.3 — CPC = 175/250 = R$0.70")

# T4.4 — CPM (multiplicador 1000)
assert_close(bk.calcular_taxa(175, 6000, 1000), 29.17, "T4.4 — CPM = 175/6000*1000 = R$29.17", tol=0.1)


print("\n" + "=" * 60)
print("FASE 5: TESTES DE ANALYTICS — KPIs Marketing")
print("=" * 60)

# Criar leads vinculados às campanhas para testar analytics
bk.salvar_lead("Lead A", "Empresa A", "a@test.com", "11999", "Meta Ads", 1, 1,
               "Reuniao Agendada", hoje, 10000, "Empresa de tech")
bk.salvar_lead("Lead B", "Empresa B", "b@test.com", "11888", "Google Ads", 2, 2,
               "Reuniao Agendada", hoje, 20000, "Empresa de saas")
bk.salvar_lead("Lead C", "Empresa C", "c@test.com", "11777", "Google Ads", 2, 2,
               "Reuniao Agendada", hoje, 15000, "Consultoria")
# Lead fechado para testar CAC/ROI
bk.salvar_lead("Lead D", "Empresa D", "d@test.com", "11666", "Meta Ads", 1, 1,
               "Fechado", hoje, 50000, "Grande empresa")
bk.atualizar_etapa_lead(4, "Fechado")

# T5.1 — KPIs Marketing agregados
kpis = bk.get_kpis_marketing(d30, hoje)
assert_true(kpis["investimento_total"] > 0, "T5.1 — Investimento total > 0")
assert_close(kpis["investimento_total"], 175 + 200 + 300 + 100 + 50, "T5.1b — Investimento = soma custos", tol=1)
assert_equal(kpis["leads_total"], 4, "T5.1c — 4 leads no total")
assert_equal(kpis["fechados_total"], 1, "T5.1d — 1 lead fechado")
assert_true(kpis["ctr"] > 0, "T5.1e — CTR > 0")
assert_true(kpis["cpl"] > 0, "T5.1f — CPL > 0")
assert_true(kpis["cac"] > 0, "T5.1g — CAC > 0")

# T5.2 — CPL = investimento / leads
expected_cpl = 825.0 / 4
assert_close(kpis["cpl"], expected_cpl, "T5.2 — CPL = investimento / leads_total")

# T5.3 — CAC = investimento / fechados
expected_cac = 825.0 / 1
assert_close(kpis["cac"], expected_cac, "T5.3 — CAC = investimento / fechados")

# T5.4 — ROI = (receita - investimento) / investimento * 100
expected_roi = (50000 - 825) / 825 * 100
assert_close(kpis["roi"], expected_roi, "T5.4 — ROI calculado corretamente", tol=1)

# T5.5 — KPIs com período vazio retorna zeros
kpis_vazio = bk.get_kpis_marketing("2020-01-01", "2020-01-02")
assert_equal(kpis_vazio["investimento_total"], 0, "T5.5 — Periodo vazio = investimento 0")
assert_equal(kpis_vazio["ctr"], 0, "T5.5b — Periodo vazio = CTR 0")


print("\n" + "=" * 60)
print("FASE 6: TESTES DE ANALYTICS — Reuniões por Campanha")
print("=" * 60)

# T6.1 — Reuniões por campanha (prioridade #1 CEO)
df_reunioes = bk.get_reunioes_por_campanha(d30, hoje)
assert_true(not df_reunioes.empty, "T6.1 — Reunioes por campanha retorna dados")

# T6.2 — Meta Ads tem 2 leads (Lead A + Lead D)
meta_row = df_reunioes[df_reunioes["campanha"] == "Meta - Webinar Maio"]
if not meta_row.empty:
    assert_equal(int(meta_row.iloc[0]["reunioes"]), 2, "T6.2 — Meta Ads = 2 reunioes")
else:
    assert_true(False, "T6.2 — Meta Ads nao encontrado")

# T6.3 — custo_por_reuniao calculado
assert_true("custo_por_reuniao" in df_reunioes.columns, "T6.3 — Coluna custo_por_reuniao existe")


print("\n" + "=" * 60)
print("FASE 7: TESTES DE ANALYTICS — Funil por Campanha")
print("=" * 60)

# T7.1 — Funil Meta Ads tem campos específicos
funil_meta = bk.get_funil_campanha(1, d30, hoje)
assert_true(len(funil_meta) > 0, "T7.1 — Funil Meta retorna dados")
assert_true("alcance" in funil_meta, "T7.1b — Funil Meta tem 'alcance'")
assert_true("cliques_link" in funil_meta, "T7.1c — Funil Meta tem 'cliques_link'")
assert_true("leads_form" in funil_meta, "T7.1d — Funil Meta tem 'leads_form'")
assert_true("leads_total" in funil_meta, "T7.1e — Funil Meta tem 'leads_total' (pipeline)")

# T7.2 — Funil Google Ads tem conversoes
funil_google = bk.get_funil_campanha(2, d30, hoje)
assert_equal(funil_google.get("conversoes", -1), 15, "T7.2 — Funil Google tem conversoes = 15")

# T7.3 — Funil LinkedIn InMail tem inmail_envios
funil_inmail = bk.get_funil_campanha(4, d30, hoje)
assert_equal(funil_inmail.get("inmail_envios", -1), 200, "T7.3 — Funil InMail tem envios = 200")

# T7.4 — Funil Cold Email tem email_bounces
funil_cold = bk.get_funil_campanha(5, d30, hoje)
assert_equal(funil_cold.get("email_bounces", -1), 20, "T7.4 — Funil Cold Email tem bounces = 20")


print("\n" + "=" * 60)
print("FASE 8: TESTES DE ANALYTICS — Cold Email")
print("=" * 60)

# T8.1 — get_metricas_cold_email retorna dados
df_cold = bk.get_metricas_cold_email(d30, hoje)
assert_true(not df_cold.empty, "T8.1 — Cold Email retorna dados")

# T8.2 — Tem colunas novas
for col in ["entregues", "respostas_positivas", "bounces", "taxa_bounce"]:
    assert_true(col in df_cold.columns, f"T8.2 — Coluna '{col}' existe em cold email")

# T8.3 — Taxa abertura = abertos/entregues * 100 (entregues, nao enviados), arredondado para 1 casa
row = df_cold.iloc[0]
expected_taxa = round(200 / 480 * 100, 1)
assert_close(row["taxa_abertura"], expected_taxa, "T8.3 — Taxa abertura = 41.7% (abertos/entregues)")

# T8.4 — Taxa bounce = bounces/enviados * 100
expected_bounce = 20 / 500 * 100
assert_close(row["taxa_bounce"], expected_bounce, "T8.4 — Taxa bounce = 4%")


print("\n" + "=" * 60)
print("FASE 9: TESTES DE ANALYTICS — Tendência Diária")
print("=" * 60)

# T9.1 — Tendência leads funciona
df_tend = bk.get_tendencia_diaria(d30, hoje, "leads")
assert_true(not df_tend.empty, "T9.1 — Tendencia leads retorna dados")

# T9.2 — Tendência custo funciona
df_tend_custo = bk.get_tendencia_diaria(d30, hoje, "custo")
assert_true(not df_tend_custo.empty, "T9.2 — Tendencia custo retorna dados")

# T9.3 — Métricas de plataforma específica funcionam
df_tend_alcance = bk.get_tendencia_diaria(d30, hoje, "alcance")
assert_true(not df_tend_alcance.empty, "T9.3 — Tendencia alcance (Meta) retorna dados")

# T9.4 — Métrica inválida retorna vazio
df_tend_inv = bk.get_tendencia_diaria(d30, hoje, "metrica_fake")
assert_true(df_tend_inv.empty, "T9.4 — Metrica invalida retorna DataFrame vazio")


print("\n" + "=" * 60)
print("FASE 10: TESTES DE ANALYTICS — CPL, CAC, ROI")
print("=" * 60)

# T10.1 — CPL por campanha
df_cpl = bk.get_cpl_por_campanha(d30, hoje)
assert_true(not df_cpl.empty, "T10.1 — CPL por campanha retorna dados")
assert_true("cpl" in df_cpl.columns, "T10.1b — Coluna CPL existe")

# T10.2 — CAC por campanha
df_cac = bk.get_cac_por_campanha(d30, hoje)
assert_true(not df_cac.empty, "T10.2 — CAC por campanha retorna dados")

# T10.3 — ROI por campanha
df_roi = bk.get_roi_por_campanha(d30, hoje)
assert_true(not df_roi.empty, "T10.3 — ROI por campanha retorna dados")
assert_true("roi" in df_roi.columns, "T10.3b — Coluna ROI existe")

# T10.4 — Métricas por canal
df_canal = bk.get_metricas_por_canal(d30, hoje)
assert_true(not df_canal.empty, "T10.4 — Metricas por canal retorna dados")
assert_true("cpl" in df_canal.columns, "T10.4b — CPL por canal existe")
assert_true("ctr" in df_canal.columns, "T10.4c — CTR por canal existe")


print("\n" + "=" * 60)
print("FASE 11: TESTES DE INTEGRIDADE — Formatação e Segurança")
print("=" * 60)

# T11.1 — Campanhas ativas com tipo retorna tipo_canal
df_ativas = bk.get_campanhas_ativas_com_tipo()
assert_true("tipo_canal" in df_ativas.columns, "T11.1 — tipo_canal na lista de ativas")

# T11.2 — Todas as plataformas reconhecidas
tipos = set(df_ativas["tipo_canal"].unique())
tipos_validos = set(bk.PLATFORM_FIELDS.keys())
assert_true(tipos.issubset(tipos_validos), f"T11.2 — Todos os tipo_canal sao validos: {tipos}")

# T11.3 — tem_metricas_diarias retorna True após inserir dados
assert_true(bk.tem_metricas_diarias(), "T11.3 — tem_metricas_diarias = True")

# T11.4 — Campanhas com relatorio no dia
campanhas_rel = bk.get_campanhas_com_relatorio(hoje)
assert_equal(len(campanhas_rel), 5, "T11.4 — 5 campanhas com relatorio hoje")

# T11.5 — get_metricas_periodo retorna tipo_canal
df_periodo = bk.get_metricas_periodo(d30, hoje)
assert_true("tipo_canal" in df_periodo.columns, "T11.5 — tipo_canal no periodo")

# T11.6 — SQL injection protection (nome de métrica na tendência)
df_inj = bk.get_tendencia_diaria(d30, hoje, "custo; DROP TABLE tbl_Leads;--")
assert_true(df_inj.empty, "T11.6 — SQL injection retorna vazio (bloqueado)")
# Verificar que tbl_Leads ainda existe
leads = bk.get_todos_leads()
assert_true(not leads.empty, "T11.6b — tbl_Leads nao foi dropada")


print("\n" + "=" * 60)
print("FASE 12: TESTES DE NEGÓCIO — Visão Executiva Marketing B2B")
print("=" * 60)

# T12.1 — Pergunta do CEO: "Quantas reuniões cada campanha gera e a que custo?"
df_r = bk.get_reunioes_por_campanha(d30, hoje)
assert_true(all(c in df_r.columns for c in ["campanha", "reunioes", "custo_total", "custo_por_reuniao"]),
            "T12.1 — Resposta CEO tem campanha + reunioes + custo + custo/reuniao")

# T12.2 — Funil completo conecta métricas de topo ao pipeline
funil = bk.get_funil_campanha(1, d30, hoje)
assert_true(funil.get("impressoes", 0) > 0, "T12.2a — Funil tem topo (impressoes)")
assert_true("leads_total" in funil, "T12.2b — Funil tem pipeline (leads_total)")
assert_true("fechados" in funil, "T12.2c — Funil tem fundo (fechados)")
assert_true("receita" in funil, "T12.2d — Funil tem receita")

# T12.3 — Cold Email: taxa de bounce é calculada (saúde do domínio)
df_ce = bk.get_metricas_cold_email(d30, hoje)
if not df_ce.empty:
    assert_true(df_ce.iloc[0]["taxa_bounce"] > 0, "T12.3 — Bounce rate calculada para cold email")

# T12.4 — Cada plataforma tem seus campos corretos no PLATFORM_FIELDS
assert_true("alcance" in bk.PLATFORM_FIELDS["meta_ads"], "T12.4a — Meta tem alcance")
assert_true("conversoes" in bk.PLATFORM_FIELDS["google_ads"], "T12.4b — Google tem conversoes")
assert_true("impression_share" in bk.PLATFORM_FIELDS["google_ads"], "T12.4c — Google tem impression_share")
assert_true("aberturas_form" in bk.PLATFORM_FIELDS["linkedin_ads"], "T12.4d — LinkedIn tem aberturas_form")
assert_true("inmail_envios" in bk.PLATFORM_FIELDS["linkedin_inmail"], "T12.4e — InMail tem envios")
assert_true("email_bounces" in bk.PLATFORM_FIELDS["cold_email"], "T12.4f — Cold Email tem bounces")
assert_true("email_respostas_positivas" in bk.PLATFORM_FIELDS["cold_email"], "T12.4g — Cold Email tem resp positivas")


# ============================================================
# CLEANUP
# ============================================================
if os.path.exists(TEST_DB):
    os.remove(TEST_DB)

print("\n" + "=" * 60)
print(f"RESULTADO FINAL: {passed} passed, {failed} failed")
print("=" * 60)

if errors:
    print("\n❌ Testes que falharam:")
    for e in errors:
        print(f"  - {e}")

sys.exit(0 if failed == 0 else 1)
