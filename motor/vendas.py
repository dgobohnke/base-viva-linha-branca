"""Gera as linhas de faturamento de cada dia: produto x cliente x estado."""
import numpy as np
import pandas as pd


def fator_impostos(cad, ano, uf_idx, cat_idx):
    """Imposto sobre a receita já sem incentivos, por linha. Devolve total e abertura por tributo."""
    p = cad.p["impostos"]
    icms = cad.ufs["icms_efetivo"].to_numpy()[uf_idx]
    ipi = np.array([c["ipi"] for c in cad.categorias])[cat_idx]
    manaus = np.array(["Manaus" in c["fabrica"] for c in cad.categorias])[cat_idx]
    red = np.where(manaus, p["reducao_manaus_federal"], 1.0)
    if ano < p["ano_virada"]:
        pc = p["pis_cofins"] * (1 - icms) * red
        zero = np.zeros_like(icms)
        return {"icms": icms, "pis_cofins": pc, "ipi": ipi * (1 - icms), "cbs": zero, "ibs": zero}
    base = (1 - icms) / (1 + p["cbs_2027"] + p["ibs_2027"])
    zero = np.zeros_like(icms)
    return {"icms": icms, "pis_cofins": zero, "ipi": zero, "cbs": p["cbs_2027"] * base * red, "ibs": p["ibs_2027"] * base * red}


