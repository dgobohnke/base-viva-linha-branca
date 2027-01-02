"""Dados do painel executivo (painel/index.html): um JSON só, refeito todo dia pela rotina.

    python -m motor.painel_executivo        refaz a partir de dados/parquet, sem rodar o motor

O painel responde três perguntas: o que é o negócio, como está a performance e como fechamos o ano.
Aqui ficam as contas e as frases. A página só desenha. Valores em R$ mil, salvo indicação.
"""
import csv
import json

import numpy as np
import pandas as pd

from .calendario import MESES
from .config import CONFIG, DADOS, Cadastro
from .pagina import MENOS, num, pct

GRUPO_RJ = ["Casas Bahia", "Ponto (ex Via Varejo)"]
NOME_RJ = "Grupo Casas Bahia"
NOME = {"Air treatment": "Ar-condicionado"}              # nome que aparece no painel; na base continua o da companhia
NOME_CANAL = {"D2C": "Venda direta", "B2B": "Empresas"}
CONTAS = {"receita": 104, "mb": 203, "dcm": 206, "ebit": 400}
MED = ["receita_liquida", "margem_bruta", "dcm"]
# linha do caixa -> grupo e nome curto nas fitas
USOS = {3: ("Materiais", "Via risco sacado"), 4: ("Materiais", "Pagos direto ao fornecedor"), 7: ("Impostos", "Impostos sobre vendas"), 9: ("Impostos", "IR e CSLL"),
        6: ("Pessoas e operação", "Folha e encargos"), 5: ("Pessoas e operação", "Serviços, frete e despesas"), 8: ("Pessoas e operação", "Garantia e assistência"),
        12: ("Investimento", "Fábricas e tecnologia"), 13: ("Bancos e acionistas", "Juros da dívida"), 11: ("Bancos e acionistas", "Encargos e câmbio"),
        15: ("Bancos e acionistas", "Amortização de dívida"), 16: ("Bancos e acionistas", "Dividendos")}


# ---------- texto ----------
def rs(v, casas=None, sinal=False):
    """R$ por extenso curto: 9,80 bi, 261 mi."""
    a = abs(v)
    s = MENOS if v < 0 and a >= 0.5e6 else "+" if sinal and v > 0 else ""
    return f"{s}R$ " + (num(a / 1e9, 2 if casas is None else casas) + " bi" if a >= 999.5e6 else num(a / 1e6, casas or 0) + " mi")


def mi(v):
    return num(abs(v) / 1e6)


def parte(x):
    """Fração em palavras quando ela é redonda."""
    for alvo, nome in ((1 / 2, "metade"), (1 / 4, "um quarto"), (1 / 3, "um terço"), (2 / 3, "dois terços"), (3 / 4, "três quartos")):
        if abs(x - alvo) <= 0.015:
            return nome
    return pct(x, 0)


def em(mes):
    return f"{MESES[mes - 1]}"


def frase_ponte(ef, dif):
    """As duas maiores causas na direção do desvio, com câmbio e commodities em saldo, e a maior compensação."""
    cam = ef["Câmbio"]
    g = {"volume e mix": ef["Volume"] + ef["Mix de produtos"], "as matérias-primas": cam + ef["Commodities"] + ef["Inflação de insumos"], "preço e canal": ef["Preço e canal"], "fábrica, frete e garantia": ef["Manufatura, frete e garantia"]}
    lado = -1 if dif < 0 else 1
    causas = sorted((n for n in g if g[n] * lado >= 0.5e6), key=lambda n: -g[n] * lado)[:2]
    contra = max(g, key=lambda n: -g[n] * lado)
    if not causas:
        return ""
    v = "tiraram" if dif < 0 else "somaram"
    extra = " (já com a ajuda do câmbio)" if "as matérias-primas" in causas and dif < 0 and cam > 0.2 * abs(g["as matérias-primas"]) else ""
    nome = [n + (extra if n == "as matérias-primas" else "") for n in causas]
    p = f"{nome[0]} {v} {rs(abs(g[causas[0]]))}" + (f" e {nome[1]}, {rs(abs(g[causas[1]]))}" if len(causas) > 1 else "")
    if -g[contra] * lado > 0.25 * abs(dif) and -g[contra] * lado >= 1e6:
        p += f"; {contra} {'devolveram' if dif < 0 else 'tiraram'} {rs(abs(g[contra]))}"
    return p


