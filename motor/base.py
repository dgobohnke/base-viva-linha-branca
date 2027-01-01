"""Orquestra o motor e monta todas as tabelas publicadas."""
import datetime as dt
import tomllib

import numpy as np
import pandas as pd

from . import calendario, mercado, sellout
from .config import CONFIG, Cadastro
from .custos import Custos
from .demanda import Demanda
from .financeiro import PACOTE_FOLHA, Financeiro
from .orcamento import Orcamento
from .vendas import Vendas

NOMES = {"rl": "receita_liquida", "mat": "custo_materiais", "man": "custo_manufatura", "log": "custo_logistica", "gar": "custo_garantia"}
CONTA_SGA = {"Pessoal e encargos": 301, "Marketing e trade": 302, "Serviços de terceiros": 303, "Tecnologia": 304,
             "P&D e engenharia": 305, "Depreciação e amortização": 306, "Ocupação e utilidades": 307,
             "Jurídico, seguros e contingências": 308, "Viagens e eventos": 309}


class Base:
    def __init__(self, fim, log, mercado_pronto=None):
        self.log = log
        self.fim = fim
        self.cad = cad = Cadastro()
        m = cad.p["motor"]
        self.ini_aq, self.ini_pub = m["inicio_aquecimento"], m["inicio_publicado"]
        self.cal = calendario.montar(self.ini_aq, dt.date(fim.year + 2, 4, 30))
        self.i_fim = (fim - self.ini_aq).days
        self.i_pub = (self.ini_pub - self.ini_aq).days
        d, me = mercado_pronto if mercado_pronto else mercado.atualizar(fim, log)
        self.bruto_d, self.bruto_m = d, me
        self.mk = mercado.serie_diaria(d, me, pd.date_range(mercado.INICIO, fim))
        self.dem = Demanda(cad, self.cal)
        self.x = self.dem.esperada()
        self.custos = Custos(cad, self.cal, self.mk, self.dem.dcm_evento, self.dem.reserva_promo())
        self.vendas = Vendas(cad, self.cal, self.dem, self.custos)
        self.v = self.vendas.gerar(self.x, 0, self.i_fim, self._choques())
        self.fin = Financeiro(cad, self.cal, self.dem, self.vendas, self.v, self.x, self.mk, self.i_fim)
        ano = self.cal["ano"].to_numpy()[self.v["i_dia"].to_numpy()]
        real = self.v.groupby(ano)["rl"].sum().to_dict()
        anos = list(range(self.ini_pub.year, fim.year + 1)) + ([fim.year + 1] if fim.month == 12 else [])
        self.orc = Orcamento(cad, self.cal, self.dem, self.vendas, self.mk, anos, real)
        self.t = {}
        self._dimensoes()
        self._fatos_venda()
        self._resultado()
        self._caixa_balanco()
        self._operacao()
        self._pontes()
        self._cvm()
        self._projecao()
        self._kpis()
        self._datas_mensais()

    def _choques(self):
        """Oscilação mensal da demanda nos trimestres sem número publicado (vale para a parte viva da base)."""
        r, sem = self.cad.p["receita"], self.cad.p["motor"]["semente"]
        out = np.ones(len(self.cal))
        am = self.cal["ano_mes"].to_numpy()
        ant = 0.0
        for m in dict.fromkeys(am):
            i = am == m
            if self.dem.ancorado[i].all():
                ant = 0.0
                continue
            rng = np.random.default_rng([sem, int(m[:4]), int(m[5:]), 5])
            ant = r["memoria_mes"] * ant + rng.normal(0, r["volatilidade_mes"])
            out[i] = np.exp(ant)
        return out

    # ---------------- dimensões ----------------
    def _dimensoes(self):
        cad, t = self.cad, self.t
        c = self.cal[(self.cal["data"].dt.date >= self.ini_pub) & (self.cal["ano"] <= self.fim.year + 1)].copy()
        c["fim_de_semana"] = (c["dia_semana"] >= 5).astype(int)
        c["realizado"] = (c["data"].dt.date <= self.fim).astype(int)
        t["dim_calendario"] = c[["data", "ano", "trimestre", "mes", "nome_mes", "ano_mes", "semana_iso", "dia", "dia_semana", "nome_dia",
                                 "fim_de_semana", "dia_util", "dia_util_do_mes", "dias_uteis_no_mes", "dias_uteis_restantes", "feriado",
                                 "evento_varejo", "realizado"]].reset_index(drop=True)
        p = cad.produtos.copy()
        p["preco_consumidor_ref"] = p["preco_consumidor"]
        t["dim_produto"] = p[["produto_id", "sku", "descricao", "marca", "categoria", "subcategoria", "fabrica", "preco_consumidor_ref",
                              "dcm_alvo", "cubagem_m3", "peso_kg"]].reset_index(drop=True)
        t["dim_categoria"] = pd.DataFrame([{"categoria": c["nome"], "ordem": i, "fabrica": c["fabrica"], "dcm_minima": c["dcm_min"], "dcm_maxima": c["dcm_max"],
                                            "frete_m3": c["frete_m3"], "cobertura_alvo_dias": c["cobertura_estoque_dias"]} for i, c in enumerate(cad.categorias, 1)])
        t["dim_marca"] = pd.DataFrame({"marca": ["Brastemp", "Consul"], "ordem": [1, 2]})
        fonte = {"minerio": "Minério de ferro (FRED)", "brent": "Petróleo Brent (FRED)", "cobre": "Cobre (FRED)", "aluminio": "Alumínio (FRED)", "": "Dólar e IPCA"}
        ipp = {"aco_br": "IPP Siderurgia (IBGE)", "resina_br": "IPP Resinas e elastômeros (IBGE)"}
        t["dim_insumo"] = pd.DataFrame([{"insumo": n, "commodity": fonte[x["serie"]], "elasticidade_commodity": x["a"], "elasticidade_dolar": x["b"], "elasticidade_ipca": x["c"],
                                         "preco_ao_produtor": ipp.get(x.get("ipp"), "não usa"), "peso_preco_ao_produtor": x.get("peso_ipp", 0.0)} for n, x in cad.p["custo"]["insumos"].items()])
        k = cad.clientes
        t["dim_cliente"] = k[["cliente_id", "cliente", "grupo_economico", "canal", "prazo_dias", "incentivo", "limite_credito_mi"]].rename(
            columns={"incentivo": "incentivo_medio"})
        desc = {"Varejo nacional": "Grandes redes com atuação em várias regiões", "Varejo regional": "Redes fortes em um ou poucos estados",
                "Marketplace": "Plataformas digitais", "D2C": "Venda direta ao consumidor: Compra Certa e lojas das marcas",
                "B2B": "Empresas, construtoras, hotelaria e assistência técnica", "Atacado": "Distribuição para o pequeno varejo"}
        canais = list(dict.fromkeys(k["canal"]))
        t["dim_canal"] = pd.DataFrame({"canal": canais, "descricao": [desc[x] for x in canais], "ordem": range(1, len(canais) + 1)})
        t["dim_uf"] = cad.ufs[["uf", "estado", "regiao", "parte_demanda"]].rename(columns={"parte_demanda": "parte_demanda_pct"})
        t["dim_conta"] = pd.read_csv(CONFIG / "plano_de_contas.csv", dtype={"codigo_cvm": str}).fillna("")
        with open(CONFIG / "agentes.toml", "rb") as f:
            self.agentes = tomllib.load(f)["agente"]
        t["dim_agente"] = pd.DataFrame([{"agente_id": a["id"], "agente": a["nome"], "nivel": a["nivel"], "reporta_a": a["reporta"],
                                         "valida": a["valida"], "missao": a["missao"], "cadencia": a["cadencia"]} for a in self.agentes])
        e = cad.eventos.copy()
        t["dim_evento"] = e.rename(columns={"id": "evento_id"})

    # ---------------- vendas ----------------
    def _fatos_venda(self):
        cad, t = self.cad, self.t
        v = self.v[self.v["i_dia"] >= self.i_pub]
        datas = self.cal["data"].to_numpy()
        f = pd.DataFrame({
            "data": datas[v["i_dia"].to_numpy()],
            "produto_id": cad.produtos["produto_id"].to_numpy()[v["s"].to_numpy()],
            "cliente_id": cad.clientes["cliente_id"].to_numpy()[v["k"].to_numpy()],
            "uf": cad.ufs["uf"].to_numpy()[v["u"].to_numpy()],
            "quantidade": v["quantidade"].to_numpy()})
        for a, b in (("receita_bruta", "receita_bruta"), ("incentivos", "incentivos"), ("impostos", "impostos"), ("rl", "receita_liquida"),
                     ("mat", "custo_materiais"), ("man", "custo_manufatura"), ("margem_bruta", "margem_bruta"), ("log", "custo_logistica"),
                     ("gar", "custo_garantia"), ("dcm", "dcm")):
            f[b] = v[a].to_numpy().astype(np.int64)
        t["fato_vendas"] = f

        r = v.assign(data=datas[v["i_dia"].to_numpy()], categoria=np.array(cad.nomes_cat)[v["c"].to_numpy()],
                     marca=cad.produtos["marca"].to_numpy()[v["s"].to_numpy()], canal=cad.clientes["canal"].to_numpy()[v["k"].to_numpy()])
        chaves = ["data", "categoria", "marca", "canal"]
        medidas = ["quantidade", "rl", "mat", "man", "log", "gar"]
        a = r.groupby(chaves, as_index=False)[medidas].sum().assign(cenario="Real")
        o = self.orc.diario.assign(data=datas[self.orc.diario["i_dia"].to_numpy()],
                                   categoria=np.array(cad.nomes_cat)[self.orc.diario["c"].to_numpy()]).assign(cenario="Orçado")
        o = o[o["rl"] > 0]
        s = pd.concat([a, o[chaves + medidas + ["cenario"]]], ignore_index=True)
        s["margem_bruta"] = s["rl"] - s["mat"] - s["man"]
        s["dcm"] = s["margem_bruta"] - s["log"] - s["gar"]
        s = s.rename(columns=NOMES)
        for c in ["quantidade", *NOMES.values(), "margem_bruta", "dcm"]:
            s[c] = s[c].round(0).astype(np.int64)
        t["fato_resumo_diario"] = s[["data", "cenario", "categoria", "marca", "canal", "quantidade", "receita_liquida", "custo_materiais",
                                     "custo_manufatura", "margem_bruta", "custo_logistica", "custo_garantia", "dcm"]].sort_values(
            ["data", "cenario", "categoria", "marca", "canal"]).reset_index(drop=True)

        r = t["fato_resumo_diario"]
        med = ["quantidade", *NOMES.values(), "margem_bruta", "dcm"]
        x = r[r["data"] <= pd.Timestamp(self.fim)].assign(ano_mes=lambda z: z["data"].dt.strftime("%Y-%m"))
        t["fato_resumo_mensal"] = x.groupby(["ano_mes", "cenario", "categoria", "marca", "canal"], as_index=False)[med].sum()
        t["fato_resumo_90_dias"] = r[(r["data"] > pd.Timestamp(self.fim) - pd.Timedelta(days=90)) & (r["data"] <= pd.Timestamp(self.fim))].reset_index(drop=True)
        z = f.assign(ano_mes=f["data"].dt.strftime("%Y-%m"), categoria=cad.produtos["categoria"].to_numpy()[f["produto_id"].to_numpy() - 1],
                     marca=cad.produtos["marca"].to_numpy()[f["produto_id"].to_numpy() - 1])
        t["fato_uf_mensal"] = z.groupby(["ano_mes", "uf", "categoria", "marca"], as_index=False)[["quantidade", "receita_liquida", "margem_bruta", "dcm"]].sum()

        z["canal"] = cad.clientes["canal"].to_numpy()[z["cliente_id"].to_numpy() - 1]
        t["fato_produto_mensal"] = z.groupby(["ano_mes", "produto_id", "canal"], as_index=False)[["quantidade", "receita_liquida", "margem_bruta", "dcm"]].sum()

        for nome, df, eixo, ids, col in (("fato_orcamento_produto_mensal", self.orc.produto, "s", cad.produtos["produto_id"], "produto_id"),
                                         ("fato_orcamento_cliente_mensal", self.orc.cliente, "k", cad.clientes["cliente_id"], "cliente_id")):
            d = df[df["rl"] > 0].copy()
            d[col] = ids.to_numpy()[d[eixo].to_numpy()]
            d["margem_bruta"] = d["rl"] - d["mat"] - d["man"]
            d["dcm"] = d["margem_bruta"] - d["log"] - d["gar"]
            d = d.rename(columns=NOMES)
            cols = ["quantidade", *NOMES.values(), "margem_bruta", "dcm"]
            d[cols] = d[cols].round(0).astype(np.int64)
            t[nome] = d[["ano_mes", col, *cols]].sort_values(["ano_mes", col]).reset_index(drop=True)
        u = self.orc.uf.copy()
        u["uf"] = cad.ufs["uf"].to_numpy()[u["u"].to_numpy()]
        u["receita_liquida"] = u["rl"].round(0).astype(np.int64)
        t["fato_orcamento_uf_mensal"] = u[["ano_mes", "uf", "receita_liquida"]].reset_index(drop=True)

    # ---------------- P&L ----------------
    def _linhas_pnl(self, d, sga, ocio, perda, dep, rend, juros, sacado, cambio, ir):
        """Recebe séries diárias e devolve conta -> série, já com sinal de resultado (custo negativo)."""
        c = {101: d["receita_bruta"], 102: -d["incentivos"], 103: -d["impostos"], 104: d["rl"], 201: -d["mat"], 202: -d["man"]}
        c[203] = c[104] + c[201] + c[202]
        c[204], c[205] = -d["log"], -d["gar"]
        c[206] = c[203] + c[204] + c[205]
        for pacote, conta in CONTA_SGA.items():
            c[conta] = -sga[pacote]
        c[310] = sum(c[i] for i in CONTA_SGA.values())
        c[315] = -ocio
        c[320] = -perda
        c[400] = c[206] + c[310] + c[315] + c[320]
        c[401] = dep
        c[402] = c[400] + dep
        c[501], c[502], c[503], c[504] = rend, -juros, -sacado, cambio
        c[600] = c[400] + c[501] + c[502] + c[503] + c[504]
        c[601] = -ir
        c[700] = c[600] + c[601]
        return c

    def _resultado(self):
        cad, t, F = self.cad, self.t, self.fin
        N = F.N
        real = self._linhas_pnl(F.d, F.sga, F.ociosidade, F.perda_normal + F.perda_cong, F.dep, F.L["rend"], F.L["juros"], F.L["sacado"], F.L["cambio"], F.L["ir"])
        self.pnl_real = real
        datas = pd.DatetimeIndex(self.cal["data"])
        partes = []
        for conta, s in real.items():
            partes.append(pd.DataFrame({"data": datas[self.i_pub:N], "cenario": "Real", "conta_id": conta, "valor": np.round(s[self.i_pub:N], 2)}))
        # orçado
        H = len(self.cal)
        od = self.orc.diario
        d = {c: np.bincount(od["i_dia"].to_numpy(), od[c].to_numpy(), minlength=H) for c in ("rl", "mat", "man", "log", "gar", "quantidade")}
        fr = self.fin.d
        # carga e incentivo do orçamento: os do ano anterior no realizado (2024 usa o próprio ano)
        ano = self.cal["ano"].to_numpy()
        inc, imp = np.zeros(H), np.zeros(H)
        for a in self.orc.anos:
            base = ano[:N] == (a - 1 if a - 1 >= self.ini_pub.year else a)
            fat = (fr["rl"][base] + fr["impostos"][base]).sum()
            carga = fr["impostos"][base].sum() / fat
            if a == cad.p["impostos"]["ano_virada"]:
                carga = 0.201                                       # premissa do Fiscal para o primeiro ano de CBS
            k = ano == a
            f = d["rl"][k] / (1 - carga)
            imp[k] = f * carga
            taxa = fr["incentivos"][base].sum() / fr["receita_bruta"][base].sum()
            inc[k] = f * taxa / (1 - taxa)
        d["impostos"], d["incentivos"] = imp, inc
        d["receita_bruta"] = d["rl"] + imp + inc
        sga = {p: np.zeros(H) for p in CONTA_SGA}
        for am, pacote, _, valor in self.orc.sga:
            i = np.where(self.cal["ano_mes"].to_numpy() == am)[0]
            sga[pacote][i] += valor / len(i)
        rf = {x: np.zeros(H) for x in ("juros", "rendimento", "risco_sacado")}
        for a in self.orc.anos:
            k = np.where(ano == a)[0]
            for x in rf:
                rf[x][k] = self.orc.par[a]["resultado_financeiro"][x] * 1e6 / len(k)
        perda = cad.p["caixa"]["perda_credito_normal"] * d["rl"]
        dep = sga["Depreciação e amortização"].copy()
        for a in self.orc.anos:
            k = ano == a
            dep[k] += d["man"][k].sum() * cad.p["caixa"]["depreciacao_na_manufatura"] / k.sum()
        z = np.zeros(H)
        parc = self._linhas_pnl(d, sga, self._ociosidade_orcada(d["man"], ano), perda, dep, rf["rendimento"], -rf["juros"], -rf["risco_sacado"], z, z)
        parc[601] = -cad.p["caixa"]["aliquota_ir_efetiva"] * parc[600]
        parc[700] = parc[600] + parc[601]
        self.pnl_orc = parc
        k = np.isin(ano, self.orc.anos)
        for conta, s in parc.items():
            partes.append(pd.DataFrame({"data": datas[k], "cenario": "Orçado", "conta_id": conta, "valor": np.round(s[k], 2)}))
        r = pd.concat(partes, ignore_index=True).sort_values(["data", "cenario", "conta_id"], ignore_index=True)
        t["fato_resultado_diario"] = r
        g = r.assign(ano_mes=r["data"].dt.strftime("%Y-%m")).groupby(["ano_mes", "cenario", "conta_id"], as_index=False)["valor"].sum()
        g["valor"] = g["valor"].round(2)
        fechado = self._mes_fechado()
        g["mes_fechado"] = [int(fechado.get(m, 0)) for m in g["ano_mes"]]
        t["fato_resultado_mensal"] = g

        # SG&A por área e impostos por tributo
        s = pd.DataFrame(F.sga_linhas, columns=["ano_mes", "pacote", "area", "valor"]).assign(cenario="Real")
        o = pd.DataFrame(self.orc.sga, columns=["ano_mes", "pacote", "area", "valor"]).assign(cenario="Orçado")
        s = pd.concat([s[s["ano_mes"] >= f"{self.ini_pub:%Y-%m}"], o], ignore_index=True)
        s["valor"] = s["valor"].round(2)
        t["fato_sga_mensal"] = s[["ano_mes", "cenario", "pacote", "area", "valor"]].sort_values(["ano_mes", "cenario", "pacote", "area"], ignore_index=True)
        am = self.cal["ano_mes"].to_numpy()[:N]
        linhas = []
        for m in dict.fromkeys(am[self.i_pub:]):
            i = am == m
            fat = (F.d["rl"][i] + F.d["impostos"][i]).sum()
            for trib, nome in (("icms", "ICMS"), ("pis_cofins", "PIS e Cofins"), ("ipi", "IPI"), ("cbs", "CBS"), ("ibs", "IBS")):
                val = F.d[trib][i].sum()
                if val > 0:
                    linhas.append((m, nome, round(val, 2), round(val / fat, 5)))
        t["fato_impostos_mensal"] = pd.DataFrame(linhas, columns=["ano_mes", "tributo", "valor", "parte_da_nota_faturada"])

    def _ociosidade_orcada(self, man, ano):
        """O orçamento já prevê as férias coletivas: a fábrica para em dezembro e absorve mais nos outros meses. No ano, soma zero."""
        cal, p = self.cal, self.cad.p["caixa"]
        mes, dia = cal["mes"].to_numpy(), cal["dia"].to_numpy()
        produz = (cal["dia_util"].to_numpy() == 1) & ~(((mes == 12) & (dia >= 21)) | ((mes == 1) & (dia <= 4)))
        fixo = p["folha_na_manufatura"] + p["depreciacao_na_manufatura"]
        out = np.zeros(len(cal))
        for a in self.orc.anos:
            i = np.where(ano == a)[0]
            ac = np.concatenate([[0.0], np.cumsum(np.concatenate([man[i], man[i][:31]]))])       # janeiro do próprio ano faz o papel do seguinte
            pr = np.concatenate([produz[i], produz[i][:31]])
            ap = np.concatenate([[0], np.cumsum(pr)])
            j = np.arange(len(i))
            absorve = np.where(pr[: len(i)], (ac[j + 31] - ac[j]) / np.maximum(ap[j + 31] - ap[j], 1), 0.0)
            absorve *= man[i].sum() / absorve.sum()
            for m in range(1, 13):
                k = mes[i] == m
                out[i[k][-1]] = fixo * (man[i].sum() * k.sum() / len(i) - absorve[k].sum())
        return out

    def _mes_fechado(self):
        c = self.cal
        out = {}
        for m in dict.fromkeys(c["ano_mes"]):
            fim = (pd.Period(m).to_timestamp(how="end")).date()
            out[m] = fim <= self.fim
        return out

    # ---------------- caixa e balanço ----------------
    def _caixa_balanco(self):
        t, F = self.t, self.fin
        a, N = self.i_pub, F.N
        datas = pd.DatetimeIndex(self.cal["data"])[a:N]
        L, g = F.L, F.pg
        linhas = [
            (1, "Recebimento de clientes", "Operacional", g["recebido"]),
            (2, "Recebimento de seguro de crédito", "Operacional", g["seguro"]),
            (3, "Fornecedores: risco sacado", "Operacional", -g["sacado"]),
            (4, "Fornecedores: nacionais e importados", "Operacional", -(g["nacional"] + g["importado"])),
            (5, "Serviços, frete e demais despesas", "Operacional", -g["servicos"]),
            (6, "Folha e encargos", "Operacional", -g["folha"]),
            (7, "Impostos sobre vendas", "Operacional", -g["impostos"]),
            (8, "Garantia e assistência técnica", "Operacional", -g["garantia"]),
            (9, "IR e CSLL", "Operacional", -L["ir_pago"]),
            (10, "Rendimento das aplicações", "Operacional", L["rend"]),
            (11, "Encargos de risco sacado e câmbio", "Operacional", -L["sacado"] + L["cambio"]),
            (12, "Investimentos (capex)", "Investimento", -g["capex"]),
            (13, "Juros pagos", "Financiamento", -L["juros_pagos"]),
            (14, "Captação de empréstimos", "Financiamento", L["captacao"]),
            (15, "Amortização de empréstimos", "Financiamento", -L["amortizacao"]),
            (16, "Dividendos", "Financiamento", -L["dividendos"]),
        ]
        self.linhas_caixa = linhas
        partes = [pd.DataFrame({"data": datas, "linha_id": i, "linha": n, "grupo": gr, "valor": np.round(s[a:N], 2)}) for i, n, gr, s in linhas]
        f = pd.concat(partes, ignore_index=True)
        t["fato_caixa_diario"] = f[f["valor"] != 0].sort_values(["data", "linha_id"], ignore_index=True)
        ini = np.concatenate([[L["caixa"][a - 1]], L["caixa"][a:N - 1]])
        t["fato_saldo_caixa_diario"] = pd.DataFrame({"data": datas, "caixa_inicial": np.round(ini, 2), "caixa_final": np.round(L["caixa"][a:N], 2),
                                                     "divida_bruta": np.round(L["divida"][a:N], 2),
                                                     "divida_liquida": np.round(L["divida"][a:N] - L["caixa"][a:N], 2)})
        t["fato_fornecedores_diario"] = pd.concat([pd.DataFrame({"data": datas, "tipo_fornecedor": n, "compras_no_dia": np.round(c[a:N], 2), "pago_no_dia": np.round(q[a:N], 2),
                                                                 "saldo_a_pagar": np.round(sd[a:N], 2), "prazo_dias": pz}) for n, (c, q, sd, pz) in F.fornecedores.items()],
                                                  ignore_index=True).sort_values(["data", "tipo_fornecedor"], ignore_index=True)
        # balanço no fim de cada mês (o mês corrente traz a posição do último dia)
        am = self.cal["ano_mes"].to_numpy()[:N]
        ult = {m: i for i, m in enumerate(am)}
        linhas = []
        for m, i in ult.items():
            if i < a - 1:
                continue
            for ordem, (conta, s) in enumerate(F.bal.items(), 1):
                linhas.append((m, pd.Timestamp(self.cal["data"].iat[i]), "Ativo" if conta in F.ativos else "Passivo", ordem, conta, round(s[i], 2)))
            linhas.append((m, pd.Timestamp(self.cal["data"].iat[i]), "Patrimônio líquido", 99, "Patrimônio líquido", round(F.pl[i], 2)))
        t["fato_balanco_mensal"] = pd.DataFrame(linhas, columns=["ano_mes", "data_posicao", "grupo", "ordem", "conta", "saldo"])

        # fluxo de caixa pelo método indireto, no padrão das demonstrações publicadas
        R = self.pnl_real
        linhas = []
        for m in dict.fromkeys(am[a:]):
            i = np.where(am == m)[0]
            p, u = i[0] - 1, i[-1]
            dl = lambda k: F.bal[k][u] - F.bal[k][p]
            itens = [
                ("6.01.01", "Lucro líquido", R[700][i].sum()),
                ("6.01.01", "Depreciação e amortização", F.dep[i].sum()),
                ("6.01.01", "Perda de crédito esperada", -R[320][i].sum()),
                ("6.01.01", "Juros provisionados", F.L["juros"][i].sum()),
                ("6.01.02", "Contas a receber", -(dl("Contas a receber de clientes") + dl("Provisão para perda de crédito")) + R[320][i].sum()),
                ("6.01.02", "Estoques", -(dl("Estoque de produto acabado") + dl("Estoque de matéria-prima") + dl("Custos de fábrica a apropriar"))),
                ("6.01.02", "Fornecedores", dl("Fornecedores: risco sacado") + dl("Fornecedores: nacionais e importados") + dl("Fornecedores: serviços e logística")),
                ("6.01.02", "Impostos", dl("Impostos sobre vendas a pagar") + dl("IR e CSLL a pagar") - dl("IR e CSLL diferidos")),
                ("6.01.02", "Folha, garantia e outros", dl("Folha e encargos a pagar") + dl("Provisão de garantia")),
                ("6.02", "Investimentos (capex)", -F.capex[i].sum()),
                ("6.03", "Juros pagos", -L["juros_pagos"][i].sum()),
                ("6.03", "Captação menos amortização", (L["captacao"] - L["amortizacao"])[i].sum()),
                ("6.03", "Dividendos", -L["dividendos"][i].sum()),
                ("6.05", "Variação de caixa no mês", F.bal["Caixa e aplicações"][u] - F.bal["Caixa e aplicações"][p]),
            ]
            for ordem, (cod, nome, val) in enumerate(itens, 1):
                linhas.append((m, cod, ordem, nome, round(val, 2)))
        t["fato_fluxo_caixa_mensal"] = pd.DataFrame(linhas, columns=["ano_mes", "codigo_cvm", "ordem", "linha", "valor"])

    # ---------------- operação ----------------
    def _operacao(self):
        cad, t, F = self.cad, self.t, self.fin
        a, N = self.i_pub, F.N
        datas = pd.DatetimeIndex(self.cal["data"])[a:N]
        K = len(cad.clientes)
        limpa = lambda x: np.where(np.abs(x) < 1, 0.0, np.round(x, 2))
        rj, ex = limpa(F.rj_cli[a:N]), limpa(F.exposto_cli[a:N])
        ve = np.minimum(limpa(F.vencido_cli[a:N]), ex)
        r = pd.DataFrame({"data": np.repeat(datas, K), "cliente_id": np.tile(cad.clientes["cliente_id"], len(datas)),
                          "saldo_a_receber": (ex + rj).round(2).ravel(), "a_vencer": (ex - ve).round(2).ravel(), "vencido": ve.ravel(),
                          "em_recuperacao_judicial": rj.ravel(), "provisao_perda": np.round(F.provisao_cli[a:N], 2).ravel()})
        for nome, m_ in (("faturado_no_dia", F.faturado_cli), ("recebido_no_dia", F.recebido_cli), ("seguro_recebido_no_dia", F.seguro_cli), ("baixado_no_dia", F.baixa_cli)):
            r[nome] = np.round(m_[a:N], 2).ravel()
        r["limite_credito"] = F.limite_cli[a:N].ravel()
        r["uso_do_limite"] = (ex.ravel() / r["limite_credito"]).round(4)
        t["fato_contas_receber_diario"] = r

        S = len(cad.produtos)
        media = pd.DataFrame(F.un_sku).rolling(28, min_periods=7).mean().to_numpy()[a:N]
        est = F.estoque[a:N]
        e = pd.DataFrame({"data": np.repeat(datas, S), "produto_id": np.tile(cad.produtos["produto_id"], len(datas)),
                          "producao_un": F.producao[a:N].ravel().astype(np.int64), "venda_un": F.un_sku[a:N].ravel().astype(np.int64),
                          "estoque_final_un": est.ravel().astype(np.int64), "valor_estoque": np.round(F.estoque_valor[a:N], 0).ravel().astype(np.int64)})
        e["cobertura_dias"] = np.round(np.minimum(est / np.maximum(media, 0.5), 180), 1).ravel()
        t["fato_estoque_diario"] = e

        m = self.mk.loc[datas].copy()
        ult = {"brent": self.bruto_d["brent"].last_valid_index(), "usd_brl": self.bruto_d["usd_brl"].last_valid_index()}
        ult_m = {c: self.bruto_m[c].last_valid_index() for c in ("cobre", "aluminio", "minerio", "ipca_mes")}
        prov = (m.index > min(ult.values())) | (m.index.to_period("M") > min(x.to_period("M") for x in ult_m.values()))
        t["fato_mercado_diario"] = pd.DataFrame({"data": m.index, "dolar": m["usd_brl"].round(4), "selic_aa": m["selic_aa"], "petroleo_brent_usd": m["brent"].round(2),
                                                 "cobre_usd_t": m["cobre"].round(1), "aluminio_usd_t": m["aluminio"].round(1), "minerio_ferro_usd_t": m["minerio"].round(2),
                                                 "ipp_siderurgia": m["aco_br"].round(3), "ipp_resinas": m["resina_br"].round(3),
                                                 "ipca_indice": m["ipca_indice"].round(4), "provisorio": prov.astype(int)}).reset_index(drop=True)
        cu = self.custos
        lin = []
        s_ref = self.vendas.sku
        cat = cad.produtos["cat_idx"].to_numpy()
        peso = cad.produtos["peso_categoria"].to_numpy()
        for c, nome in enumerate(cad.nomes_cat):
            idx = np.where(cat == c)[0]
            w = peso[idx] / peso[idx].sum()
            d = pd.DataFrame({"data": datas, "categoria": nome, "indice_materiais": cu.idx_material[a:N, c] * 100,
                              "indice_custo_direto": cu.idx_direto[a:N, c] * 100})
            pr = (s_ref["preco"][:, idx] / s_ref["preco"][self._iref()][idx] * w).sum(1)
            d["indice_preco"] = pr[a:N] * 100
            orc = np.full(N, np.nan)
            for ano, co in self.orc.custos.items():
                k = np.where(self.cal["ano"].to_numpy()[:N] == ano)[0]
                orc[k] = co.idx_material[k, c]
            d["indice_materiais_orcado"] = orc[a:N] * 100
            d["indice_materiais_em_formacao"] = cu.idx_em_formacao[a:N, c] * 100
            lin.append(d)
        x = pd.concat(lin, ignore_index=True)
        for i, ins in enumerate(cu.insumos):
            x["insumo_" + ["aco", "resinas", "cobre", "aluminio", "eletronica", "outros"][i]] = np.tile(cu.idx_insumo[ins].to_numpy()[a:N] * 100, len(cad.nomes_cat))
        num = [c for c in x if c not in ("data", "categoria")]
        x[num] = x[num].round(3)
        t["fato_custo_indice_diario"] = x.sort_values(["data", "categoria"], ignore_index=True)
        t["fato_sellout_semanal"] = sellout.calcular(cad, self.cal, self.dem, self.v, a, self.i_fim)

    def _iref(self):
        return int(np.argmin(np.abs((pd.DatetimeIndex(self.cal["data"]) - Custos.REF).days)))

    # ---------------- pontes de margem e materiais ----------------
    def _pontes(self):
        cad, t = self.cad, self.t
        v = self.v[self.v["i_dia"] >= self.i_pub]
        am = self.cal["ano_mes"].to_numpy()
        fechado = self._mes_fechado()
        r = v.assign(ano_mes=am[v["i_dia"].to_numpy()]).groupby(["ano_mes", "s"])[["quantidade", "rl", "mat", "man", "log", "gar"]].sum()
        o = self.orc.produto.set_index(["ano_mes", "s"])[["quantidade", "rl", "mat", "man", "log", "gar"]]
        cat = cad.produtos["cat_idx"].to_numpy()
        ponte, materiais = [], []
        anoarr = self.cal["ano"].to_numpy()
        ins_cfg = cad.p["custo"]["insumos"]
        for m in [k for k in dict.fromkeys(am[self.i_pub: self.i_fim + 1])]:
            i = np.where(am[: self.i_fim + 1] == m)[0]
            ano = int(m[:4])
            R = r.loc[m].reindex(range(len(cat))).fillna(0.0)
            O = o.loc[m].reindex(range(len(cat))).fillna(0.0)
            if not fechado[m]:                                          # mês aberto compara com a parte do orçado que já devia ter saído
                od = self.orc.diario
                tot = od[am[od["i_dia"].to_numpy()] == m]
                O = O * (tot[tot["i_dia"] <= self.i_fim]["rl"].sum() / tot["rl"].sum())
            co = self.orc.custos[ano]
            for c, nome in enumerate(cad.nomes_cat):
                k = cat == c
                q, qo = R["quantidade"].to_numpy()[k], O["quantidade"].to_numpy()[k]
                un = lambda col: np.divide(R[col].to_numpy()[k], q, out=np.divide(O[col].to_numpy()[k], qo), where=q > 0)
                uo = lambda col: np.divide(O[col].to_numpy()[k], qo)
                mo = uo("rl") - uo("mat") - uo("man") - uo("log") - uo("gar")
                Q, Qo = q.sum(), qo.sum()
                dcm_o = (qo * mo).sum()
                vol = (Q - Qo) * dcm_o / Qo
                mix = Q * ((q / Q - qo / Qo) * mo).sum()
                preco = (q * (un("rl") - uo("rl"))).sum()
                dmat = (q * (un("mat") - uo("mat"))).sum()
                outros = -(q * (un("man") - uo("man") + un("log") - uo("log") + un("gar") - uo("gar"))).sum()
                # abertura do material por insumo e por motivo
                pesos = np.array([cad.categorias[c]["insumos"][n] for n in ins_cfg])
                ir = np.array([self.custos.idx_insumo[n].to_numpy()[i].mean() for n in ins_cfg])
                io = np.array([co.idx_insumo[n].to_numpy()[i].mean() for n in ins_cfg])
                V = R["mat"].to_numpy()[k].sum() * pesos * ir / (pesos * ir).sum()
                Vo = O["mat"].to_numpy()[k].sum() * pesos * io / (pesos * io).sum()
                Vf = (q * uo("mat")).sum() * pesos * io / (pesos * io).sum()       # orçado flexionado ao volume real
                rr, ro = self.custos.mercado_defasado.iloc[i].mean(), co.mercado_defasado.iloc[i].mean()
                ef = {"cambio": np.zeros(len(pesos)), "commodity": np.zeros(len(pesos)), "inflacao": np.zeros(len(pesos))}
                for j, n in enumerate(ins_cfg):
                    g = ins_cfg[n]
                    w = g.get("peso_ipp", 0.0)
                    lf, li = (1 - w) * g["b"] * np.log(rr["usd_brl"] / ro["usd_brl"]), (1 - w) * g["c"] * np.log(rr["ipca_indice"] / ro["ipca_indice"])
                    lc = (1 - w) * g["a"] * np.log(rr[g["serie"]] / ro[g["serie"]]) if g["serie"] else 0.0
                    lc += w * np.log(rr[g["ipp"]] / ro[g["ipp"]]) if w else 0.0                # preço no Brasil entra como commodity
                    tot = lf + li + lc
                    fator = (np.exp(tot) - 1) / tot if abs(tot) > 1e-9 else 1.0
                    ef["cambio"][j], ef["commodity"][j], ef["inflacao"][j] = Vf[j] * lf * fator, Vf[j] * lc * fator, Vf[j] * li * fator
                sobra = (V - Vf) - sum(ef.values())                                # diferença de média dentro do mês
                ef["inflacao"] = ef["inflacao"] + sobra
                for j, n in enumerate(ins_cfg):
                    materiais.append((m, nome, n, V[j], Vo[j], Vf[j] - Vo[j], ef["cambio"][j], ef["commodity"][j], ef["inflacao"][j]))
                s = {x: -ef[x].sum() for x in ef}
                real = (R["rl"] - R["mat"] - R["man"] - R["log"] - R["gar"]).to_numpy()[k].sum()
                itens = [("1 DCM orçada", dcm_o), ("2 Volume", vol), ("3 Mix de produtos", mix), ("4 Preço e canal", preco), ("5 Câmbio", s["cambio"]),
                         ("6 Commodities", s["commodity"]), ("7 Inflação de insumos", s["inflacao"]), ("8 Manufatura, frete e garantia", outros), ("9 DCM realizada", real)]
                conf = sum(x for n, x in itens[:-1]) - real
                assert abs(conf) < max(2000, abs(real) * 1e-4), (m, nome, conf)
                for ordem, (n, val) in enumerate(itens, 1):
                    ponte.append((m, nome, ordem, n[2:], round(val, 2), int(fechado[m])))
        t["fato_ponte_mensal"] = pd.DataFrame(ponte, columns=["ano_mes", "categoria", "ordem", "efeito", "valor", "mes_fechado"])
        mt = pd.DataFrame(materiais, columns=["ano_mes", "categoria", "insumo", "valor", "valor_orcado", "efeito_volume_mix", "efeito_cambio", "efeito_commodity", "efeito_inflacao"])
        num = mt.columns[3:]
        mt[num] = mt[num].round(2)
        t["fato_materiais_mensal"] = mt

    # ---------------- padrão CVM ----------------
    def _cvm(self):
        F, R = self.fin, self.pnl_real
        tri = self.cal["trimestre"].to_numpy()[: F.N]
        pub = pd.read_csv(CONFIG / "publicado_cvm.csv", dtype={"codigo_cvm": str}).set_index(["trimestre", "codigo_cvm"])["valor_publicado_mi"]
        sga = pd.DataFrame(F.sga_linhas, columns=["ano_mes", "pacote", "area", "valor"])
        sga["trimestre"] = [f"{m[:4]}T{(int(m[5:]) - 1) // 3 + 1}" for m in sga["ano_mes"]]
        com = sga[sga["area"].isin(["Comercial", "Marketing"])].groupby("trimestre")["valor"].sum()
        tot = sga.groupby("trimestre")["valor"].sum()
        linhas = []
        fim_t = {q: i for i, q in enumerate(tri)}
        for q in dict.fromkeys(tri[self.i_pub:]):
            i = np.where(tri == q)[0]
            s = lambda c: R[c][i].sum()
            itens = [("3.01", "Receita líquida de vendas", s(104)), ("3.02", "Custo dos produtos vendidos (materiais, manufatura, logística, garantia e ociosidade)", s(201) + s(202) + s(204) + s(205) + s(315)),
                     ("3.03", "Resultado bruto", s(206) + s(315)), ("3.04.01", "Despesas com vendas (comercial, marketing e perda de crédito)", -com[q] + s(320)),
                     ("3.04.02", "Despesas gerais e administrativas", -(tot[q] - com[q])), ("3.05", "Resultado antes do financeiro e dos tributos", s(400)),
                     ("3.06", "Resultado financeiro", s(501) + s(502) + s(503) + s(504)), ("3.07", "Resultado antes dos tributos sobre o lucro", s(600)),
                     ("3.08", "IR e CSLL", s(601)), ("3.11", "Lucro líquido do período", s(700))]
            u = fim_t[q]
            b = F.bal
            itens += [("1.01.01", "Caixa e equivalentes", b["Caixa e aplicações"][u]), ("1.01.03.01", "Clientes", b["Contas a receber de clientes"][u] + b["Provisão para perda de crédito"][u]),
                      ("1.01.04", "Estoques", b["Estoque de produto acabado"][u] + b["Estoque de matéria-prima"][u]), ("1.02.03", "Imobilizado", b["Imobilizado"][u]),
                      ("2.01.02", "Fornecedores", sum(b[k][u] for k in b if k.startswith("Fornecedores"))), ("2.01.04", "Empréstimos", b["Empréstimos"][u]), ("2.03", "Patrimônio líquido", F.pl[u])]
            for cod, nome, val in itens:
                linhas.append((q, cod, nome, round(val / 1e6, 1), pub.get((q, cod), np.nan)))
        self.t["fato_demonstracoes_trimestrais"] = pd.DataFrame(linhas, columns=["trimestre", "codigo_cvm", "conta", "simulado_mi", "publicado_controladora_mi"])

    # ---------------- indicadores ----------------
    def _kpis(self):
        F, R, O, cad = self.fin, self.pnl_real, self.pnl_orc, self.cad
        a, N = self.i_pub, F.N
        cal = self.cal
        am, ano, dia = cal["ano_mes"].to_numpy(), cal["ano"].to_numpy(), cal["dia"].to_numpy()
        datas = pd.DatetimeIndex(cal["data"])

        def acum(s, grupo, H):
            return pd.Series(s[:H]).groupby(grupo[:H]).cumsum().to_numpy()

        H = len(cal)
        rl_m, or_m = acum(R[104], am, N), acum(O[104], am, H)
        rl_a, eb_a, eo_a = acum(R[104], ano, N), acum(R[400], ano, N), acum(O[400], ano, H)
        dc_m, do_m = acum(R[206], am, N), acum(O[206], am, H)
        mes_orc = pd.Series(O[104]).groupby(am).transform("sum").to_numpy()
        mes_dcm_orc = pd.Series(O[206]).groupby(am).transform("sum").to_numpy() / np.maximum(mes_orc, 1)
        fr_m = acum(-R[204], am, N)
        im_m, ft_m = acum(F.d["impostos"], am, N), acum(F.d["impostos"] + F.d["rl"], am, N)
        d2c = np.bincount(self.v["i_dia"], np.where(cad.clientes["canal"].to_numpy()[self.v["k"]] == "D2C", self.v["rl"], 0), minlength=N)
        d2_m = acum(d2c, am, N)
        cli = np.zeros((N, len(cad.clientes)))
        np.add.at(cli, (self.v["i_dia"].to_numpy(), self.v["k"].to_numpy()), self.v["rl"].to_numpy())
        grupos = cad.clientes["grupo_economico"].to_numpy()
        ext = ~np.isin(grupos, ["Venda própria", "Diversos"])
        gr = pd.DataFrame(cli[:, ext]).T.groupby(grupos[ext]).sum().T
        r12 = gr.rolling(365, min_periods=180).sum().to_numpy() / np.maximum(pd.Series(cli.sum(1)).rolling(365, min_periods=180).sum().to_numpy(), 1)[:, None]
        maior = np.nanmax(np.where(np.isnan(r12), 0, r12), axis=1)
        dire = -(R[201] + R[202] + R[204] + R[205])
        sg12 = pd.Series(-R[310]).rolling(365, min_periods=180).sum().to_numpy()
        di12 = pd.Series(dire).rolling(365, min_periods=180).sum().to_numpy()
        w = np.array([self.v.loc[self.v["c"] == c, "mat"].sum() for c in range(len(cad.nomes_cat))], dtype=float)
        w /= w.sum()
        idx_o = np.full(N, np.nan)
        for y, co in self.orc.custos.items():
            k = np.where(ano[:N] == y)[0]
            idx_o[k] = (co.idx_material[k] * w).sum(1)
        idx_r = (self.custos.idx_material[:N] * w).sum(1)
        fx_o = np.array([self.orc.par.get(y, {"cambio": np.nan})["cambio"] for y in ano[:N]])
        un = pd.DataFrame(F.un_sku.sum(1)).rolling(28, min_periods=7).mean().to_numpy()[:, 0]
        cob = F.estoque.sum(1) / np.maximum(un, 1)
        rupt = (F.estoque <= 0).sum(1)
        ab, vn = F.aberto_cli.sum(1), F.vencido_cli.sum(1) + F.rj_cli.sum(1)
        ar = pd.DataFrame(F.aberto_cli[:, ext]).T.groupby(grupos[ext]).sum().T.to_numpy()
        conc = ar.max(1) / np.maximum(ab, 1)
        sacado = F.fornecedores["Risco sacado"][2]

        def ant(i):
            """Mesmo dia do ano anterior (29/02 vira 28/02)."""
            d0 = datas[i]
            try:
                d1 = d0.replace(year=d0.year - 1)
            except ValueError:
                d1 = d0.replace(year=d0.year - 1, day=28)
            return (d1 - datas[0]).days

        def farol(x, verde, amarelo, maior_melhor=True):
            if maior_melhor:
                return "verde" if x >= verde else "amarelo" if x >= amarelo else "vermelho"
            return "verde" if x <= verde else "amarelo" if x <= amarelo else "vermelho"

        lin = []
        for i in range(a, N):
            d = datas[i]
            j = ant(i)
            def poe(cod, nome, ag, un_, valor, meta, status):
                lin.append((d, cod, nome, ag, un_, valor, meta, status))
            poe("K01", "Receita líquida do dia", "A08", "R$", R[104][i], O[104][i], "informativo")
            x = rl_m[i] / or_m[i] - 1
            poe("K02", "Receita do mês contra o orçado", "A03", "%", x, 0.0, farol(x, -0.02, -0.05))
            if j >= 0:
                x = rl_m[i] / rl_m[j] - 1 if j >= 0 and rl_m[j] > 0 else np.nan
                poe("K03", "Receita do mês contra o ano anterior", "A08", "%", x, 0.0, farol(x, 0.0, -0.05))
            x = dc_m[i] / rl_m[i]
            poe("K04", "DCM do mês", "A03", "%", x, mes_dcm_orc[i], farol(x - mes_dcm_orc[i], -0.005, -0.015))
            x = mes_orc[i] * rl_m[i] / or_m[i]
            poe("K05", "Projeção de receita do mês", "A03", "R$", x, mes_orc[i], farol(x / mes_orc[i] - 1, -0.02, -0.05))
            poe("K06", "EBIT acumulado no ano", "A02", "R$", eb_a[i], eo_a[i], farol(eb_a[i] - eo_a[i], -5e6, -40e6))
            poe("K07", "Caixa e aplicações", "A04", "R$", F.L["caixa"][i], 950e6, farol(F.L["caixa"][i], 950e6, 750e6))
            dv = F.L["divida"][i] - F.L["caixa"][i]
            poe("K08", "Dívida líquida", "A04", "R$", dv, 300e6, farol(dv, 300e6, 600e6, False))
            x = vn[i] / ab[i]
            poe("K09", "Vencidos e em recuperação judicial sobre a carteira", "A04", "%", x, 0.03, farol(x, 0.03, 0.045, False))
            poe("K10", "Maior grupo de clientes na receita de 12 meses", "A08", "%", maior[i], 0.16, farol(maior[i], 0.16, 0.20, False))
            x = idx_r[i] / idx_o[i] - 1
            poe("K11", "Custo de materiais contra o orçado", "A05", "%", x, 0.0, farol(x, 0.01, 0.03, False))
            x = self.mk["usd_brl"].loc[d] / fx_o[i] - 1
            poe("K12", "Dólar contra o câmbio orçado", "A05", "%", x, 0.0, farol(x, 0.02, 0.06, False))
            x = fr_m[i] / rl_m[i]
            poe("K13", "Frete sobre a receita do mês", "A07", "%", x, 0.05, farol(x, 0.0515, 0.056, False))
            poe("K14", "Cobertura de estoque", "A07", "dias", cob[i], 28.0, "verde" if 20 <= cob[i] <= 38 else "amarelo" if 15 <= cob[i] <= 48 else "vermelho")
            poe("K15", "Produtos sem estoque", "A07", "itens", float(rupt[i]), 0.0, farol(rupt[i], 1, 4, False))
            x = im_m[i] / ft_m[i]
            poe("K16", "Carga de impostos sobre a nota", "A06", "%", x, np.nan, "informativo")
            x = sg12[i] / (sg12[i] + di12[i])
            poe("K17", "SG&A sobre o custo total em 12 meses", "A02", "%", x, 0.15, "verde" if 0.14 <= x <= 0.16 else "amarelo" if 0.13 <= x <= 0.17 else "vermelho")
            poe("K18", "Venda direta (D2C) na receita do mês", "A08", "%", d2_m[i] / rl_m[i], np.nan, "informativo")
            poe("K19", "Maior grupo de clientes na carteira a receber", "A04", "%", conc[i], 0.30, farol(conc[i], 0.30, 0.36, False))
            poe("K20", "Risco sacado em aberto", "A04", "R$", sacado[i], 2300e6, farol(sacado[i], 2300e6, 2700e6, False))
        k = pd.DataFrame(lin, columns=["data", "kpi_id", "indicador", "agente_id", "unidade", "valor", "meta", "farol"])
        k["valor"], k["meta"] = k["valor"].round(5), k["meta"].round(5)
        self.t["fato_kpi_diario"] = k

    # ---------------- projeção do ano ----------------
    def _projecao(self):
        """A cada fechamento, refaz o ano: meses fechados pelo realizado, meses seguintes pelo orçado corrigido pelo desvio dos últimos 3 meses."""
        t, cad = self.t, self.cad
        nomes = cad.produtos["categoria"].to_numpy()
        med = ["receita_liquida", "margem_bruta", "dcm"]
        o = t["fato_orcamento_produto_mensal"]
        o = o.assign(categoria=nomes[o["produto_id"].to_numpy() - 1]).groupby(["ano_mes", "categoria"])[med].sum()
        fech = self._mes_fechado()
        r = t["fato_resumo_mensal"]
        r = r[r["cenario"] == "Real"].groupby(["ano_mes", "categoria"])[med].sum()
        meses = [m for m in dict.fromkeys(r.index.get_level_values(0)) if fech[m]]
        lin = []
        for q, m in enumerate(meses):
            ult = meses[max(0, q - 2): q + 1]
            for c in cad.nomes_cat:
                rs, os_ = r.loc[[(u, c) for u in ult]].sum(), o.loc[[(u, c) for u in ult]].sum()
                vol = 1 + 0.7 * (rs["receita_liquida"] / os_["receita_liquida"] - 1)
                dif = {x: 0.6 * (rs[x] / rs["receita_liquida"] - os_[x] / os_["receita_liquida"]) for x in ("margem_bruta", "dcm")}
                for k in range(1, 13):
                    am = f"{m[:4]}-{k:02d}"
                    if am <= m:
                        z = r.loc[(am, c)]
                        lin.append((m, am, c, "Realizado", *[int(z[x]) for x in med]))
                    else:
                        z = o.loc[(am, c)]
                        rl = z["receita_liquida"] * vol
                        lin.append((m, am, c, "Projetado", int(round(rl)), *[int(round(rl * (z[x] / z["receita_liquida"] + dif[x]))) for x in ("margem_bruta", "dcm")]))
        t["fato_projecao_mensal"] = pd.DataFrame(lin, columns=["versao", "ano_mes", "categoria", "situacao", *med])

    def _datas_mensais(self):
        """Toda tabela mensal ou trimestral ganha uma data de verdade, para ligar no calendário."""
        for nome, d in self.t.items():
            if nome.startswith("fato_") and "ano_mes" in d.columns and "data" not in d.columns:
                d.insert(0, "data_mes", pd.to_datetime(d["ano_mes"] + "-01"))
        d = self.t["fato_demonstracoes_trimestrais"]
        d.insert(0, "data_trimestre", pd.PeriodIndex(d["trimestre"].str.replace("T", "Q"), freq="Q").start_time)