class Vendas:
    def __init__(self, cad, cal, dem, custos):
        self.cad, self.cal, self.dem, self.custos = cad, cal, dem, custos
        self.sku = custos.tabelas_sku()
        self._mix_sku()
        self._mix_uf()
        self._fatores()

    def _mix_sku(self):
        """Probabilidade de cada produto dentro da categoria, por cliente e por ano."""
        p, c = self.cad.produtos, self.cad.clientes
        brast = (p["marca"] == "Brastemp").to_numpy()
        self.sku_cat = [np.where(p["cat_idx"] == i)[0] for i in range(len(self.cad.categorias))]
        anos = range(int(self.cal["ano"].min()), int(self.cal["ano"].max()) + 1)
        self.prob_sku = {}
        for ano in anos:
            peso = p["peso_categoria"].to_numpy() * (1 + p["tendencia_anual"].to_numpy()) ** (ano - 2025)
            m = np.where(brast[None], c["peso_brastemp"].to_numpy()[:, None], 1.0) * peso[None]
            for idx in self.sku_cat:
                m[:, idx] /= m[:, idx].sum(1, keepdims=True)
            self.prob_sku[ano] = m                                    # K x S
        self.brast = brast

    def _mix_uf(self):
        """Pegada geográfica: cada rede vende onde atua e o total bate com renda e varejo por estado (IBGE)."""
        from .demanda import _ipf
        u, cad = self.cad.ufs, self.cad
        alvo = u["parte_demanda"].to_numpy() / u["parte_demanda"].sum()
        siglas = u["uf"].tolist()
        base = np.zeros((len(cad.clientes), len(u)))
        for k, d in enumerate(cad.cli_ufs):
            if d is None:
                base[k] = alvo
            else:
                for uf, v in d.items():
                    base[k, siglas.index(uf)] = v
        base /= base.sum(1, keepdims=True)
        part = cad.clientes["part_2025"].to_numpy()
        part = part / part.sum()
        m = _ipf(base * part[:, None], part, alvo)
        self.prob_uf = m / m.sum(1, keepdims=True)                    # K x U
        clima = u["clima_ar"].to_numpy()
        ar = self.prob_uf * clima[None]
        self.prob_uf_ar = ar / ar.sum(1, keepdims=True)

    def _fatores(self):
        cad = self.cad
        c, u = cad.clientes, cad.ufs
        part = c["part_2025"].to_numpy() / c["part_2025"].sum()
        # preço por cliente: média 1 na carteira, então a DCM média do produto é a do cadastro
        self.f_preco = np.zeros((len(c), len(cad.produtos)))
        w = part[:, None] * self.dem.afinidade[:, cad.produtos["cat_idx"]] * self.prob_sku[2025]
        w = w / w.sum(0, keepdims=True)
        bruto = np.repeat(c["fator_preco"].to_numpy()[:, None], len(cad.produtos), 1)
        self.f_preco = bruto / (w * bruto).sum(0, keepdims=True)
        # frete por cliente e estado: Manaus tem mapa próprio
        manaus = np.array(["Manaus" in x["fabrica"] for x in cad.categorias])
        fk = c["fator_frete"].to_numpy()
        self.f_frete = np.zeros((len(cad.categorias), len(c), len(u)))
        for i in range(len(cad.categorias)):
            dist = u["frete_manaus" if manaus[i] else "frete_sul_sudeste"].to_numpy()
            pu = self.prob_uf_ar if cad.nomes_cat[i] == "Air treatment" else self.prob_uf
            f = fk[:, None] * dist[None]
            peso = part[:, None] * self.dem.afinidade[:, i][:, None] * pu
            self.f_frete[i] = f / ((peso * f).sum() / peso.sum())
        # verba de cada cliente: negociada, muda um pouco de mês a mês
        am = self.cal["ano_mes"].to_numpy()
        self.incentivo = np.zeros((len(am), len(c)))
        for m in dict.fromkeys(am):
            rng = np.random.default_rng([cad.p["motor"]["semente"], int(m[:4]), int(m[5:]), 12])
            self.incentivo[am == m] = c["incentivo"].to_numpy() * np.exp(rng.normal(0, 0.04, len(c)))

    def gerar(self, x, i_ini, i_fim, choque):
        """Sorteia as linhas de cada dia. O sorteio depende só da semente e da data: refazer dá sempre o mesmo número."""
        cad = self.cad
        semente = cad.p["motor"]["semente"]
        datas = pd.DatetimeIndex(self.cal["data"])
        anos = self.cal["ano"].to_numpy()
        modo, desc = self.dem.modo, self.dem.desconto
        K, C = len(cad.clientes), len(cad.categorias)
        cat = cad.produtos["cat_idx"].to_numpy()
        self.cat_ar = cad.nomes_cat.index("Air treatment")
        maxs = max(len(i) for i in self.sku_cat)
        dig = np.where(modo == 1)[0]
        b2 = np.where(modo != 1)[0]
        tam = np.where(modo == 2, 200e3, 420e3)                                    # valor típico de uma linha de pedido
        proprio = cad.clientes["valor_linha_mil"].to_numpy(dtype=float) * 1e3
        tam = np.where(np.isnan(proprio), tam, proprio)
        teto_l = np.where((modo == 2) | ~np.isnan(proprio), 40, 9)                  # máximo de linhas em um pedido
        por_linha = np.array([c.get("unidades_por_linha", 12) for c in cad.categorias])[cat]
        teto_uf = np.array([c.get("estados_por_dia", 18) for c in cad.categorias])[cat]
        corte = np.where(np.isin(modo, [0, 3, 4]), 170e3, 45e3)
        blocos, cum_ano = [], {}
        for d in range(i_ini, i_fim + 1):
            ano = int(anos[d])
            rng = np.random.default_rng([semente, int(datas[d].strftime("%Y%m%d"))])
            r_dia = np.exp(rng.normal(0, 0.055) - 0.055 ** 2 / 2)
            r_cat = np.exp(rng.normal(0, 0.06, C) - 0.06 ** 2 / 2)
            r_cli = np.exp(rng.normal(0, 0.17, K) - 0.17 ** 2 / 2)
            r_cli[dig] = r_cli[dig] ** 0.35                                        # milhares de consumidores oscilam menos que um comprador
            esp = x[d] * r_dia * r_cat[:, None] * r_cli[None, :] * choque[d]      # C x K
            preco = self.sku["preco"][d][None] * self.f_preco * (1 - desc[d][cat].T)   # K x S
            pu = self.prob_uf * self.dem.mult_uf[d][None]
            pu_ar = self.prob_uf_ar * self.dem.mult_uf[d][None]
            cu, cu_ar = np.cumsum(pu / pu.sum(1, keepdims=True), 1), np.cumsum(pu_ar / pu_ar.sum(1, keepdims=True), 1)
            cu[:, -1] = cu_ar[:, -1] = 1.0
            # --- redes, marketplaces, empresas e atacado: pedidos com poucas linhas. O pedido pequeno acumula e sai de uma vez
            prob = np.clip(esp / corte[None], 0.06, 1.0)
            ativo = (rng.random((C, K)) < prob) & (esp > 0)
            ativo[:, dig] = False
            ci, ki = np.nonzero(ativo)
            if len(ci):
                valor = esp[ci, ki] / prob[ci, ki]
                n = 1 + np.minimum(rng.poisson(valor / tam[ki] + 0.75), teto_l[ki])
                pos = np.repeat(np.arange(len(ci)), n)
                c_l, k_l = ci[pos], ki[pos]
                if ano not in cum_ano:
                    cm = np.ones((K, C, maxs))
                    for i, idx in enumerate(self.sku_cat):
                        cm[:, i, :len(idx)] = np.cumsum(self.prob_sku[ano][:, idx], 1)
                        cm[:, i, len(idx) - 1:] = 1.0
                    cum_ano[ano] = cm
                pick = (rng.random(len(pos))[:, None] > cum_ano[ano][k_l, c_l]).sum(1)
                s_l = np.array([self.sku_cat[a][b] for a, b in zip(c_l, pick)])
                u_l = self._estado(rng, cu, cu_ar, k_l, c_l)
                g = rng.gamma(2.2, 1.0, len(pos))
                v_l = valor[pos] * g / np.bincount(pos, g, minlength=len(ci))[pos]  # divisão do valor entre as linhas do pedido
                p_l = preco[k_l, s_l] * (1 + rng.normal(0, 0.012, len(pos)))
                blocos.append(self._linhas(d, s_l, k_l, u_l, c_l, np.maximum(1, np.rint(v_l / p_l)).astype(int), p_l))
            # --- venda direta ao consumidor: todo produto vende todo dia, espalhado pelos estados
            med = esp[cat][:, dig].T * self.prob_sku[ano][dig] / preco[dig]        # unidades esperadas, cliente x produto
            q = rng.poisson(med * np.exp(rng.normal(0, 0.22, med.shape) - 0.22 ** 2 / 2))
            kk, ss = np.nonzero(q)
            q = q[kk, ss]
            j = np.minimum(q, np.clip(1 + q // por_linha[ss], np.where(q >= 6, 3, 2), teto_uf[ss]))     # em quantos estados o produto cai no dia
            pos = np.repeat(np.arange(len(q)), j)
            ordem = np.arange(len(pos)) - np.repeat(np.cumsum(j) - j, j)
            q_l = q[pos] // j[pos] + (ordem < q[pos] % j[pos])
            k_l, s_l = dig[kk[pos]], ss[pos]
            c_l = cat[s_l]
            u_l = self._estado(rng, cu, cu_ar, k_l, c_l)
            p_l = preco[k_l, s_l] * (1 + rng.normal(0, 0.012, len(pos)))
            blocos.append(self._linhas(d, s_l, k_l, u_l, c_l, q_l, p_l))
        v = pd.concat(blocos, ignore_index=True)
        v = v.groupby(["i_dia", "s", "k", "u", "c"], as_index=False, sort=True).sum()
        # impostos e receita bruta
        ano_l = anos[v["i_dia"].to_numpy()]
        trib = {t: np.zeros(len(v)) for t in ("icms", "pis_cofins", "ipi", "cbs", "ibs")}
        for ano in np.unique(ano_l):
            m = ano_l == ano
            f = fator_impostos(cad, int(ano), v["u"].to_numpy()[m], v["c"].to_numpy()[m])
            for t in trib:
                trib[t][m] = f[t]
        t_total = sum(trib.values())
        rl = np.rint(v["rl"].to_numpy())
        faturado = rl / (1 - t_total)
        for t in trib:
            v[t] = np.rint(faturado * trib[t])
        v["impostos"] = v[list(trib)].sum(axis=1)
        faturado = rl + v["impostos"].to_numpy()
        i, k, c = v["i_dia"].to_numpy(), v["k"].to_numpy(), v["c"].to_numpy()
        inc = 1 - (1 - self.incentivo[i, k]) * (1 - desc[i, c, k])                 # o desconto da campanha soma na verba
        v["incentivos"] = np.rint(faturado * inc / (1 - inc))
        v["receita_bruta"] = faturado + v["incentivos"]
        v["rl"] = rl
        for col in ("mat", "man", "log", "gar"):
            v[col] = np.rint(v[col])
        v["margem_bruta"] = v["rl"] - v["mat"] - v["man"]
        v["dcm"] = v["margem_bruta"] - v["log"] - v["gar"]
        return v

    def _estado(self, rng, cu, cu_ar, k, c):
        """Sorteia o estado de cada linha. Ar-condicionado segue o mapa do calor."""
        return (rng.random(len(k))[:, None] > np.where((c == self.cat_ar)[:, None], cu_ar[k], cu[k])).sum(1)

    def _linhas(self, d, s, k, u, c, q, preco):
        t = self.sku
        return pd.DataFrame({"i_dia": d, "s": s, "k": k, "u": u, "c": c, "quantidade": q, "rl": q * preco,
                             "mat": q * t["material"][d, s], "man": q * t["manufatura"][d, s],
                             "log": q * t["logistica"][d, s] * self.f_frete[c, k, u], "gar": q * t["garantia"][d, s]})