class Painel:
    def __init__(self, t, cad, meta):
        self.t, self.cad, self.meta = t, cad, meta
        v = t["fato_vendas"]
        self.fim = pd.Timestamp(v["data"].max())
        self.ano = self.fim.year if (self.fim.month, self.fim.day) == (12, 31) else self.fim.year - 1
        self.prod, self.cli = t["dim_produto"].reset_index(drop=True), t["dim_cliente"].reset_index(drop=True)
        self.cats = t["dim_categoria"].sort_values("ordem")["categoria"].tolist()
        self.rot = [NOME.get(n, n) for n in self.cats]
        self.canais = t["dim_canal"].sort_values("ordem")["canal"].tolist()
        self.marcas = t["dim_marca"].sort_values("ordem")["marca"].tolist()
        self.uf = t["dim_uf"].set_index("uf")
        pi = pd.Series(range(len(self.prod)), index=self.prod["produto_id"])
        ci = pd.Series(range(len(self.cli)), index=self.cli["cliente_id"])
        self.v = pd.DataFrame({"data": v["data"], "p": pi.reindex(v["produto_id"]).to_numpy(), "c": ci.reindex(v["cliente_id"]).to_numpy(), "uf": v["uf"].to_numpy(), "q": v["quantidade"],
                               "r": v["receita_liquida"], "m": v["margem_bruta"], "d": v["dcm"], "i": v["incentivos"], "b": v["receita_bruta"]})
        self.v["k"] = self.prod["categoria"].map({n: i for i, n in enumerate(self.cats)}).to_numpy()[self.v["p"]]
        self.res = t["fato_resumo_diario"]
        dr = t["fato_resultado_diario"]
        self.pl = dr[dr["conta_id"].isin(CONTAS.values())]
        self.caixa = t["fato_saldo_caixa_diario"].set_index("data")

    # ---------- períodos ----------
    def periodos(self):
        f, a = self.fim, self.ano
        fechado = f if f.is_month_end else f.replace(day=1) - pd.Timedelta(days=1)
        ini3 = (fechado.to_period("M") - 2).to_timestamp()
        p = [dict(id="ano", rotulo=f"Ano de {a}", quando=f"em {a}", de=f"{a}-01-01", ate=f"{a}-12-31", antes=str(a - 1))]
        if f.year > a and f.month >= 2:
            p.append(dict(id="ytd", rotulo=f"{f.year} até {f:%d/%m}", quando=f"em {f.year}, até {f:%d/%m}", de=f"{f.year}-01-01", ate=f"{f:%Y-%m-%d}", antes=f"mesmo período de {f.year - 1}"))
        p.append(dict(id="tri", rotulo=f"{em(ini3.month).capitalize()} a {em(fechado.month)}", quando=f"de {em(ini3.month)} a {em(fechado.month)}", de=f"{ini3:%Y-%m-%d}", ate=f"{fechado:%Y-%m-%d}",
                      antes=f"mesmos meses de {ini3.year - 1}"))
        m0 = f.replace(day=1)
        nome = em(f.month).capitalize()
        p.append(dict(id="mes", rotulo=f"{nome} de {f.year}" if f.is_month_end else f"{nome} até {f:%d/%m}", quando=f"em {em(f.month)}" if f.is_month_end else f"em {em(f.month)}, até {f:%d/%m}",
                      de=f"{m0:%Y-%m-%d}", ate=f"{f:%Y-%m-%d}", antes=f"{em(f.month)} de {f.year - 1}"))
        if a - 1 >= self.v["data"].min().year:
            p.append(dict(id="ant", rotulo=f"Ano de {a - 1}", quando=f"em {a - 1}", de=f"{a - 1}-01-01", ate=f"{a - 1}-12-31", antes=str(a - 2)))
        for x in p:
            d0, d1 = pd.Timestamp(x["de"]), pd.Timestamp(x["ate"])
            x["meses_cheios"] = bool(d0.day == 1 and d1.is_month_end)
            x["_a"], x["_b"] = d0, d1
            x["_a1"], x["_b1"] = d0 - pd.DateOffset(years=1), (d1 - pd.DateOffset(years=1) if not (d1.is_month_end and x["meses_cheios"]) else (d1 - pd.DateOffset(years=1)) + pd.offsets.MonthEnd(0))
        return p

    @staticmethod
    def _corta(df, a, b, col="data"):
        return df[(df[col] >= a) & (df[col] <= b)]

    def um_periodo(self, p):
        v, v1 = self._corta(self.v, p["_a"], p["_b"]), self._corta(self.v, p["_a1"], p["_b1"])
        tem1 = len(v1) > 0
        res = self._corta(self.res, p["_a"], p["_b"])
        orc = res[res["cenario"] == "Orçado"]
        pl, pl1 = self._corta(self.pl, p["_a"], p["_b"]), self._corta(self.pl, p["_a1"], p["_b1"])
        k = {}
        for n, c in CONTAS.items():
            x = pl[pl["conta_id"] == c].groupby("cenario")["valor"].sum()
            k[n] = [x.get("Real", 0.0), x.get("Orçado", 0.0), pl1[(pl1["conta_id"] == c) & (pl1["cenario"] == "Real")]["valor"].sum() if tem1 else None]
        o = {"k": {n: [None if z is None else round(z / 1e3) for z in x] for n, x in k.items()}, "pecas": [int(v["q"].sum()), int(v1["q"].sum()) if tem1 else None]}

        def quadro(nomes, col_v, col_o):
            g, h = v.groupby(col_v)[["r", "m", "d", "q"]].sum(), v1.groupby(col_v)[["r", "m", "d"]].sum()
            b = orc.groupby(col_o)[MED].sum()
            out = []
            for i, n in enumerate(nomes):
                a = g.loc[i] if i in g.index else pd.Series(0.0, g.columns)
                z = h.loc[i] if i in h.index else pd.Series(0.0, h.columns)
                y = b.loc[n] if n in b.index else pd.Series(0.0, b.columns)
                out.append([round(a["r"] / 1e3), round(a["m"] / 1e3), round(a["d"] / 1e3), *(round(y[c] / 1e3) for c in MED), *((round(z[c] / 1e3) for c in "rmd") if tem1 else (None,) * 3), int(a["q"])])
            return out

        marca = self.prod["marca"].map({n: i for i, n in enumerate(self.marcas)}).to_numpy()
        canal = self.cli["canal"].map({n: i for i, n in enumerate(self.canais)}).to_numpy()
        v = v.assign(ma=marca[v["p"]], ca=canal[v["c"]])
        v1 = v1.assign(ma=marca[v1["p"]], ca=canal[v1["c"]])
        o["cat"], o["marca"], o["canal"] = quadro(self.cats, "k", "categoria"), quadro(self.marcas, "ma", "marca"), quadro(self.canais, "ca", "canal")
        # orçado por categoria e canal: receita, margem bruta e DCM
        g = orc.groupby(["categoria", "canal"])[MED].sum()
        o["orc_cc"] = [[[round(g[c].get((a, b), 0) / 1e3) for c in MED] for b in self.canais] for a in self.cats]
        s = self.caixa["caixa_final"]
        o["caixa"] = [round(s[p["_b"]] / 1e3), round(s.get(p["_a"] - pd.Timedelta(days=1), np.nan) / 1e3) if p["_a"] - pd.Timedelta(days=1) in s.index else None, round(self.cad.p["caixa"]["caixa_minimo"] * 1e3)]
        # estados
        g = v.groupby(["uf", "k"])[["r", "m", "d"]].sum() / 1e3
        h = v1.groupby(["uf", "k"])["r"].sum() / 1e3
        lp, lc = v.groupby(["uf", "p"])["r"].sum(), v.groupby(["uf", "c"])["r"].sum()
        ou = None
        if p["meses_cheios"]:
            z = self.t["fato_orcamento_uf_mensal"]
            ou = self._corta(z, p["_a"], p["_b"], "data_mes").groupby("uf")["receita_liquida"].sum() / 1e3
        nk = range(len(self.cats))
        o["uf"] = {u: {"r": [round(g["r"].get((u, i), 0)) for i in nk], "m": [round(g["m"].get((u, i), 0)) for i in nk], "d": [round(g["d"].get((u, i), 0)) for i in nk],
                       "a": [round(h.get((u, i), 0)) for i in nk] if tem1 else None, "o": None if ou is None else round(ou.get(u, 0)), "p": int(lp[u].idxmax()), "c": int(lc[u].idxmax())}
                   for u in self.uf.index if u in lp.index.get_level_values(0)}
        # clientes
        g, h = v.groupby("c")[["r", "m", "d", "i", "b"]].sum() / 1e3, v1.groupby("c")["r"].sum() / 1e3
        oc = None
        if p["meses_cheios"]:
            z = self.t["fato_orcamento_cliente_mensal"]
            oc = self._corta(z, p["_a"], p["_b"], "data_mes").groupby("cliente_id")["receita_liquida"].sum().reindex(self.cli["cliente_id"]).fillna(0).to_numpy() / 1e3
        cr = self.t["fato_contas_receber_diario"]
        cr = cr[cr["data"] == p["_b"]].set_index("cliente_id")[["saldo_a_receber", "em_recuperacao_judicial"]].reindex(self.cli["cliente_id"]).fillna(0).to_numpy() / 1e3
        # por cliente: receita, margem bruta, DCM, incentivos, receita bruta, um ano antes, orçado, saldo a receber e parte em recuperação judicial no último dia do período
        o["cli"] = [[*(round(g[c].get(i, 0)) for c in "rmdib"), round(h.get(i, 0)) if tem1 else None, None if oc is None else round(oc[i]), round(cr[i][0]), round(cr[i][1])] for i in range(len(self.cli))]
        # matriz: produto x cliente
        g, h = v.groupby(["p", "c"])[["r", "m", "d", "i", "b"]].sum() / 1e3, v1.groupby(["p", "c"])["r"].sum().rename("a") / 1e3
        m = g.join(h, how="outer").fillna(0)
        m = m.round(1).where(m.abs() >= 1e3, m.round(2)).reset_index()                       # valor pequeno leva mais uma casa, para a margem bater com a da base
        m = m[(m["r"] != 0) | (m["a"] != 0)].astype({"i": int, "b": int})
        o["mx"] = {c: m[c].tolist() for c in ["p", "c", "r", "m", "d", "i", "b"] + (["a"] if tem1 else [])}
        # ponte da DCM
        z = self.t["fato_ponte_mensal"]
        z = z[(z["ano_mes"] >= f"{p['_a']:%Y-%m}") & (z["ano_mes"] <= f"{p['_b']:%Y-%m}")].groupby(["ordem", "efeito"])["valor"].sum().reset_index()
        ef = {a.efeito: a.valor for a in z.itertuples() if not a.efeito.startswith("DCM")}
        o["ponte"] = [["DCM orçada", round(k["dcm"][1] / 1e3)], *[[n.replace("Manufatura", "Fábrica"), round(x / 1e3)] for n, x in ef.items()], ["DCM realizada", round(k["dcm"][0] / 1e3)]]
        o["frases"] = self._frases(p, o, k, ef, v)
        return o

    def _frases(self, p, o, k, ef, v):
        q = p["quando"]
        rt, rk = k["receita"], o["cat"][0]
        dif = k["dcm"][0] - k["dcm"][1]
        fr = {"negocio": f"Vendemos {rs(rt[0], 1 if rt[0] >= 1e9 else 0)} {q}: refrigeração é {parte(rk[0] * 1e3 / rt[0])} da receita e {parte(rk[2] * 1e3 / k['dcm'][0])} da margem de contribuição direta (DCM).",
              "performance": f"A DCM ficou {rs(abs(dif)) if abs(dif) >= 1e6 else f'R$ {abs(dif) / 1e3:.0f} mil'} {'abaixo' if dif < 0 else 'acima'} do orçado {q}" + (": " if (fp := frase_ponte(ef, dif)) else "") + fp + "." if abs(dif) >= 0.005 * abs(k["dcm"][1]) else f"A DCM fechou no orçado {q}, com {rs(k['dcm'][0])}."}
        # mapa: margem bruta não enxerga o frete
        g = pd.DataFrame({u: {"r": sum(x["r"]), "m": sum(x["m"]), "d": sum(x["d"])} for u, x in o["uf"].items()}).T.groupby(self.uf["regiao"]).sum()
        a, b = (g["m"] / g["r"]).idxmax(), (g["d"] / g["r"]).idxmin()
        pa, pb = pct(g.at[a, "m"] / g.at[a, "r"]), pct(g.at[b, "d"] / g.at[b, "r"])
        sp = sum(o["uf"]["SP"]["r"]) / g["r"].sum()
        fv = self._corta(self.t["fato_vendas"], p["_a"], p["_b"])
        fv = fv.groupby(self.uf["regiao"].reindex(fv["uf"]).to_numpy())[["custo_logistica", "custo_garantia", "receita_liquida"]].sum()
        pesa = lambda c: (fv[c] / fv["receita_liquida"]).idxmax() == a
        por = "o frete pesa" if pesa("custo_logistica") else "a garantia pesa" if pesa("custo_garantia") else "frete e garantia somados pesam"
        fr["mapa"] = (f"O {a} tem a maior margem bruta ({pa}) e a menor DCM ({pb}), porque {por} mais lá." if a == b else
                      f"O {a} tem a maior margem bruta ({pa}). Depois de frete e garantia, a menor DCM é do {b} ({pb}).") + f" São Paulo sozinho faz {pct(sp, 0)} da receita."
        # marcas: quem vende mais produtos e quem vende mais caro (peças de reposição ficam fora da conta)
        mr = [x[0] for x in o["marca"]]
        z = v[~v["k"].isin([i for i, n in enumerate(self.rot) if n == "Peças de reposição"])].groupby("ma")[["r", "q"]].sum()
        ld = int(np.argmax(mr))
        fr["marcas"] = ("As duas dividem a receita quase ao meio." if len(mr) == 2 and mr[ld] < 0.53 * sum(mr) else f"A {self.marcas[ld]} faz {pct(mr[ld] / sum(mr), 0)} da receita.")
        if len(z) == 2 and (z["q"] > 0).all():
            x, y = z["q"].idxmax(), (z["r"] / z["q"]).idxmax()
            mi = lambda q: f"{q / 1e6:.1f} milhões".replace(".", ",") if q >= 1.95e6 else (f"{q / 1e3:,.0f} mil" if q >= 1e4 else f"{q:,.0f}").replace(",", ".")
            igual = mi(z["q"].max()) == mi(z["q"].min())                                          # começo de mês: pouca venda, o arredondamento esconde a diferença
            un = lambda i: f"{z.at[i, 'q']:,.0f}".replace(",", ".") if igual else mi(z.at[i, "q"])
            pm = lambda i: f"R$ {z.at[i, 'r'] / z.at[i, 'q']:,.0f}".replace(",", ".")
            quem = "a " + self.marcas[y] + ", mais caro" if y != x else "mais caro"
            fr["marcas"] = (fr["marcas"][:-1] + f": vende mais produtos ({un(x)} contra {un(1 - x)}) e {quem}, a {pm(y)}" if x == ld and "ao meio" not in fr["marcas"] else
                            fr["marcas"] + f" A {self.marcas[x]} vende mais produtos ({un(x)} contra {un(1 - x)}) e {quem}: {pm(y)}") + f" por produto, em média, contra {pm(1 - y)}."
        # clientes
        c = self.cli["cliente"].tolist()
        rj = [c.index(n) for n in GRUPO_RJ if n in c]
        g = self.cli["grupo_economico"]
        fora = ~g.isin(["Venda própria", "Diversos", "Assistências técnicas"])
        cinco = pd.Series([x[0] for x in o["cli"]])[fora.to_numpy()].groupby(g[fora].to_numpy()).sum().nlargest(5)
        fr["clientes"] = f"Cinco grupos de fora da companhia somam {pct(cinco.sum() * 1e3 / rt[0], 0)} da receita. {cinco.index[0]} lidera, com {pct(cinco.iloc[0] * 1e3 / rt[0])}."
        if p["meses_cheios"]:
            z = self._corta(self.t["fato_orcamento_cliente_mensal"], p["_a"], p["_b"], "data_mes")
            z = z[z["cliente_id"].isin(self.cli["cliente_id"].iloc[rj])]
            d_r, d_d = sum(o["cli"][i][0] for i in rj) * 1e3 - z["receita_liquida"].sum(), sum(o["cli"][i][2] for i in rj) * 1e3 - z["dcm"].sum()
            f_r, f_d = rt[0] - rt[1], dif
            if d_r < -20e6 and f_r < 0:
                tudo = "mais do que tudo o que faltou na"
                q1, q2 = d_r / f_r, d_d / f_d if f_d < 0 else 0
                fr["clientes"] += f" O {NOME_RJ} comprou {rs(-d_r)} a menos que o orçado: " + (
                    f"{tudo} receita e na DCM." if q1 > 1 and q2 > 1 else (f"{pct(q1, 0)} do que faltou na" if q1 <= 1 else tudo) + " receita" + (f" e {pct(q2, 0)} do que faltou na DCM." if 0 < q2 <= 1 else "."))
        # matriz: onde vende sem ganhar
        g = v.groupby(["k", "ca"])[["r", "m", "d"]].sum()
        z = g[((g["d"] / g["r"]).round(3) < 0.02) & (g["r"] > 0)]                     # pelo número que a tela mostra, com uma casa
        ch = [(n, x[2] / x[0], x[0] / x[3] - 1) for n, x in zip(self.canais, o["canal"]) if x[0] and x[3]]
        n, dc, dv = min(ch, key=lambda x: x[1])
        fr["matriz"] = f"{NOME_CANAL.get(n, n)} tem a menor DCM entre os canais ({pct(dc)}) e " + (f"foi o único acima do orçado ({pct(dv, 0, True)})." if dv > 0.005 and sum(x[2] > 0.005 for x in ch) == 1 else f"vendeu {pct(abs(dv), 0)} {'acima' if dv > 0 else 'abaixo'} do orçado.")
        if z["r"].sum() >= 1e6:
            nomes = [self.rot[i] for i in z.groupby(level=0)["r"].sum().sort_values(ascending=False).index[:2]]
            fr["matriz"] += f" Há {rs(z['r'].sum())} de receita em combinações com DCM abaixo de 2%, {'quase tudo em' if len(nomes) == 1 else 'a maior parte em'} {' e '.join(n.lower() for n in nomes)}. Levar todas a 2% renderia {rs((0.02 * z['r'] - z['d']).sum())}."
        return fr

    # ---------- série mensal ----------
    def mensal(self):
        d = self.t["fato_resultado_diario"]
        ini = (self.fim.to_period("M") - 23).to_timestamp()
        d = d[(d["data"] >= ini) & (d["data"] <= self.fim) & d["conta_id"].isin(CONTAS.values())]
        g = (d.assign(am=d["data"].dt.strftime("%Y-%m")).pivot_table(index="am", columns=["cenario", "conta_id"], values="valor", aggfunc="sum") / 1e3).round()
        out = {"meses": list(g.index), "parcial": not self.fim.is_month_end}
        for n, c in CONTAS.items():
            out[n], out[n + "_orc"] = g[("Real", c)].astype(int).tolist(), g[("Orçado", c)].astype(int).tolist()
        q = self.v[self.v["data"] >= ini]
        out["pecas"] = q.groupby(q["data"].dt.strftime("%Y-%m"))["q"].sum().reindex(g.index).astype(int).tolist()
        x = pd.DataFrame({"a": g[("Real", 206)] / g[("Real", 104)], "b": g[("Orçado", 206)] / g[("Orçado", 104)]})
        x = x[[m[:4] == str(self.ano) for m in x.index]]
        pior, ult = (x["a"] - x["b"]).idxmin(), x.index[-1]
        du = x.at[ult, "a"] - x.at[ult, "b"]
        out["frase"] = (f"{em(int(pior[5:])).capitalize()} foi o mês mais distante do orçado em {self.ano} ({pct(x.at[pior, 'a'])} contra {pct(x.at[pior, 'b'])}). "
                        + (f"{em(int(ult[5:])).capitalize()} voltou ao percentual orçado." if abs(du) <= 0.005 else f"{em(int(ult[5:])).capitalize()} fechou {num(abs(du) * 100, 1)} p.p. {'acima' if du > 0 else 'abaixo'}."))
        return out

    # ---------- de cada R$ 100 ----------
    def cem(self, pl):
        r = pl[104][0]
        x = [("Materiais", -pl[201][0]), ("Fábrica", -pl[202][0]), ("Frete", -pl[204][0]), ("Garantia", -pl[205][0]), ("Despesas administrativas", -pl[310][0]),
             ("Crédito perdido e ociosidade", -(pl[320][0] + pl[315][0]))]
        return [[n, round(100 * z / r, 2)] for n, z in x] + [["Resultado operacional", round(100 * pl[400][0] / r, 2)]]

    # ---------- custo ----------
    def custo(self):
        m = self.t["fato_mercado_diario"]
        ini = (pd.Timestamp(f"{self.ano}-12-31").to_period("M") - 35).to_timestamp()
        m = m[(m["data"] >= ini) & (m["data"] <= f"{self.ano}-12-31")]
        g = m.groupby(m["data"].dt.strftime("%Y-%m"))[["dolar", "ipp_resinas", "ipp_siderurgia", "cobre_usd_t", "aluminio_usd_t", "petroleo_brent_usd"]].mean()
        g["cobre_usd_t"] *= g["dolar"]                                      # cobre e alumínio são cotados em dólar: o que pesa no custo é o preço em reais
        g["aluminio_usd_t"] *= g["dolar"]
        a, b = g[g.index.str[:4] == str(self.ano)].mean(), g[g.index.str[:4] == str(self.ano - 1)].mean()
        z = self.t["fato_materiais_mensal"]
        z = z[z["ano_mes"].str[:4] == str(self.ano)]
        ef = z.groupby("insumo")[["efeito_commodity", "efeito_cambio", "efeito_inflacao"]].sum() / 1e6
        cam = self.cad.p["orcamento"].get(str(self.ano), {}).get("cambio")
        usd = m[m["data"].dt.year == self.ano]["dolar"]
        ult = m["dolar"].iloc[-1]
        linhas = [("Dólar", "dolar", -ef["efeito_cambio"].sum(), f"média de R$ {num(usd.mean(), 2)}, orçado a R$ {num(cam, 2)}; fechou a R$ {num(ult, 2)}"),
                  ("Resinas plásticas", "ipp_resinas", -ef.at["Resinas plásticas", "efeito_commodity"], "preço ao produtor no Brasil"),
                  ("Aço", "ipp_siderurgia", -ef.at["Aço", "efeito_commodity"], "preço ao produtor no Brasil"),
                  ("Cobre", "cobre_usd_t", -ef.at["Cobre", "efeito_commodity"], "cotação internacional, em reais"),
                  ("Alumínio", "aluminio_usd_t", -ef.at["Alumínio", "efeito_commodity"], "cotação internacional, em reais")]
        brent = g["petroleo_brent_usd"]
        brent = brent[brent.index.str[:4] == str(self.ano)].mean() / brent[brent.index.str[:4] == str(self.ano - 1)].mean() - 1
        nota = {"Resinas plásticas": f"preço ao produtor no Brasil. O petróleo {'subiu' if brent > 0 else 'caiu'} {pct(abs(brent), 0)}" if abs(brent) >= 0.1 else "preço ao produtor no Brasil"}
        (jan, fev, mar), _ = self.chegada()
        vai = lambda x: f"{pct(abs(x))} {'mais caro' if x >= 0 else 'mais barato'}"
        return {"meses": list(g.index), "linhas": [dict(n=n, serie=[round(x / g[c].iloc[0] * 100, 1) for x in g[c]], var=round(a[c] / b[c] - 1, 4), efeito=round(e, 1), nota=nota.get(n, t)) for n, c, e, t in linhas],
                "formacao": [round(x, 4) for x in (jan, fev, mar)], "frase": f"O mercado dos últimos 90 dias já definiu o custo do começo de {self.ano + 1}: contra o fim de dezembro, janeiro sai {vai(jan)} e fevereiro, {vai(fev) if jan * fev < 0 else pct(abs(fev))}."}

    def chegada(self):
        """O custo de hoje usa o mercado de 60 a 90 dias atrás. Então o de janeiro e o de fevereiro já estão definidos, e março repete o mercado de dezembro.
        Devolve a alta contra dezembro nesses três momentos e o efeito em 12 meses sobre os gastos do ano."""
        a, d1, lag = self.ano, pd.Timestamp(f"{self.ano}-12-31"), int(self.cad.p["custo"]["defasagem_ini"])
        c = self.t["fato_custo_indice_diario"]
        hoje, fut = (c.pivot(index="data", columns="categoria", values=x) for x in ("indice_materiais", "indice_materiais_em_formacao"))
        m = self.t["fato_resumo_diario"]
        m = m[(m["cenario"] == "Real") & (m["data"].dt.year == a)]
        gasto = m.groupby([m["data"].dt.month, "categoria"])["custo_materiais"].sum().unstack()
        alta = []
        for mes in range(1, 13):
            dias = pd.period_range(f"{a + 1}-{mes:02d}", periods=1, freq="M")[0]
            dias = pd.date_range(dias.start_time, dias.end_time.normalize()) - pd.Timedelta(days=lag)
            dias = dias[dias <= d1] if (dias <= d1).any() else pd.DatetimeIndex([d1])
            alta.append(fut.loc[dias].mean() / hoje.loc[d1] - 1)
        alta = pd.DataFrame(alta, index=range(1, 13))
        medio = (alta * gasto).sum(axis=1) / gasto.sum(axis=1)
        return (float(medio[1]), float(medio[2]), float(medio[3])), float((alta * gasto).sum().sum())

    def previsto(self):
        """Quanto dessa alta o orçamento do ano seguinte já tem: custo de materiais por peça orçado, mês a mês, contra o realizado em dezembro, sobre os gastos do ano."""
        a, o = self.ano, self.t["fato_orcamento_produto_mensal"]
        v = self.t["fato_vendas"]
        v = v[v["data"].dt.year == a]
        mes = v["data"].dt.month
        gasto = v.groupby([v["produto_id"], mes])["custo_materiais"].sum().unstack()
        dz = v[mes == 12].groupby("produto_id")[["custo_materiais", "quantidade"]].sum()
        o = o[o["data_mes"].dt.year == a + 1]
        if o.empty:
            return 0.0
        orc = o["custo_materiais"] / o["quantidade"].where(o["quantidade"] > 0)
        orc = orc.groupby([o["produto_id"], o["data_mes"].dt.month]).mean().unstack()
        return float((orc.div(dz["custo_materiais"] / dz["quantidade"], axis=0).sub(1) * gasto).sum().sum())

    # ---------- fechamento do ano ----------
    def fechamento(self):
        a, t = self.ano, self.t
        d0, d1 = pd.Timestamp(f"{a}-01-01"), pd.Timestamp(f"{a}-12-31")
        m = t["fato_resultado_mensal"]
        g = m[m["ano_mes"].str[:4].isin([str(a), str(a - 1)])].assign(ano=lambda x: x["ano_mes"].str[:4]).groupby(["conta_id", "cenario", "ano"])["valor"].sum()
        pl = {c: (g.get((c, "Real", str(a)), 0.0), g.get((c, "Orçado", str(a)), 0.0), g.get((c, "Real", str(a - 1)), 0.0)) for c in g.index.get_level_values(0).unique()}
        lin = lambda n, *cs, tipo="": [n, *[round(sum(pl[c][i] for c in cs) / 1e3) for i in range(3)], tipo]
        o = {"ano": a, "quadro": [lin("Receita líquida", 104, tipo="t"), lin("Margem bruta", 203, tipo="m"), lin("DCM", 206, tipo="m"), lin("Despesas administrativas (SG&A)", 310), lin("Ociosidade de fábrica", 315),
                                  lin("Perda de crédito", 320), lin("EBIT", 400, tipo="m"), lin("Resultado financeiro", 501, 502, 503, 504), lin("Imposto de renda", 601), lin("Lucro líquido", 700, tipo="m")]}
        o["nota_ir"] = "O imposto de renda aparece a favor porque o prejuízo gera crédito fiscal. Esse crédito ainda não virou caixa." if pl[601][0] > 0 else ""
        o["cem"] = self.cem(pl)
        # ponte do EBIT
        z = t["fato_ponte_mensal"]
        e = z[z["ano_mes"].str[:4] == str(a)].groupby("efeito")["valor"].sum()
        dif = {c: pl[c][0] - pl[c][1] for c in (310, 315, 320, 400, 206)}
        pt = [["Volume e mix", e["Volume"] + e["Mix de produtos"]], ["Preço e canal", e["Preço e canal"]], ["Matérias-primas e câmbio", e["Câmbio"] + e["Commodities"] + e["Inflação de insumos"]],
              ["Fábrica, frete e garantia", e["Manufatura, frete e garantia"]], ["Despesas administrativas", dif[310]], ["Ociosidade de fábrica", dif[315]], ["Perda de crédito", dif[320]]]
        pt[3][1] += dif[206] - sum(x for _, x in pt[:4])                         # centavos de arredondamento da ponte mensal
        o["ponte_ebit"] = [["EBIT orçado", round(pl[400][1] / 1e3)], *[[n, round(x / 1e3)] for n, x in pt], ["EBIT realizado", round(pl[400][0] / 1e3)]]
        e_ = dict(pt)
        cs = {"a alta das matérias-primas, já com o câmbio": e_["Matérias-primas e câmbio"], "volume e mix": e_["Volume e mix"], "preço e canal": e_["Preço e canal"], "fábrica, frete e garantia": e_["Fábrica, frete e garantia"],
              "as despesas administrativas": dif[310], "a ociosidade de fábrica": dif[315], "a perda de crédito": dif[320]}
        c_ = min(cs, key=cs.get) if dif[400] < 0 else max(cs, key=cs.get)
        o["causa"] = {"titulo": f"A maior causa foi {c_}: {rs(abs(cs[c_]))}",
                      "nota": f"Em matérias-primas e câmbio, commodities e inflação tiraram {mi(e['Commodities'] + e['Inflação de insumos'])} e o câmbio devolveu {mi(e['Câmbio'])}." if e["Commodities"] + e["Inflação de insumos"] < 0 < e["Câmbio"] else ""}
        fm, fc = dif[206] / dif[400], dif[320] / dif[400]
        causa = "metade do desvio veio da DCM e quase toda a outra metade, da perda de crédito" if abs(fm - 0.5) < 0.06 and abs(fc - 0.5) < 0.08 else ""
        if not causa:
            f_ = sorted((("da DCM", fm), ("da perda de crédito", fc), ("das despesas administrativas", dif[310] / dif[400]), ("da ociosidade de fábrica", dif[315] / dif[400])), key=lambda x: -x[1])
            causa = f"{pct(f_[0][1], 0)} do desvio veio {f_[0][0]}" + (f" e {pct(f_[1][1], 0)}, {f_[1][0]}" if f_[1][1] >= 0.05 else "")
        fim_ = f"prejuízo operacional de {rs(-pl[400][0])}" if pl[400][0] < 0 else f"lucro operacional de {rs(pl[400][0])}"
        o["frase"] = f"Fechamos {a} com {fim_}, contra {rs(pl[400][1])} de lucro orçado: {causa}." if dif[400] < 0 else f"Fechamos {a} com {fim_}, {rs(dif[400])} acima do orçado."
        # caixa
        cx = self._corta(t["fato_caixa_diario"], d0, d1)
        cx = cx.assign(q=cx["data"].dt.quarter - 1)
        lq = (cx.groupby(["linha_id", "q"])["valor"].sum().unstack(fill_value=0) / 1e3).reindex(columns=range(4), fill_value=0)
        rc = self._corta(t["fato_contas_receber_diario"], d0, d1)
        rq = (rc.groupby(["cliente_id", rc["data"].dt.quarter - 1])["recebido_no_dia"].sum().unstack(fill_value=0) / 1e3).reindex(self.cli["cliente_id"]).fillna(0)
        saldo = self.caixa["caixa_final"]
        s0, s1 = saldo[d0 - pd.Timedelta(days=1)], saldo[d1]
        val = lambda i: float(lq.loc[i].sum()) * 1e3 if i in lq.index else 0.0
        op = sum(val(i) for i in (1, 3, 4, 5, 6, 7, 8, 9))                         # caixa da operação, sem o seguro de crédito e antes do resultado financeiro
        o["fitas"] = {"entradas": [[round(x) for x in rq.iloc[i]] for i in range(len(rq))], "seguro": [round(x) for x in lq.loc[2]] if 2 in lq.index else [0] * 4, "rendimento": [round(x) for x in lq.loc[10]],
                      "saidas": [[g_, n, *[round(-x) for x in lq.loc[i]]] for i, (g_, n) in USOS.items() if i in lq.index],
                      "saldo": [round(saldo[d0 - pd.Timedelta(days=1)] / 1e3)] + [round(saldo[pd.Timestamp(f"{a}-{m_:02d}-01") + pd.offsets.MonthEnd(0)] / 1e3) for m_ in (3, 6, 9, 12)]}
        ano_ = saldo[d0:d1]
        o["saldo"] = {"dias": [round(x / 1e6) for x in ano_], "menor": [int(ano_.argmin()), f"{ano_.idxmin():%d/%m}"]}
        o["frase_caixa"] = (f"A operação gerou {rs(op)} sem contar o seguro de crédito" + (", menos do que os " if op < -val(12) else ", mais do que os ") + f"{rs(val(12)).replace(MENOS, '')} investidos. O caixa "
                            f"{'caiu' if s1 < s0 else 'subiu'} de {rs(s0)} para {rs(s1)}.")
        fx = t["fato_fluxo_caixa_mensal"]
        fx = fx[fx["ano_mes"].str[:4] == str(a)].groupby("linha")["valor"].sum()
        dep, prov = pl[401][0], -pl[320][0]
        ir, capex, fin, rend, seg_ = val(9), val(12), val(11) + val(13) + val(14) + val(15) + val(16), val(10), val(2)
        giro = (s1 - s0) - (pl[400][0] + dep + prov + seg_ + ir + capex + fin + rend)
        # cada nome tem o mesmo valor aqui, nas fitas e no texto
        o["ebit_caixa"] = [[n_, round(x / 1e3)] for n_, x in (("EBIT", pl[400][0]), ("Depreciação", dep), ("Provisão de crédito", prov), ("Capital de giro", giro), ("IR pago", ir), ("Investimentos", capex),
                                                              ("Bancos e acionistas", fin), ("Rendimento das aplicações", rend), ("Seguro de crédito", seg_), ("Variação do caixa", s1 - s0)) if abs(x) >= 0.5e6 or n_ == "Variação do caixa"]
        o["giro"] = {"clientes": round(fx["Contas a receber"] / 1e3), "seguro": round(seg_ / 1e3), "estoques": round(fx["Estoques"] / 1e3)}
        # da receita líquida ao total das fitas
        z = t["fato_impostos_mensal"]
        imp = z[z["ano_mes"].str[:4] == str(a)]["valor"].sum()
        outras = seg_ + rend + max(s0 - s1, 0)
        tot = float(rq.to_numpy().sum()) * 1e3 + outras
        sobra = pl[104][0] + imp + outras - tot
        o["fitas"]["nota"] = (f"Em {a}, os {rs(tot)} são {rs(pl[104][0])} de receita líquida, {rs(imp)} de impostos na nota e {rs(outras)} de outras entradas, "
                              + (f"menos {rs(sobra)} faturados acima do recebido no ano." if sobra > 0 else f"mais {rs(-sobra)} recebidos acima do faturado no ano."))
        # dívida
        b = t["fato_balanco_mensal"]
        b = b[b["ano_mes"] == f"{a}-12"].set_index("conta")["saldo"]
        o["divida"] = {"bruta": round(b["Empréstimos"] / 1e3), "caixa": round(s1 / 1e3), "risco_sacado": round(b["Fornecedores: risco sacado"] / 1e3), "prazo": int(self.cad.p["caixa"]["prazo_risco_sacado"]),
                       "ebitda": round(pl[402][0] / 1e3), "minimo": self.cad.p["caixa"]["caixa_minimo"] * 1e3, "encargo": round(-pl[503][0] / 1e3)}
        # crédito: o que depende do seguro ainda não está no resultado
        cr = t["fato_contas_receber_diario"]
        cr = cr[cr["data"] == d1].set_index("cliente_id").reindex(self.cli["cliente_id"])
        o["carteira"] = [[round(x.saldo_a_receber / 1e3), round(x.vencido / 1e3), round(x.em_recuperacao_judicial / 1e3), round(x.provisao_perda / 1e3), round(x.limite_credito / 1e3)] for x in cr.itertuples()]
        nomes = self.cli["cliente"].tolist()
        ir_ = [nomes.index(n) for n in GRUPO_RJ if n in nomes]
        rj = sum(o["carteira"][i][2] for i in ir_) * 1e3
        seg = [e for e in self.cad.p.get("credito_evento", []) if set(e["clientes"]) & set(GRUPO_RJ)]
        q = t["fato_contas_receber_diario"]
        q = q[q["cliente_id"].isin(self.cli["cliente_id"].iloc[ir_]) & (q["data"] <= d1)].groupby("data")["em_recuperacao_judicial"].sum()
        pv = min(rj, q.max() * seg[-1]["parcela_provisionada"]) if seg and rj else 0.0
        prox = [pd.Timestamp(d) for e in seg for d, _ in e["recebimento_seguro"] if pd.Timestamp(d) > d1]
        o["fora"] = {"partes": [[nomes[i], o["carteira"][i][2]] for i in ir_ if o["carteira"][i][2]], "congelado": round(rj / 1e3), "provisao": round(pv / 1e3), "descoberto": round((rj - pv) / 1e3), "ate": f"{min(prox):%d/%m/%Y}" if prox else None}
        o["decisoes"] = self._decisoes(pl, o, d1)
        return o

    def _decisoes(self, pl, o, d1):
        """As três decisões do CFO e as alavancas de Commercial Finance, com a conta à vista. Tudo medido no último dia do ano."""
        a, t, n = self.ano, self.t, self.ano + 1
        (jan, fev, mar), custo = self.chegada()
        m = t["fato_resultado_mensal"]
        m = m[(m["cenario"] == "Real") & m["ano_mes"].between(f"{a}-01", f"{a}-12")]
        mat, rec = -m[m["conta_id"] == 201]["valor"].sum(), m[(m["conta_id"] == 104) & (m["ano_mes"] >= f"{a}-02")]["valor"].sum()
        usd = t["fato_mercado_diario"].set_index("data")["dolar"]
        sobe = usd[d1 - pd.Timedelta(days=30): d1].mean() / usd[d1 - pd.Timedelta(days=90): d1 - pd.Timedelta(days=60)].mean() - 1
        v = self.v[self.v["data"].dt.year == a]
        ca = self.cli["canal"].to_numpy()[v["c"]]
        ev = self.cad.eventos
        ev = ev[(ev["escopo"] == "geral") & (ev["ajuste_dcm_pp"] > 0) & (ev["inicio"] >= f"{a}-10-01") & (ev["inicio"] <= d1)]
        reaj = f", sem devolver o reajuste de {em(ev['inicio'].iloc[-1].month)}," if len(ev) else ","
        vn = v[ca == "Varejo nacional"]
        imp = 1 - (vn["r"].sum() / (vn["b"] - vn["i"]).sum())
        verba = vn["b"].sum() * 0.01 * (1 - imp)
        falta = custo - verba
        quem = f"O dólar médio subiu {pct(sobe, 0)} entre outubro e dezembro. " if sobe >= 0.03 else ""
        ja = self.previsto()
        conta = f"{quem}Contra o fim de dezembro, o custo de materiais sobe {pct(jan)} em janeiro, {pct(fev)} em fevereiro e {pct(mar)} depois. Sobre os {rs(mat)} de {a}, dá {rs(custo)}." + (f" O orçamento de {n} já prevê {rs(ja)} dessa alta." if ja >= 1e6 else f" O orçamento de {n} não prevê essa alta.")
        out = []
        if custo >= 20e6:
            out.append(dict(t=f"Repassar ao preço a alta {'do dólar' if quem else 'dos materiais'}", v=round(custo / 1e3), rotulo="de custo novo no ano", dono="Commercial Finance", prazo=f"15/01/{n}", conta=conta,
                            apoio=f"Cortar 1 ponto de verba do varejo nacional traz {rs(verba)}. " + (f"Para manter em reais a margem de dezembro{reaj} os {rs(falta)} que faltam pedem mais {pct(falta / rec)} de preço a partir de fevereiro." if falta > 0 else "Isso cobre a conta.")))
        elif custo <= -20e6:
            out.append(dict(t="Guardar na margem a queda do custo de materiais", v=round(-custo / 1e3), rotulo="de custo a menos no ano", dono="Commercial Finance", prazo=f"15/01/{n}",
                            conta=f"O mercado dos últimos 90 dias já definiu um custo menor. Sobre os {rs(mat)} de materiais de {a}, são {rs(-custo)} a menos.", apoio="Não dar desconto novo por isso sem o aval de Finanças."))
        # caixa: repete a pior queda do começo do ano, com e sem o seguro de crédito
        s, minimo = self.caixa["caixa_final"], self.cad.p["caixa"]["caixa_minimo"] * 1e6
        emp = t["fato_caixa_diario"]
        emp = emp[emp["linha_id"] == 14].groupby("data")["valor"].sum().reindex(s.index).fillna(0)           # empréstimo novo não conta: a pergunta é quanto falta sem ele
        anda = {y: s[f"{y}-01-01": f"{y}-06-30"] - emp[f"{y}-01-01": f"{y}-06-30"].cumsum() - s[pd.Timestamp(f"{y - 1}-12-31")] for y in range(s.index[0].year + 1, a + 1)}
        y = min(anda, key=lambda k: anda[k].min())
        quedas, tr = {y: -anda[y].min()}, s[d1] + anda[y]
        sem = max(minimo - tr.min(), 0)
        fura = tr[tr < minimo].index.min() if sem else None
        fo, pos = o["fora"], tr.copy()
        if fo["ate"]:
            dd = pd.Timestamp(fo["ate"][6:] + "-" + fo["ate"][3:5] + "-" + fo["ate"][:2]) - pd.DateOffset(years=n - y)
            pos[pos.index >= dd] += fo["descoberto"] * 1e3
        com = []
        if fo["ate"]:
            for parte, quando in ((pos[pos.index < dd], ", antes dele"), (pos[pos.index >= dd], "")):
                if len(parte) and minimo - parte.min() >= 0.5e6:
                    com.append(f"{rs(minimo - parte.min())} em {parte.idxmin():%d/%m}{quando}")
        o["saldo"]["aviso"] = f"Se {n} repetir {y}, fura o mínimo em {fura:%d/%m}." if sem else ""
        if sem:
            out.append(dict(t=f"Ter uma linha de reserva pronta antes de {em(fura.month)}", v=round(sem / 1e3), rotulo="de falta no pior dia", dono="Tesouraria e Crédito", prazo=f"{fura.replace(day=1) - pd.Timedelta(days=1):%d/%m}/{n}",
                            conta=f"Se o caixa repetir {y}{', sem empréstimo novo' if emp[f'{y}-01-01': f'{y}-06-30'].sum() else ''}, cai {rs(quedas[y])} até {em(tr.idxmin().month)}, para {rs(tr.min())}, e fura o mínimo de {rs(minimo)} em {fura:%d/%m}.",
                            apoio=(f"Com os {rs(fo['descoberto'] * 1e3)} do seguro pagos em {fo['ate'][:5]}, {'faltam ' + ', e '.join(com) if com else 'não falta caixa'}. A Tesouraria também responde por essa cobrança." if fo["ate"] else "Não há seguro a receber que mude essa conta.")))
        # teto de crédito no maior cliente: o maior limite cuja perda cabe na folga do caixa
        nomes, cart = self.cli["cliente"].tolist(), o["carteira"]
        ev_rj = [e for e in self.cad.p.get("credito_evento", []) if set(e["clientes"]) & set(GRUPO_RJ)]
        if ev_rj:
            q = t["fato_contas_receber_diario"]
            q = q[q["cliente_id"].isin(self.cli.loc[self.cli["cliente"].isin(GRUPO_RJ), "cliente_id"])]
            d = pd.Timestamp(ev_rj[-1]["data"])
            congelou, tinha = q[q["data"] == d]["em_recuperacao_judicial"].sum(), q[q["data"] == d - pd.Timedelta(days=1)]["saldo_a_receber"].sum()
            presa = congelou / tinha
            perda = presa * ev_rj[-1]["parcela_provisionada"]
            top = max((i for i in range(len(nomes)) if not nomes[i].startswith("Demais") and nomes[i] not in GRUPO_RJ), key=lambda i: cart[i][0])
            lim, folga = cart[top][4] * 1e3, s[d1] - minimo
            uso = t["fato_contas_receber_diario"]
            uso = uso[(uso["cliente_id"] == self.cli["cliente_id"].iloc[top]) & (uso["data"].dt.year == a)].set_index("data")["saldo_a_receber"]
            teto = np.floor(min(folga / perda, lim) / 50e6) * 50e6
            if uso.max() < teto < lim:
                out.append(dict(t=f"Baixar de {rs(lim)} para {rs(teto)} o limite do maior cliente", v=round((lim - teto) * perda / 1e3), rotulo="de perda evitada", dono="Tesouraria e Crédito", prazo=f"28/02/{n}",
                                conta=f"No {NOME_RJ}, {rs(congelou)} de {rs(tinha)} ficaram presos ({pct(presa, 0)})" + (f"; hoje são {rs(fo['congelado'] * 1e3)}, depois de {rs(congelou - fo['congelado'] * 1e3)} do seguro" if congelou - fo["congelado"] * 1e3 >= 1e6 else "") + f". A perda foi de {pct(perda, 0)}, já com seguro. Aqui, com o limite cheio, seria de {rs(lim * perda)}; com o teto, de {rs(teto * perda)}.",
                                apoio=f"O teto cobre o pico de uso de {a} ({rs(uso.max())} em {uso.idxmax():%d/%m}) e a perda cabe na folga de caixa de hoje. Mas {rs(teto * presa)} ficariam presos até o seguro pagar, e o caixa iria {rs(teto * presa - folga)} abaixo do mínimo" + (", mais do que a linha de reserva cobre." if teto * presa - folga > sem else ".")))
        return out

    # ---------- cadastro ----------
    def cadastro(self):
        with open(CONFIG / "imagens.csv", encoding="utf-8") as f:
            im = {(x["tipo"], x["chave"]): x for x in csv.DictReader(f)}
        pr, qg = [], self.cli["grupo_economico"].value_counts()
        for x in self.prod.itertuples():
            i = im.get(("produto", x.sku))
            pr.append([x.sku, x.descricao, self.marcas.index(x.marca), self.cats.index(x.categoria), x.subcategoria, *([i["endereco"], *(float(i[c]) for c in ("x0", "y0", "x1", "y1"))] if i else [""])])
        return {"categorias": [[NOME.get(n, n), f] for n, f in self.t["dim_categoria"].sort_values("ordem")[["categoria", "fabrica"]].itertuples(index=False)], "marcas": self.marcas, "canais": self.canais,
                "marcas_img": [[x["endereco"], x["cor"], int(x["x1"]), int(x["y1"])] if (x := im.get(("marca", n))) else [] for n in self.marcas],
                "companhia": next(([x["chave"], x["endereco"], int(x["x1"]), int(x["y1"])] for (t, _), x in im.items() if t == "companhia"), None),
                "produtos": pr, "clientes": [[x.cliente, self.canais.index(x.canal), im.get(("cliente", x.cliente), {}).get("endereco", ""), x.grupo_economico if qg[x.grupo_economico] > 1 and x.grupo_economico not in ("Venda própria", "Diversos") else ""]
                                            for x in self.cli.itertuples()],
                "ufs": {u: [x.estado, x.regiao] for u, x in self.uf.iterrows()}}

    def tudo(self):
        ps = self.periodos()
        dados = {p["id"]: self.um_periodo(p) for p in ps}
        return {**self.meta, "data_base": f"{self.fim:%Y-%m-%d}", "ano": self.ano, "cadastro": self.cadastro(), "periodos": [{k: x for k, x in p.items() if k[0] != "_"} for p in ps], "dados": dados,
                "mensal": self.mensal(), "custo": self.custo(), "fechamento": self.fechamento()}


