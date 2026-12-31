"""Custo direto unitário puxado por dólar e commodities reais, com defasagem de estoque e contrato."""
import numpy as np
import pandas as pd

SERIES = ("usd_brl", "brent", "cobre", "aluminio", "minerio", "aco_br", "resina_br", "ipca_indice")


def indice_insumo(rel, x):
    """Índice de um insumo a partir das variações de mercado.

    Uma parte segue a fórmula de contrato (dólar, commodity e IPCA); a outra segue o preço ao produtor no Brasil (IPP).
    """
    v = rel["usd_brl"] ** x["b"] * rel["ipca_indice"] ** x["c"]
    if x["serie"]:
        v = v * rel[x["serie"]] ** x["a"]
    w = x.get("peso_ipp", 0.0)
    return v ** (1 - w) * rel[x["ipp"]] ** w if w else v


class Custos:
    """Índices valem 1,00 na data de referência (30/12/2026, quando os preços de site foram coletados)."""

    REF = pd.Timestamp("2026-12-30")

    def __init__(self, cad, cal, mercado, dcm_evento, reserva_promo):
        self.cad, self.cal = cad, cal
        self.datas = pd.DatetimeIndex(cal["data"])
        self.D, self.C = len(cal), len(cad.categorias)
        self.insumos = list(cad.p["custo"]["insumos"])
        self.reserva_promo = reserva_promo                            # D x C: desconto médio já esperado nas campanhas
        self._partes()
        self._indices(mercado)
        self._precos(dcm_evento)

    def _partes(self):
        """Frete nasce da cubagem (R$ por m3). O resto do custo direto se divide em materiais, manufatura e garantia."""
        p = self.cad.produtos
        cat = p["cat_idx"].to_numpy()
        self.frete_ref = np.array([k["frete_m3"] for k in self.cad.categorias])[cat] * p["cubagem_m3"].to_numpy()
        preco = p["preco_consumidor"].to_numpy() * self.cad.p["custo"]["preco_liquido_sobre_consumidor"]
        direto = preco * (1 - p["dcm_alvo"].to_numpy())
        un = p["peso_categoria"].to_numpy() / preco
        part = np.zeros((self.C, 4))
        for c, k in enumerate(self.cad.categorias):
            i = cat == c
            fr = (un * self.frete_ref)[i].sum() / (un * direto)[i].sum()
            resto = np.array([k["custo"][x] for x in ("materiais", "manufatura", "garantia")])
            resto = resto / resto.sum() * (1 - fr)
            part[c] = resto[0], resto[1], fr, resto[2]
        self.partes = part                                            # materiais, manufatura, logística, garantia

    def _media_defasada(self, s):
        """Média de mercado entre 90 e 60 dias atrás: é o material que está saindo do estoque hoje."""
        c = self.cad.p["custo"]
        a, b = c["defasagem_ini"], c["defasagem_fim"]
        return s.rolling(b - a + 1, min_periods=1).mean().shift(a).bfill()

    def _soma_insumos(self, idx):
        """Índice de materiais por categoria: soma dos insumos com o peso de cada um."""
        mat = np.zeros((self.D, self.C))
        for i, cat in enumerate(self.cad.categorias):
            for nome, w in cat["insumos"].items():
                mat[:, i] += w * np.asarray(idx[nome])
        return mat

    def _indices(self, mercado):
        c = self.cad.p["custo"]
        m = mercado.copy()
        # o calendário passa do último dia de mercado: o futuro repete o último valor (só para planejar)
        m = m.reindex(self.datas.union(m.index)).ffill().bfill()
        lag = pd.DataFrame({k: self._media_defasada(m[k]) for k in SERIES}).reindex(self.datas)
        recente = pd.DataFrame({k: m[k].rolling(31, min_periods=1).mean() for k in SERIES}).reindex(self.datas)
        ref = lag.loc[self.REF] if self.REF in lag.index else lag.iloc[-1]
        self.mercado_defasado, self.mercado_ref = lag, ref
        rel, rec = lag / ref, recente / ref
        self.idx_insumo = pd.DataFrame({n: indice_insumo(rel, x) for n, x in c["insumos"].items()})
        self.idx_manufatura = rel["ipca_indice"].to_numpy()
        self.idx_logistica = (rel["ipca_indice"] ** 0.6 * (rel["brent"] * rel["usd_brl"]) ** 0.20).to_numpy()
        self.idx_material = self._soma_insumos(self.idx_insumo)       # D x C
        # custo em formação: o que o mercado dos últimos 30 dias vai virar no custo daqui a 60 a 90 dias
        self.idx_em_formacao = self._soma_insumos({n: indice_insumo(rec, x) for n, x in c["insumos"].items()})
        self._direto()

    def _direto(self):
        p = self.partes
        self.idx_direto = ((p[:, 0] + p[:, 3]) * self.idx_material + p[:, 1] * self.idx_manufatura[:, None]
                           + p[:, 2] * self.idx_logistica[:, None])

    def _precos(self, dcm_evento):
        """A DCM cede quando o custo sobe mais rápido que o preço e volta quando o preço alcança."""
        c = self.cad.p["custo"]
        s = pd.DataFrame(self.idx_direto)
        tendencia = s.ewm(span=c["repasse_dias"], min_periods=1).mean().to_numpy()
        surpresa = -(self.idx_direto / tendencia - 1) * c["sensibilidade_dcm"]
        self.desvio_dcm = surpresa + dcm_evento                       # D x C, em fração

    def tabelas_sku(self):
        """Devolve, por dia e produto: DCM, preço líquido médio e custos unitários."""
        p = self.cad.produtos
        cat = p["cat_idx"].to_numpy()
        lo = np.array([k["dcm_min"] for k in self.cad.categorias])[cat]
        hi = np.array([k["dcm_max"] for k in self.cad.categorias])[cat]
        folga = 0.004
        alvo = p["dcm_alvo"].to_numpy()
        # o piso guarda espaço para o desconto das campanhas, então a margem do mês fica dentro da faixa mesmo na Black Friday
        dcm = np.clip(alvo[None] + self.desvio_dcm[:, cat], lo + folga + self.reserva_promo[:, cat], hi - folga)
        i_ref = int(np.argmin(np.abs((self.datas - self.REF).days)))
        preco_ref = p["preco_consumidor"].to_numpy() * self.cad.p["custo"]["preco_liquido_sobre_consumidor"]
        resto = preco_ref * (1 - dcm[i_ref]) - self.frete_ref
        q = self.partes[cat]
        q = q / (1 - q[:, 2:3])                                       # materiais, manufatura e garantia sobre o custo sem frete
        im = self.idx_material[:, cat] / self.idx_material[i_ref, cat]
        u = {
            "material": resto * q[:, 0] * im,
            "manufatura": resto * q[:, 1] * (self.idx_manufatura / self.idx_manufatura[i_ref])[:, None],
            "logistica": self.frete_ref * (self.idx_logistica / self.idx_logistica[i_ref])[:, None],
            "garantia": resto * q[:, 3] * im,
        }
        u["preco"] = sum(u.values()) / (1 - dcm)
        u["dcm"] = dcm
        return u
