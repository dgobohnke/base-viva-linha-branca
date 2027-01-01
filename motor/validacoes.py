"""Regras que a base precisa passar todos os dias. Cada regra tem um agente dono.

Regra de conta ou de integridade bloqueia a publicação. Regra de calibragem (faixa, meta, correlação) só avisa:
o passado não muda, então uma faixa estourada travaria a rotina para sempre.
"""
import hashlib

import numpy as np
import pandas as pd

from .pagina import num

ROTULO = {"logistica": "logística", "sga": "SG&A"}


def _linha(cod, agente, regra, valor, criterio, ok, gravidade="bloqueia"):
    return {"regra_id": cod, "agente_id": agente, "regra": regra, "resultado": valor, "criterio": criterio,
            "status": "aprovado" if ok else ("reprovado" if gravidade == "bloqueia" else "atenção"), "gravidade": gravidade}


def executar(b):
    t, F, R = b.t, b.fin, b.pnl_real
    a, N = b.i_pub, F.N
    r = []
    v = t["fato_vendas"]
    prod = t["dim_produto"].set_index("produto_id")
    fim = pd.Timestamp(b.fim)

    # Controladoria
    dif = abs(v["receita_liquida"].sum() - R[104][a:N].sum())
    r.append(_linha("V01", "A02", "Receita das vendas igual à receita do P&L", f"diferença de R$ {num(dif)}", "R$ 1", dif < 1))
    dif = np.abs(F.pl[a:] - F.pl_calc[a:]).max()
    r.append(_linha("V02", "A02", "Balanço fecha todos os dias", f"maior diferença de R$ {num(dif, 4)}", "R$ 1", dif < 1))
    f = t["fato_fluxo_caixa_mensal"]
    g = f.assign(tipo=np.where(f["codigo_cvm"] == "6.05", "var", "fluxo")).pivot_table(index="ano_mes", columns="tipo", values="valor", aggfunc="sum")
    dif = (g["fluxo"] - g["var"]).abs().max()
    r.append(_linha("V03", "A02", "Fluxo de caixa indireto explica a variação do caixa", f"maior diferença de R$ {num(dif, 2)}", "R$ 100", dif < 100))
    # Tesouraria
    c = t["fato_saldo_caixa_diario"]
    mov = t["fato_caixa_diario"].groupby("data")["valor"].sum().reindex(c["data"]).fillna(0).to_numpy()
    dif = np.abs(c["caixa_inicial"].to_numpy() + mov - c["caixa_final"].to_numpy()).max()
    r.append(_linha("V04", "A04", "Caixa inicial mais movimento igual ao caixa final", f"maior diferença de R$ {num(dif, 2)}", "R$ 1", dif < 1))
    x = t["fato_contas_receber_diario"]
    dif = abs(x[x["data"] == fim]["saldo_a_receber"].sum() - F.bal["Contas a receber de clientes"][N - 1])
    r.append(_linha("V05", "A04", "Carteira por cliente igual ao saldo do balanço", f"diferença de R$ {num(dif)}", "R$ 100", dif < 100))
    p = x.loc[x["uso_do_limite"].idxmax()]
    nome = t["dim_cliente"].set_index("cliente_id")["cliente"][p["cliente_id"]]
    r.append(_linha("V06", "A04", "Nenhum cliente acima do limite de crédito em nenhum dia", f"maior uso de {num(p['uso_do_limite'] * 100)}%: {nome} em {p['data']:%d/%m/%Y}", "100%", p["uso_do_limite"] <= 1.0, "avisa"))
    # FP&A
    s12 = pd.Series(R[104]).rolling(365).sum().iloc[-1] / 1e9
    r.append(_linha("V07", "A03", "Receita líquida de 12 meses perto de R$ 10 bi", f"R$ {num(s12, 2)} bi", "9,2 a 11,2", 9.2 <= s12 <= 11.2, "avisa"))
    p = t["fato_ponte_mensal"].pivot_table(index=["ano_mes", "categoria"], columns="efeito", values="valor")
    dif = (p.drop(columns="DCM realizada").sum(axis=1) - p["DCM realizada"]).abs().max()
    r.append(_linha("V08", "A03", "Ponte de DCM fecha do orçado ao realizado", f"maior diferença de R$ {num(dif)}", "R$ 2 mil", dif < 2000))
    # Finanças Comerciais: faixas de DCM de benchmark de mercado
    z = v.assign(categoria=prod["categoria"].reindex(v["produto_id"]).to_numpy(), ano_mes=v["data"].dt.strftime("%Y-%m"))
    g = z.groupby(["ano_mes", "categoria"])[["dcm", "receita_liquida"]].sum()
    g = (g["dcm"] / g["receita_liquida"]).unstack()
    c0 = b.cal.set_index("data").loc[fim]
    if not fim.is_month_end and c0["dia_util_do_mes"] < 10:           # começo de mês tem poucos dias e mistura diferente: ainda não dá para julgar
        g = g[g.index < c0["ano_mes"]]
    fora = []
    for cat in b.cad.categorias:
        s = g[cat["nome"]]
        fora += [f"{cat['nome']} {m}" for m in s.index[(s < cat["dcm_min"] - 1e-9) | (s > cat["dcm_max"] + 1e-9)]]
    r.append(_linha("V09", "A08", "DCM mensal de cada categoria dentro da faixa", "todas dentro" if not fora else ", ".join(fora[:4]), "faixas das premissas", not fora, "avisa"))
    y = z[z["data"] > fim - pd.Timedelta(days=365)].groupby("produto_id")[["dcm", "receita_liquida"]].sum()
    y = y["dcm"] / y["receita_liquida"]
    lim = {c["nome"]: (c["dcm_min"], c["dcm_max"]) for c in b.cad.categorias}
    cat = prod["categoria"].reindex(y.index)
    fp = [prod["sku"][i] for i in y.index if not lim[cat[i]][0] - 0.012 <= y[i] <= lim[cat[i]][1] + 0.012]
    r.append(_linha("V10", "A08", "DCM de 12 meses por produto dentro da faixa (tolerância de 1,2 p.p.)", "todos dentro" if not fp else ", ".join(fp[:5]), "faixas das premissas", not fp, "avisa"))
    # Suprimentos
    ci = t["fato_custo_indice_diario"].pivot(index="data", columns="categoria", values="indice_custo_direto")
    m = t["fato_mercado_diario"].set_index("data")
    base = np.log(m[["dolar", "petroleo_brent_usd", "minerio_ferro_usd_t", "cobre_usd_t", "aluminio_usd_t"]]).rolling(31).mean().shift(60)
    ok = base.notna().all(axis=1)
    X = np.column_stack([np.ones(int(ok.sum())), base[ok].to_numpy()])
    cor = {}
    for c_ in ci.columns:
        y = np.log(ci[c_][ok] / m["ipca_indice"][ok]).to_numpy()
        cor[c_] = np.corrcoef(y, X @ np.linalg.lstsq(X, y, rcond=None)[0])[0, 1]
    pior = min(cor, key=cor.get)
    r.append(_linha("V11", "A05", "Custo direto de cada categoria acompanha dólar e commodities com 60 a 90 dias de atraso", f"menor correlação: {num(cor[pior], 2)} em {pior}", "0,80", cor[pior] >= 0.80, "avisa"))
    tot12 = {k: -pd.Series(R[k]).rolling(365).sum().iloc[-1] for k in (201, 202, 204, 205, 310)}
    soma = sum(tot12.values())
    alvo = b.cad.p["custo"]["alvo_custo_total"]
    part = {"materiais": tot12[201] / soma, "manufatura": tot12[202] / soma, "logistica": tot12[204] / soma, "garantia": tot12[205] / soma, "sga": tot12[310] / soma}
    pior = max(abs(part[k] - alvo[k]) for k in alvo)
    r.append(_linha("V12", "A07", "Custo total dividido em 70, 7, 5, 3 e 15", " · ".join(f"{ROTULO.get(k, k)} {num(part[k] * 100, 1)}%" for k in part), "1 p.p. de cada alvo", pior <= 0.01, "avisa"))
    neg = int((t["fato_estoque_diario"]["estoque_final_un"] < 0).sum())
    r.append(_linha("V13", "A07", "Nenhum estoque negativo", f"{neg} casos", "0", neg == 0))
    # Fiscal
    im = t["fato_impostos_mensal"]
    velho = im[(im["ano_mes"] >= "2027-01") & im["tributo"].isin(["PIS e Cofins", "IPI"])]
    novo = im[(im["ano_mes"] < "2027-01") & im["tributo"].isin(["CBS", "IBS"])]
    r.append(_linha("V14", "A06", "Tributo certo em cada regime (CBS e IBS só a partir de 2027)", "regimes separados" if velho.empty and novo.empty else "mistura de regimes", "sem mistura", velho.empty and novo.empty))
    dif = (v["receita_bruta"] - v["incentivos"] - v["impostos"] - v["receita_liquida"]).abs().max()
    r.append(_linha("V15", "A06", "Receita bruta menos incentivos e impostos igual à líquida, linha a linha", f"maior diferença de R$ {num(dif)}", "R$ 0", dif == 0))
    # Dados e BI
    dup = int(v.duplicated(["data", "produto_id", "cliente_id", "uf"]).sum())
    r.append(_linha("V16", "A09", "Sem venda duplicada", f"{dup} repetidas", "0", dup == 0))
    dias = pd.date_range(b.ini_pub, b.fim)
    falta = len(set(dias) - set(v["data"].unique()))
    r.append(_linha("V17", "A09", "Todos os dias carregados", f"{falta} dias sem dado", "0", falta == 0))
    nulos = int(sum(d.isna().sum().sum() for n, d in t.items() if n.startswith("fato_") and n not in ("fato_demonstracoes_trimestrais", "fato_kpi_diario")))
    r.append(_linha("V18", "A09", "Sem campo vazio nas tabelas", f"{nulos} vazios", "0", nulos == 0))
    ok = v["cliente_id"].isin(t["dim_cliente"]["cliente_id"]).all() and v["produto_id"].isin(prod.index).all() and v["uf"].isin(t["dim_uf"]["uf"]).all()
    r.append(_linha("V19", "A09", "Toda venda tem produto, cliente e estado cadastrados", "completo" if ok else "faltam cadastros", "completo", bool(ok)))
    s = t["fato_resumo_diario"]
    dif = abs(s[s["cenario"] == "Real"]["receita_liquida"].sum() - v["receita_liquida"].sum())
    r.append(_linha("V20", "A09", "Resumo diário igual ao detalhe de vendas", f"diferença de R$ {num(dif)}", "R$ 0", dif == 0))
    # as cinco abaixo nasceram da auditoria independente
    pv = x[x["em_recuperacao_judicial"] > 0].groupby("data")[["em_recuperacao_judicial", "provisao_perda"]].sum()
    ev = [e for e in b.cad.p.get("credito_evento", []) if pd.Timestamp(e["data"]) <= fim]
    cobre = all((pv.loc[pd.Timestamp(e["data"]):, "provisao_perda"] >= 0.30 * pv.loc[pd.Timestamp(e["data"]):, "em_recuperacao_judicial"]).all() for e in ev)
    r.append(_linha("V21", "A02", "Cliente em recuperação judicial fica na carteira, com provisão", "provisão presente em todos os dias" if cobre else "dias sem provisão", "ao menos 30% do saldo", bool(cobre), "avisa"))
    q = x.sort_values(["cliente_id", "data"])
    mov = q["faturado_no_dia"] - q["recebido_no_dia"] - q["seguro_recebido_no_dia"] - q["baixado_no_dia"]
    dif = (q.groupby("cliente_id")["saldo_a_receber"].diff() - mov)[q["cliente_id"].duplicated()].abs().max()
    r.append(_linha("V22", "A04", "Carteira de cada cliente: saldo anterior mais notas menos recebimentos e baixas", f"maior diferença de R$ {num(dif, 2)}", "R$ 5", dif < 5))
    fo = t["fato_fornecedores_diario"]
    bl = t["fato_balanco_mensal"]
    u = bl["ano_mes"].max()
    dif = abs(fo[fo["data"] == fim]["saldo_a_pagar"].sum() - bl[(bl["ano_mes"] == u) & bl["conta"].str.startswith("Fornecedores")]["saldo"].sum())
    r.append(_linha("V23", "A04", "Fornecedores por dia iguais ao balanço", f"diferença de R$ {num(dif, 2)}", "R$ 1", dif < 1))
    chaves = {"produto_id": "dim_produto", "cliente_id": "dim_cliente", "uf": "dim_uf", "categoria": "dim_categoria", "marca": "dim_marca", "canal": "dim_canal", "conta_id": "dim_conta",
              "agente_id": "dim_agente", "insumo": "dim_insumo"}
    ruins = []
    for n, d in t.items():
        if n.startswith("fato_"):
            if not any(str(d[c_].dtype).startswith("datetime") for c_ in d.columns):
                ruins.append(f"{n} sem data")
            ruins += [f"{n}.{c_}" for c_, dim in chaves.items() if c_ in d.columns and not set(d[c_].unique()) <= set(t[dim][c_])]
    r.append(_linha("V24", "A09", "Todo fato tem data de calendário e chaves que existem nos cadastros", "completo" if not ruins else ", ".join(ruins[:4]), "completo", not ruins))
    s = t["fato_resumo_diario"]
    s = s[(s["cenario"] == "Real") & (s["canal"] == "D2C")].groupby("data")[["receita_liquida", "dcm"]].sum()
    cal = t["dim_calendario"].set_index("data")["evento_varejo"]
    quedas = []
    for ano in sorted({d.year for d in s.index}):
        bf = cal[(cal == "Black Friday") & (cal.index.year == ano)].index[0]
        if bf + pd.Timedelta(days=3) <= fim:
            sem, antes = s.loc[bf - pd.Timedelta(days=4): bf + pd.Timedelta(days=3)].sum(), s.loc[bf - pd.Timedelta(days=60): bf - pd.Timedelta(days=30)].sum()
            quedas.append((antes["dcm"] / antes["receita_liquida"] - sem["dcm"] / sem["receita_liquida"]) * 100)
    r.append(_linha("V25", "A08", "Black Friday custa margem: DCM da venda direta cai na semana", f"queda de {num(min(quedas), 1)} a {num(max(quedas), 1)} p.p." if quedas else "sem Black Friday no período",
                    "ao menos 3 p.p.", not quedas or min(quedas) >= 3, "avisa"))
    lo, hi = b.cad.p["volume"]["pecas_por_mes"]
    q = z.groupby("ano_mes")["quantidade"].sum()
    q = q if fim.is_month_end else q.iloc[:-1]                         # o mês corrente ainda não terminou
    r.append(_linha("V26", "A07", "Volume mensal entre 600 mil e 900 mil peças, com reposição", f"de {num(q.min() / 1e3)} mil ({q.idxmin()}) a {num(q.max() / 1e3)} mil ({q.idxmax()})",
                    f"{num(lo / 1e3)} mil a {num(hi / 1e3)} mil", q.min() >= lo and q.max() <= hi, "avisa"))
    return pd.DataFrame(r)


def assinatura(df, ate):
    """Impressão digital do passado: se mudar, alguém mexeu em número já publicado."""
    d = df[df["data"] <= ate]
    return hashlib.sha256(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes()).hexdigest()[:16]
