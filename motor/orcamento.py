"""Cenário Orçado: o que a empresa esperava em dezembro do ano anterior."""
import numpy as np
import pandas as pd

from .custos import Custos, indice_insumo
from .financeiro import PACOTE_SEM_CAIXA, sga_mensal


class Orcamento:
    def __init__(self, cad, cal, dem, vendas_obj, mercado, anos, receita_realizada):
        self.cad, self.cal, self.dem, self.vo, self.mk = cad, cal, dem, vendas_obj, mercado
        self.anos = anos
        self.diario, self.produto, self.cliente, self.uf, self.sga = [], [], [], [], []
        self.custos, self.sku = {}, {}
        self.par = {}
        for ano in anos:
            self._ano(ano, receita_realizada)
        cols = ["i_dia", "c", "marca", "canal", "quantidade", "rl", "mat", "man", "log", "gar"]
        self.diario = pd.concat(self.diario, ignore_index=True)[cols]
        self.produto = pd.concat(self.produto, ignore_index=True)
        self.cliente = pd.concat(self.cliente, ignore_index=True)
        self.uf = pd.concat(self.uf, ignore_index=True)

    def parametros(self, ano, realizada):
        o = self.cad.p["orcamento"]
        if str(ano) in o:
            return dict(o[str(ano)])
        pad = o["padrao"]                                      # ano novo sem orçamento cadastrado: regra padrão
        fx = float(self.mk["usd_brl"].loc[f"{ano - 1}-11"].mean())
        ult = max(int(a) for a in o if a.isdigit())
        return {"receita_liquida": realizada[ano - 1] / 1e6 * (1 + pad["crescimento"]), "cambio": round(fx, 2),
                "ipca": pad["ipca"], "sga": o[str(ult)]["sga"] * (1 + pad["crescimento_sga"]) ** (ano - ult),
                "resultado_financeiro": dict(pad["resultado_financeiro"])}

    def _mercado_orcado(self, ano, par):
        """Até novembro vale o mercado real; depois, câmbio e inflação do orçamento e commodities paradas."""
        corte = pd.Timestamp(ano - 1, 11, 30)
        m = self.mk.loc[:corte].copy()
        futuro = pd.date_range(corte + pd.Timedelta(days=1), pd.Timestamp(ano, 12, 31))
        nov = self.mk.loc[f"{ano - 1}-11-01":corte].mean()
        f = pd.DataFrame(index=futuro, columns=m.columns, dtype=float)
        for c in ("brent", "cobre", "aluminio", "minerio", "aco_br", "resina_br"):
            f[c] = nov[c]
        f["usd_brl"] = par["cambio"]
        f["selic_aa"] = self.mk["selic_aa"].iloc[-1]
        f["ipca_indice"] = m["ipca_indice"].iloc[-1] * (1 + par["ipca"]) ** (np.arange(1, len(futuro) + 1) / 365)
        return pd.concat([m, f])

    def _ano(self, ano, realizada):
        cad, vo = self.cad, self.vo
        par = self.parametros(ano, realizada)
        self.par[ano] = par
        x = self.dem.orcada(ano, par["receita_liquida"])
        i_ano = np.where((self.cal["ano"] == ano).to_numpy())[0]
        real = vo.custos
        cu = Custos.__new__(Custos)
        cu.cad, cu.cal, cu.datas, cu.D, cu.C, cu.partes = cad, self.cal, real.datas, real.D, real.C, real.partes
        cu._indices(self._mercado_orcado(ano, par))
        # recoloca na mesma referência do realizado, para os índices serem comparáveis
        aj = cu.mercado_ref / real.mercado_ref
        cu.mercado_ref = real.mercado_ref
        for nome, k in cad.p["custo"]["insumos"].items():
            cu.idx_insumo[nome] = cu.idx_insumo[nome] * indice_insumo(aj, k)
        cu.idx_manufatura = cu.idx_manufatura * aj["ipca_indice"]
        cu.idx_logistica = cu.idx_logistica * aj["ipca_indice"] ** 0.6 * (aj["brent"] * aj["usd_brl"]) ** 0.20
        cu.idx_material = mat = cu._soma_insumos(cu.idx_insumo)
        t = vo.sku
        i_ref = int(np.argmin(np.abs((cu.datas - Custos.REF).days)))
        cat = cad.produtos["cat_idx"].to_numpy()
        lo = np.array([k["dcm_min"] for k in cad.categorias])[cat] + 0.004
        hi = np.array([k["dcm_max"] for k in cad.categorias])[cat] - 0.004
        dcm = np.clip(cad.produtos["dcm_alvo"].to_numpy()[None], lo + real.reserva_promo[:, cat], hi)
        u = {
            "material": t["material"][i_ref] * mat[:, cat] / real.idx_material[i_ref, cat],
            "manufatura": t["manufatura"][i_ref] * (cu.idx_manufatura / real.idx_manufatura[i_ref])[:, None],
            "logistica": t["logistica"][i_ref] * (cu.idx_logistica / real.idx_logistica[i_ref])[:, None],
            "garantia": t["garantia"][i_ref] * mat[:, cat] / real.idx_material[i_ref, cat],
        }
        u["preco"] = sum(u.values()) / (1 - dcm)
        self.custos[ano], self.sku[ano] = cu, u

        K, U = len(cad.clientes), len(cad.ufs)
        marca = cad.produtos["marca"].to_numpy()
        canal = cad.clientes["canal"].to_numpy()
        mes = self.cal["mes"].to_numpy()[i_ano]
        pr = vo.prob_sku[ano]
        cat_ar = cad.nomes_cat.index("Air treatment")
        prod_ac, cli_ac = np.zeros((12, len(cat), 6)), np.zeros((12, K, 6))
        uf_ac = np.zeros((12, U))
        for ci, idx in enumerate(vo.sku_cat):
            pu = vo.prob_uf_ar if ci == cat_ar else vo.prob_uf
            fr = (pu * vo.f_frete[ci]).sum(1)                                   # frete médio por cliente
            rl = x[i_ano][:, ci, :, None] * pr[None][:, :, idx]                 # dia x cliente x produto
            desc = 1 - self.dem.desconto[i_ano][:, ci, :, None]                 # as campanhas já entram no orçamento
            q = rl / (u["preco"][i_ano][:, None, idx] * vo.f_preco[None][:, :, idx] * desc)
            blocos = [q, rl, q * u["material"][i_ano][:, None, idx], q * u["manufatura"][i_ano][:, None, idx],
                      q * u["logistica"][i_ano][:, None, idx] * fr[None, :, None], q * u["garantia"][i_ano][:, None, idx]]
            for j, b in enumerate(blocos):
                for m in range(12):
                    s = b[mes == m + 1]
                    prod_ac[m, idx, j] += s.sum((0, 1))
                    cli_ac[m, :, j] += s.sum((0, 2))
            for m in range(12):
                uf_ac[m] += (rl[mes == m + 1].sum((0, 2))[:, None] * pu).sum(0)
            for mk_ in ("Brastemp", "Consul"):
                mb = marca[idx] == mk_
                if not mb.any():
                    continue
                for cn in pd.unique(canal):
                    kc = canal == cn
                    val = [b[:, kc][:, :, mb].sum((1, 2)) for b in blocos]
                    if val[1].sum() <= 0:
                        continue
                    self.diario.append(pd.DataFrame({"i_dia": i_ano, "c": ci, "marca": mk_, "canal": cn, "quantidade": val[0],
                                                     "rl": val[1], "mat": val[2], "man": val[3], "log": val[4], "gar": val[5]}))
        nomes = ["quantidade", "rl", "mat", "man", "log", "gar"]
        for m in range(12):
            am = f"{ano}-{m + 1:02d}"
            self.produto.append(pd.DataFrame(prod_ac[m], columns=nomes).assign(ano_mes=am, s=np.arange(len(cat))))
            self.cliente.append(pd.DataFrame(cli_ac[m], columns=nomes).assign(ano_mes=am, k=np.arange(K)))
            self.uf.append(pd.DataFrame({"ano_mes": am, "u": np.arange(U), "rl": uf_ac[m]}))
            dias = pd.Period(am).days_in_month
            for pacote, area, valor in sga_mensal(cad, ano, m + 1, dias, orcado=par["sga"]):
                self.sga.append((am, pacote, area, valor))
