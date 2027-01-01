"""Demanda esperada por dia, categoria e cliente.

Lógica: o consumidor compra seguindo a sazonalidade do IBGE mais as datas do varejo.
O varejo físico compra da fábrica de 1 a 6 semanas antes. O canal digital fatura no dia da venda.
O total de cada trimestre é ancorado na receita publicada; sem publicação, cresce sobre o ano anterior.
Campanhas como a Black Friday dão desconto: o canal digital na data, o varejo quando compra para a data.
"""
import datetime as dt

import numpy as np
import pandas as pd

from .calendario import datas_varejo

MODOS = ["varejo", "digital", "marketplace", "b2b", "atacado"]


def _ipf(m, linhas, colunas, voltas=200):
    """Ajusta a matriz para bater com os totais de linha e de coluna."""
    m = m.copy()
    for _ in range(voltas):
        m *= (linhas / np.maximum(m.sum(1), 1e-15))[:, None]
        m *= (colunas / np.maximum(m.sum(0), 1e-15))[None, :]
    return m


def _interpola_anos(tabela, anos, datas):
    """Participações mudam aos poucos: valem cheias no meio do ano e são interpoladas entre anos."""
    x = np.array([pd.Timestamp(a, 7, 1).toordinal() for a in anos])
    d = np.array([t.toordinal() for t in datas])
    return np.stack([np.interp(d, x, linha) for linha in tabela], axis=1)