def conferir(o, tol=2000):
    """O painel só sai se as partes somarem o todo. Valores em R$ mil, com R$ 2 mi de tolerância de arredondamento. Devolve a lista de diferenças."""
    erros = []

    def igual(onde, parte, todo):
        if abs(parte - todo) > tol:
            erros.append(f"{onde}: {parte:,.0f} contra {todo:,.0f}".replace(",", "."))

    for p in o["periodos"]:
        x, n = o["dados"][p["id"]], p["rotulo"]
        for i, c, j in ((0, "r", "receita"), (1, "m", "mb"), (2, "d", "dcm")):
            total = x["k"][j][0]
            for parte in ("cat", "marca", "canal", "cli"):
                igual(f"{n}, {j}, {parte}", sum(z[i] for z in x[parte]), total)
            igual(f"{n}, {j}, estados", sum(sum(u[c]) for u in x["uf"].values()), total)
            igual(f"{n}, {j}, matriz", sum(x["mx"][c]), total)
        igual(f"{n}, ponte da DCM", sum(v for _, v in x["ponte"][:-1]), x["ponte"][-1][1])
    f = o["fechamento"]
    for nome in ("ponte_ebit", "ebit_caixa"):
        igual(nome, sum(v for _, v in f[nome][:-1]), f[nome][-1][1])
    q, x = {l[0]: l[1] for l in f["quadro"]}, next((o["dados"][p["id"]]["k"] for p in o["periodos"] if p["rotulo"] == f"Ano de {o['ano']}"), None)
    if x:
        for nome, j in (("Receita líquida", "receita"), ("Margem bruta", "mb"), ("DCM", "dcm"), ("EBIT", "ebit")):
            igual(f"quadro do ano, {nome}", q[nome], x[j][0])
    igual("quadro do ano, EBIT", q["DCM"] + sum(v for n, v in q.items() if n.startswith(("Despesas", "Ociosidade", "Perda"))), q["EBIT"])
    igual("quadro do ano, lucro", q["EBIT"] + q["Resultado financeiro"] + q["Imposto de renda"], q["Lucro líquido"])
    z = f["fitas"]
    soma = lambda a: sum(v for v in a if not isinstance(v, str))
    igual("fitas do caixa", sum(map(soma, z["entradas"])) + soma(z["seguro"]) + soma(z["rendimento"]) - sum(map(soma, z["saidas"])), z["saldo"][-1] - z["saldo"][0])
    return erros