class Demanda:
    def __init__(self, cad, cal):
        self.cad, self.cal = cad, cal
        self.D, self.C, self.K = len(cal), len(cad.categorias), len(cad.clientes)
        self.datas = pd.DatetimeIndex(cal["data"])
        self.modo = np.array([MODOS.index(m) for m in cad.clientes["modo"]])
        self._consumo()
        self._formas()
        self._participacoes()
        self._eventos()
        self._campanhas()

    # ---------- curva do consumidor ----------
    def _consumo(self):
        cal, cad = self.cal, self.cad
        s = cad.p["sazonalidade"]
        base = np.array(s["base_motor"])
        meio = pd.DatetimeIndex([pd.Timestamp(a, m, 15) for a in range(self.datas[0].year - 1, self.datas[-1].year + 2)
                                 for m in range(1, 13)])
        xm = np.array([t.toordinal() for t in meio])
        xd = np.array([t.toordinal() for t in self.datas])
        digital = np.zeros((self.D, self.C))
        loja = np.zeros((self.D, self.C))
        for c, cat in enumerate(cad.categorias):
            idx = base * np.array(cat["estacao"])
            idx = idx / idx.mean()
            curva = np.interp(xd, xm, np.tile(idx, len(xm) // 12))
            forca = self._forca_eventos(cat["dia_das_maes"]) ** cat.get("forca_eventos", 1.0)
            digital[:, c] = curva * forca
            loja[:, c] = curva * forca ** s["expoente_loja"]
        self.consumo_digital, self.consumo_loja = digital, loja

    def _forca_eventos(self, maes):
        f = np.ones(self.D)
        pos = {d.date(): i for i, d in enumerate(self.datas)}

        def poe(dia, valor):
            if dia in pos:
                f[pos[dia]] = max(f[pos[dia]], valor) if valor >= 1 else valor

        um = dt.timedelta(1)
        for ano in range(self.datas[0].year, self.datas[-1].year + 1):
            v = datas_varejo(ano)
            bf = v["black_friday"]
            for dia in range(1, 21):
                poe(dt.date(ano, 11, dia), 1.10)            # esquenta
            for k, val in {-4: 1.7, -3: 1.8, -2: 1.9, -1: 2.6, 0: 6.0, 1: 3.0, 2: 2.5, 3: 2.6}.items():
                poe(bf + k * um, val)
            for k in range(1, 15):
                poe(v["maes"] - k * um, maes)
            for k in range(1, 8):
                poe(v["pais"] - k * um, 1.08)
            for k in range(0, 6):
                poe(v["consumidor"] - k * um, 2.2 if k == 0 else 1.4)
            for dia in range(1, 8):
                poe(dt.date(ano, 9, dia), 1.15)
            poe(v["cliente"], 1.5)
            for dia in range(2, 11):
                poe(dt.date(ano, 1, dia), 1.25)             # saldão
            for dia in range(1, 24):
                poe(dt.date(ano, 12, dia), 1.18)            # Natal
            for dia in range(26, 32):
                poe(dt.date(ano, 12, dia), 0.85)
        return f

    # ---------- forma do faturamento por modo de venda ----------
    def _formas(self):
        cal, s = self.cal, self.cad.p["sazonalidade"]
        util = cal["dia_util"].to_numpy()
        dow = cal["dia_semana"].to_numpy()
        # faturamento para empresas: só dia útil, mais forte no fim do mês e do trimestre
        peso = np.array([0.92, 1.00, 1.03, 1.05, 1.08, 0.0, 0.0])[dow] * util
        rest = cal["dias_uteis_restantes"].to_numpy()
        ordem = cal["dia_util_do_mes"].to_numpy()
        fim_tri = np.isin(cal["mes"], [3, 6, 9, 12])
        peso = peso * np.where(rest <= 2, np.where(fim_tri, 1.70, 1.52), np.where(rest <= 5, 1.24, 1.0))
        peso = peso * np.where(ordem <= 3, 0.74, 1.0)
        mes, dia = cal["mes"].to_numpy(), cal["dia"].to_numpy()
        peso = peso * np.where((mes == 12) & (dia >= 19), 0.48, 1.0) * np.where((mes == 1) & (dia <= 8), 0.70, 1.0)
        # canal digital: todos os dias
        dig = np.array([1.12, 1.08, 1.05, 1.01, 0.98, 0.86, 0.90])[dow] * np.where(cal["feriado"] != "", 0.85, 1.0)
        dig = dig * np.where((dia >= 5) & (dia <= 10), 1.10, 1.0)

        a, b = s["antecipacao_varejo_ini"], s["antecipacao_varejo_fim"]
        ac = np.vstack([np.zeros((1, self.C)), np.cumsum(self.consumo_loja, 0)])
        i0 = np.minimum(np.arange(self.D) + a, self.D - 1)
        i1 = np.minimum(np.arange(self.D) + b + 1, self.D)
        antecipado = (ac[i1] - ac[i0]) / np.maximum(i1 - i0, 1)[:, None]

        ano = cal["ano"].to_numpy()
        ref = ano == 2025

        def norm(x):
            return x / x[ref].mean(0)

        varejo = norm(antecipado * peso[:, None])
        digital = norm(self.consumo_digital * dig[:, None])
        b2b = norm(np.repeat((peso ** 0.8 * util)[:, None], self.C, 1))
        self.forma = np.stack([varejo, digital, 0.55 * varejo + 0.45 * digital, b2b, varejo], axis=0)

    # ---------- participações ----------
    def _participacoes(self):
        cad = self.cad
        anos = [2024, 2025, 2026, 2027]
        tab = np.array([[c["participacao"][str(a)] for a in anos] for c in cad.categorias])
        self.part_cat = _interpola_anos(tab / tab.sum(0), anos, self.datas)          # D x C
        tk = cad.clientes[[f"part_{a}" for a in anos]].to_numpy()
        self.part_cli = _interpola_anos(tk / tk.sum(0), anos, self.datas)            # D x K
        afin = np.ones((self.K, self.C))
        for k, d in enumerate(cad.cli_afin):
            for nome, v in d.items():
                afin[k, cad.nomes_cat.index(nome)] = v
        # Loja Consul não vende lava-louças (só Brastemp); Loja Brastemp não vende ar-condicionado (só Consul)
        nomes = cad.clientes["cliente"].tolist()
        afin[nomes.index("Loja Consul"), cad.nomes_cat.index("Lava-louças")] = 0
        afin[nomes.index("Loja Brastemp"), cad.nomes_cat.index("Air treatment")] = 0
        pc, pk = tab[:, 1] / tab[:, 1].sum(), tk[:, 1] / tk[:, 1].sum()
        m = _ipf(afin * pk[:, None] * pc[None, :], pk, pc)
        self.afinidade = m / (pk[:, None] * pc[None, :])                              # K x C, média 1

    # ---------- eventos ----------
    def _eventos(self):
        cad = self.cad
        self.mult = np.ones((self.D, self.C, self.K))         # redistribui venda
        self.mult_total = np.ones((self.D, self.C, self.K))   # muda o total (só fora da âncora)
        self.dcm_evento = np.zeros((self.D, self.C))
        self.mult_uf = np.ones((self.D, len(cad.ufs)))
        nomes = cad.clientes["cliente"].tolist()
        canais = cad.clientes["canal"].to_numpy()
        ufs = cad.ufs["uf"].tolist()
        for e in cad.eventos.itertuples():
            d = (self.datas >= e.inicio) & (self.datas <= e.fim)
            alvo = self.mult_total if e.afeta_total else self.mult
            m = e.multiplicador_receita
            if e.escopo == "cliente":
                alvo[np.ix_(d, range(self.C), [nomes.index(e.chave)])] *= m
            elif e.escopo == "canal":
                alvo[np.ix_(d, range(self.C), np.where(canais == e.chave)[0])] *= m
            elif e.escopo == "categoria":
                alvo[np.ix_(d, [cad.nomes_cat.index(e.chave)], range(self.K))] *= m
            elif e.escopo == "uf":
                self.mult_uf[d, ufs.index(e.chave)] *= m
            elif e.escopo == "geral":
                self.mult_total[d] *= m
            cats = [cad.nomes_cat.index(e.chave)] if e.escopo == "categoria" else range(self.C)
            for c in cats:
                self.dcm_evento[d, c] += e.ajuste_dcm_pp / 100

    # ---------- campanhas ----------
    def _campanhas(self):
        """Desconto extra por dia, categoria e cliente. Quando duas campanhas se cruzam, vale a maior."""
        p, cad = self.cad.p["promocao"], self.cad
        canais = cad.clientes["canal"].to_numpy()
        desc = np.zeros((self.D, self.K))
        self.campanhas = []                                              # nome, início, fim e descontos: usado nas atas
        for ano in range(self.datas[0].year - 1, self.datas[-1].year + 2):
            v = datas_varejo(ano)
            v |= {"ano_novo": dt.date(ano, 1, 1), "setembro": dt.date(ano, 9, 1), "natal": dt.date(ano, 12, 25)}
            for c in p["campanha"]:
                a = pd.Timestamp(v[c["ancora"]])
                self.campanhas.append((c["nome"], a + pd.Timedelta(days=c["de"]), a + pd.Timedelta(days=c["ate"]), c["desconto"]))
                d = (self.datas >= a + pd.Timedelta(days=c["de"])) & (self.datas <= a + pd.Timedelta(days=c["ate"]))
                for canal, x in c["desconto"].items():
                    k = np.where(canais == canal)[0]
                    desc[np.ix_(d, k)] = np.maximum(desc[np.ix_(d, k)], x)
        peso = np.array([p["peso_categoria"][n] for n in cad.nomes_cat])
        self.desconto = desc[:, None, :] * peso[None, :, None]          # D x C x K

    def reserva_promo(self):
        """Quanto de DCM as campanhas tiram, na média do mês: o preço de tabela já guarda esse espaço."""
        am = self.cal["ano_mes"].to_numpy()
        medio = np.array([(c["dcm_min"] + c["dcm_max"]) / 2 for c in self.cad.categorias])
        out = np.zeros((self.D, self.C))
        for m in dict.fromkeys(am):
            i = am == m
            out[i] = (self.x0[i] * self.desconto[i]).sum((0, 2)) / np.maximum(self.x0[i].sum((0, 2)), 1) * (1 - medio)
        return out

    # ---------- receita esperada em R$ ----------
    def _bruta(self, part_cat, part_cli, mult=1.0):
        w = self.forma[self.modo].transpose(1, 2, 0)          # D x C x K
        return w * part_cat[:, :, None] * part_cli[:, None, :] * self.afinidade.T[None] * mult

    def esperada(self):
        """Receita líquida esperada (R$) por dia, categoria e cliente, já no nível certo de cada trimestre.

        Trimestre publicado: o total é o da âncora. Trimestre vivo: um evento novo só mexe do próprio dia em diante.
        """
        r = self.cad.p["receita"]
        w0 = self._bruta(self.part_cat, self.part_cli)
        w = w0 * self.mult
        tri = self.cal["trimestre"].to_numpy()
        ordem = list(dict.fromkeys(tri))
        self.alvo = alvo = {}
        for q in ordem:
            if q in r["ancora"]:
                alvo[q] = r["ancora"][q] * r["fator_mercado_interno"] * 1e6
            else:
                ano, t = int(q[:4]), q[4:]
                g = r["crescimento"].get(str(ano), r["crescimento"]["padrao"])
                alvo[q] = alvo.get(f"{ano - 1}{t}", 2450e6) * (1 + g)
        self.ancorado = np.array([q in r["ancora"] for q in tri])
        x, x0 = np.zeros_like(w), np.zeros_like(w)
        for q in ordem:
            i = tri == q
            if i.sum() <= 80:                                   # pedaço de trimestre no fim do calendário
                continue
            x0[i] = w0[i] * (alvo[q] / w0[i].sum())
            if q in r["ancora"]:
                x[i] = w[i] * (alvo[q] / w[i].sum())
            else:
                x[i] = w[i] * (x0[i].sum((1, 2)) / w[i].sum((1, 2)))[:, None, None] * self.mult_total[i]
        self.x0 = x0                                            # sem eventos: é o que o planejamento enxerga
        return x

    def regimes(self):
        """Eventos em vigor em cada dia. A fábrica planeja com o que já aconteceu, nunca com o evento que ainda vai vir."""
        tot = np.where(self.ancorado[:, None, None], 1.0, self.mult_total)
        m = np.concatenate([self.mult, tot], axis=1)
        muda = np.concatenate([[True], (m[1:] != m[:-1]).any((1, 2))])
        return np.cumsum(muda) - 1, self.mult[muda], tot[muda]

    def curva_trimestral(self, ano, modelo):
        """Peso de cada trimestre no orçamento: parte do ano anterior, parte da curva do modelo."""
        b = self.cad.p["orcamento"]["peso_ano_anterior"]
        ant = np.array([self.alvo.get(f"{ano - 1}T{t}", 0.0) for t in range(1, 5)])
        if ano - 1 < self.cad.p["motor"]["inicio_publicado"].year or (ant <= 0).any():
            return modelo
        return b * ant / ant.sum() + (1 - b) * modelo

    def orcada(self, ano, receita_mi):
        """Orçamento do ano: sem os eventos que ninguém conhecia em dezembro do ano anterior."""
        i = (self.cal["ano"] == ano).to_numpy()
        corte = pd.Timestamp(ano - 1, 12, 1)
        ref = int(np.argmin(np.abs((self.datas - corte).days)))
        pcat = np.repeat(self.part_cat[ref][None], self.D, 0)
        pcli = np.repeat(self.part_cli[ref][None], self.D, 0)
        mult = np.ones((self.D, self.C, self.K))
        nomes = self.cad.clientes["cliente"].tolist()
        for e in self.cad.eventos.itertuples():
            if e.inicio < corte and e.escopo == "cliente":
                d = (self.datas >= e.inicio) & (self.datas <= e.fim)
                mult[np.ix_(d, range(self.C), [nomes.index(e.chave)])] *= e.multiplicador_receita
        w = self._bruta(pcat, pcli, mult)
        tri = self.cal["trimestre"].to_numpy()
        ts = [i & (tri == f"{ano}T{t}") for t in range(1, 5)]
        soma = np.array([w[t].sum() for t in ts])
        parte = self.curva_trimestral(ano, soma / soma.sum())
        x = np.zeros_like(w)
        for t, q in zip(ts, range(4)):
            x[t] = w[t] * (receita_mi * 1e6 * parte[q] / soma[q])
        return x