def gerar(t, cad, meta):
    """Grava dados/json/painel_executivo.json e devolve o tamanho em caracteres. Se as partes não somam, não grava."""
    o = Painel(t, cad, meta).tudo()
    if erros := conferir(o):
        raise ValueError("as partes do painel não somam o todo: " + "; ".join(erros[:5]))
    txt = json.dumps(o, ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=lambda x: x.item() if isinstance(x, np.generic) else str(x))
    (DADOS / "json").mkdir(parents=True, exist_ok=True)
    (DADOS / "json" / "painel_executivo.json").write_text(txt, encoding="utf-8")
    return len(txt)


def main():
    nomes = ["fato_vendas", "fato_resumo_diario", "fato_resultado_diario", "fato_resultado_mensal", "fato_saldo_caixa_diario", "fato_caixa_diario", "fato_contas_receber_diario", "fato_ponte_mensal",
             "fato_orcamento_uf_mensal", "fato_orcamento_cliente_mensal", "fato_orcamento_produto_mensal", "fato_mercado_diario", "fato_materiais_mensal", "fato_custo_indice_diario", "fato_fluxo_caixa_mensal", "fato_balanco_mensal", "fato_impostos_mensal",
             "dim_produto", "dim_cliente", "dim_categoria", "dim_canal", "dim_marca", "dim_uf"]
    t = {n: pd.read_parquet(DADOS / "parquet" / f"{n}.parquet") for n in nomes}
    antigo = json.loads((DADOS / "json" / "painel.json").read_text(encoding="utf-8"))
    n = gerar(t, Cadastro(), {k: antigo[k] for k in ("aviso", "gerado_em", "validacao")})
    print(f"painel_executivo.json: {n / 1024:.0f} KB")


if __name__ == "__main__":
    main()
