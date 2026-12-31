"""Do faturamento ao caixa: estoque, contas a receber, fornecedores, P&L e balanço, dia a dia.

Tudo nasce de lançamentos diários, então o balanço fecha por construção e o caixa bate com ele.
"""
import datetime as dt

import numpy as np
import pandas as pd

PACOTE_SEM_CAIXA = "Depreciação e amortização"
PACOTE_FOLHA = "Pessoal e encargos"


def sga_mensal(cad, ano, mes, dias_mes, orcado=None):
    """Despesa do mês por pacote e área. O realizado oscila um pouco; o orçado é liso."""
    s = cad.p["sga"]
    if orcado is not None:
        total = orcado
    elif str(ano) in s["realizado"]:
        total = s["realizado"][str(ano)]
    else:
        ult = max(int(a) for a in s["realizado"])
        total = s["realizado"][str(ult)] * (1 + s["crescimento_padrao"]) ** (ano - ult)
    rng = np.random.default_rng([cad.p["motor"]["semente"], ano, mes, 77])
    linhas = []
    for pacote, peso in s["pacotes"].items():
        saz = np.array(s["sazonalidade"].get(pacote, [1.0] * 12))
        fatia = saz[mes - 1] / saz.sum()
        areas = s["areas"][pacote]
        tot_area = sum(areas.values())
        for area, w in areas.items():
            ruido = 1.0 if orcado is not None else float(np.exp(rng.normal(0, 0.035)))
            linhas.append((pacote, area, total * 1e6 * peso * fatia * w / tot_area * ruido))
    return linhas


class Financeiro:
    def __init__(self, cad, cal, dem, vendas_obj, v, x, mercado, i_fim):
        self.cad, self.cal, self.dem, self.vo, self.v, self.x = cad, cal, dem, vendas_obj, v, x
        self.N = i_fim + 1
        self.datas = pd.DatetimeIndex(cal["data"])[: self.N]
        self.util = cal["dia_util"].to_numpy()
        self.mk = mercado.reindex(self.datas).ffill()
        self.px = cad.p["caixa"]
        self._somas()
        self._estoque()
        self._materiais()
        self._sga()
        self._receber()
        self._caixa()

    # ---------- utilidades ----------
    def _prox_util(self, i):
        while i < len(self.util) and not self.util[i]:
            i += 1
        return i

    def _somas(self):
        v, N = self.v, self.N
        i = v["i_dia"].to_numpy()
        def soma(col):
            return np.bincount(i, v[col].to_numpy(dtype=float), minlength=N)
        self.d = {c: soma(c) for c in ("receita_bruta", "incentivos", "impostos", "rl", "mat", "man", "log", "gar",
                                       "icms", "pis_cofins", "ipi", "cbs", "ibs", "quantidade")}
        K, S = len(self.cad.clientes), len(self.cad.produtos)
        fat = (v["rl"] + v["impostos"]).to_numpy(dtype=float)
        self.faturado_cli = np.zeros((N, K))
        np.add.at(self.faturado_cli, (i, v["k"].to_numpy()), fat)
        self.rl_cli = np.zeros((N, K))
        np.add.at(self.rl_cli, (i, v["k"].to_numpy()), v["rl"].to_numpy(dtype=float))
        self.un_sku = np.zeros((N, S))
        np.add.at(self.un_sku, (i, v["s"].to_numpy()), v["quantidade"].to_numpy(dtype=float))

    # ---------- estoque de produto acabado ----------
    def _plano(self, H):
        """Unidades que a fábrica espera vender, dia a dia, em cada regime de eventos já conhecidos."""
        cad, dem = self.cad, self.dem
        sku, S = self.vo.sku, len(cad.produtos)
        self.regime, redistribui, total = dem.regimes()
        x0, desc = dem.x0[:H], dem.desconto[:H]
        dia = x0.sum((1, 2))
        preco = np.vstack([np.repeat(sku["preco"][:1], 60, 0), sku["preco"][: H - 60]])      # preço de 60 dias atrás: já definitivo
        anos = self.cal["ano"].to_numpy()[:H]
        ac = {}
        for r in np.unique(self.regime[: self.N]):
            y = x0 * redistribui[r][None]
            y = y * (dia / np.maximum(y.sum((1, 2)), 1e-9))[:, None, None] * total[r][None] / (1 - desc)
            esp = np.zeros((H, S))
            for ano in np.unique(anos):
                m = anos == ano
                for c, idx in enumerate(self.vo.sku_cat):
                    esp[np.ix_(m, idx)] = y[m][:, c, :] @ self.vo.prob_sku[int(ano)][:, idx]
            ac[int(r)] = np.vstack([np.zeros((1, S)), np.cumsum(esp / preco, 0)])
        return ac

    def _estoque(self):
        cad, N = self.cad, self.N
        H = min(N + 110, len(self.cal))
        sku = self.vo.sku
        cat = cad.produtos["cat_idx"].to_numpy()
        S = len(cat)
        plano = self._plano(H)
        cob = np.array([c["cobertura_estoque_dias"] for c in cad.categorias])[cat]
        mes, dia = self.cal["mes"].to_numpy(), self.cal["dia"].to_numpy()
        ferias = ((mes == 12) & (dia >= 21)) | ((mes == 1) & (dia <= 4))      # férias coletivas
        produz = (self.util == 1) & ~ferias
        ac_prod = np.concatenate([[0], np.cumsum(produz)])
        j31 = np.minimum(np.arange(H) + 31, H)
        dias_prod = np.maximum(ac_prod[j31] - ac_prod[:H], 1)                 # dias de produção nos próximos 31
        ritmos = {r: (ac[j31] - ac[:H]) / dias_prod[:, None] for r, ac in plano.items()}

        def alvo(d, ac):
            fim = np.minimum(d + 1 + cob, H)
            return (ac[fim, np.arange(S)] - ac[d + 1]) * cob / np.maximum(fim - d - 1, 1)

        prod, est = np.zeros((N, S)), np.zeros((N, S))
        atual = np.rint(alvo(0, plano[int(self.regime[0])]))
        for d in range(N):
            r = int(self.regime[d])
            p = np.zeros(S)
            if produz[d]:
                ritmo = ritmos[r][d]
                p = np.clip(ritmo + (alvo(d, plano[r]) - atual) / 14, 0.25 * ritmo, 2.4 * ritmo)
                p = np.rint(p / 5) * 5
            falta = np.maximum(self.un_sku[d] - atual - p, 0)     # nunca deixa faltar produto já faturado
            p = p + falta
            atual = atual + p - self.un_sku[d]
            prod[d], est[d] = p, atual
        self.producao, self.estoque, self.produz = prod, est, produz
        self.custo_un = (sku["material"] + sku["manufatura"])[:N]
        self.estoque_valor = est * self.custo_un
        # unidades que o plano de produção pede em cada dia: base da compra de materiais
        self.producao_plano = {r: np.where(produz[:H, None], x, 0.0) for r, x in ritmos.items()}

    # ---------- matéria-prima, compras e manufatura ----------
    def _materiais(self):
        """Compra pelo plano de produção futuro: o estoque cai antes das férias coletivas e se recompõe em janeiro."""
        N, p = self.N, self.px
        pa = self.estoque_valor.sum(1)
        cogs = self.d["mat"] + self.d["man"]
        pa_ant = np.concatenate([[pa[0] * 0.985], pa[:-1]])
        incorrido = pa - pa_ant + cogs                               # custo de produção do dia, já com reavaliação
        man_inc = (self.producao * self.vo.sku["manufatura"][:N]).sum(1)
        mat_inc = incorrido - man_inc
        L = p["materia_prima_dias"]
        custo = self.vo.sku["material"]                               # o plano usa o custo de hoje, nunca o de amanhã
        acum = {r: np.vstack([np.zeros((1, u.shape[1])), np.cumsum(u, 0)]) for r, u in self.producao_plano.items()}
        mp, compra = np.zeros(N), np.zeros(N)
        saldo = float((acum[int(self.regime[0])][L] * custo[0]).sum())
        for d in range(N):
            if self.produz[d]:                                        # fábrica fechada não recebe material
                r = int(self.regime[d])
                precisa = float(((acum[r][d + 1 + L] - acum[r][d + 1]) * custo[d]).sum())
                compra[d] = max(0.0, float((self.producao_plano[r][d] * custo[d]).sum()) + (precisa - saldo) / 15)
            saldo = saldo + compra[d] - mat_inc[d]
            mp[d] = saldo
        self.pa_valor, self.mp_valor, self.compras = pa, mp, compra
        self.mat_inc, self.man_inc = mat_inc, man_inc

    # ---------- despesas administrativas ----------
    def _sga(self):
        N = self.N
        per = self.datas.to_period("M")
        self.sga_linhas = []
        total = {p: np.zeros(N) for p in self.cad.p["sga"]["pacotes"]}
        for m in per.unique():
            i = np.where(per == m)[0]
            for pacote, area, valor in sga_mensal(self.cad, m.year, m.month, m.days_in_month):
                dia = valor / m.days_in_month
                total[pacote][i] += dia
                self.sga_linhas.append((str(m), pacote, area, dia * len(i)))
        self.sga = total
        self.sga_total = sum(total.values())

    # ---------- contas a receber por cliente ----------
    def _receber(self):
        """Nota faturada vira vencimento, recebimento ou perda.

        Cliente em recuperação judicial: a parte congelada fica na carteira, com provisão, até o seguro pagar ou a baixa.
        Venda nova sai com pagamento antecipado e depois com prazo curto e limite menor.
        """
        cad, N, K = self.cad, self.N, len(self.cad.clientes)
        H = N + 420
        util = np.concatenate([self.util, np.ones(max(0, H - len(self.util)), dtype=int)])[:H]
        prox = np.arange(H)
        for i in range(H - 2, -1, -1):
            if not util[i]:
                prox[i] = prox[i + 1]
        canal = cad.clientes["canal"].to_numpy()
        nomes = cad.clientes["cliente"].tolist()
        prazo = np.repeat(cad.clientes["prazo_dias"].to_numpy()[None], N, 0)
        limite = np.repeat(cad.clientes["limite_credito_mi"].to_numpy(dtype=float)[None] * 1e6, N, 0)
        atraso1 = np.array([{"D2C": 0.004, "B2B": 0.05, "Marketplace": 0.015, "Varejo nacional": 0.03}.get(c, 0.065) for c in canal])
        atraso2 = np.array([{"D2C": 0.001, "B2B": 0.012, "Marketplace": 0.003, "Varejo nacional": 0.005}.get(c, 0.016) for c in canal])
        perda = self.px["perda_credito_normal"] * self.px["receita_sobre_faturado"]
        ini = self.datas[0]
        indice = lambda x: (pd.Timestamp(x) - ini).days
        aperto, corte, conges, a_vista = np.zeros((H, K)), np.full(K, H), np.zeros(K), np.zeros((N, K), dtype=bool)
        eventos = cad.p.get("credito_evento", [])
        for e in eventos:
            i0, i1 = indice(e["data"]), indice(e["a_vista_ate"])
            for c in e["clientes"]:
                k = nomes.index(c)
                corte[k], conges[k] = i0, e["parcela_congelada"]
                if e.get("atraso_antes_dias"):
                    aperto[max(0, i0 - e["atraso_antes_dias"]): max(0, i0), k] = e["atraso_antes_fracao"]
                if i0 < N:
                    a_vista[i0: i1 + 1, k] = True
                    prazo[i0:, k] = e["prazo_depois"]
                    limite[i0:, k] = e["limite_depois_mi"][c] * 1e6

        def carteira(f, k):
            """Leva as notas até o vencimento, o recebimento e a baixa por perda normal."""
            venc, rec, baixa = np.zeros(H), np.zeros(H), np.zeros(H)
            v = a_vista[:, k]
            np.add.at(venc, np.where(v)[0], f[v])                     # pagamento antecipado: entra no dia da nota
            np.add.at(rec, np.where(v)[0], f[v])
            g = np.where(v, 0, f)
            for w, frac in ((0.7, 0.3), (1.0, 0.4), (1.3, 0.3)):
                desl = np.rint(prazo[:, k] * w).astype(int)
                np.add.at(venc, prox[np.minimum(np.arange(N) + desl, H - 1)], g * frac)
            base = venc.copy()
            base[np.where(v)[0]] -= f[v]
            a1 = np.clip(atraso1[k] + aperto[:, k], 0, 0.6)
            a2 = np.full(H, atraso2[k])
            rec += base * (1 - a1 - a2 - perda)
            for frac, dias in ((a1, 21), (a2, 74)):
                np.add.at(rec, prox[np.minimum(np.arange(H) + dias, H - 1)], base * frac)
            np.add.at(baixa, np.minimum(np.arange(H) + 180, H - 1), base * perda)
            return venc[:N], rec[:N], baixa[:N], rec.sum() + baixa.sum()

        self.recebido_cli, self.baixa_cli = np.zeros((N, K)), np.zeros((N, K))
        self.aberto_cli, self.vencido_cli = np.zeros((N, K)), np.zeros((N, K))
        self.rj_cli, self.provisao_cli = np.zeros((N, K)), np.zeros((N, K))
        self.perda_cong, self.seguro_novo = np.zeros(N), np.zeros(N)
        self.seguro_cli = np.zeros((N, K))
        dias = np.arange(N)
        congelado = np.zeros(K)
        for k in range(K):
            f = self.faturado_cli[:, k]
            for antigo in (True, False):
                quais = dias < corte[k] if antigo else dias >= corte[k]
                if not quais.any():
                    continue
                g = np.where(quais, f, 0.0)
                venc, rec, baixa, _ = carteira(g, k)
                fica = np.where(dias >= corte[k], 1 - conges[k], 1.0) if antigo else np.ones(N)
                pago = np.cumsum(rec + baixa)
                self.aberto_cli[:, k] += (np.cumsum(g) - pago) * fica
                self.vencido_cli[:, k] += np.maximum(np.cumsum(venc) - pago, 0) * fica
                self.recebido_cli[:, k] += rec * fica
                self.baixa_cli[:, k] += baixa * fica
                if antigo and corte[k] < N:
                    congelado[k] = (np.cumsum(g) - pago)[corte[k] - 1] * conges[k]
        self.provisao_cli = np.cumsum(self.rl_cli * self.px["perda_credito_normal"] - self.baixa_cli, 0)
        for e in eventos:
            i0 = indice(e["data"])
            if not 0 <= i0 < N:
                continue
            for c in e["clientes"]:
                k = nomes.index(c)
                tot, prov = congelado[k], congelado[k] * e["parcela_provisionada"]
                saldo = np.where(dias >= i0, tot, 0.0)
                self.perda_cong[i0] += prov
                self.seguro_novo[i0] += tot - prov
                self.provisao_cli[i0:, k] += prov
                for quando, frac in e["recebimento_seguro"]:
                    j = self._prox_util(indice(quando))
                    if j < N:
                        self.seguro_cli[j, k] += (tot - prov) * frac
                        saldo[j:] -= (tot - prov) * frac
                if e.get("baixa_em") and indice(e["baixa_em"]) < N:
                    j = indice(e["baixa_em"])
                    self.baixa_cli[j, k] += saldo[j]
                    self.provisao_cli[j:, k] -= saldo[j]
                    saldo[j:] = 0.0
                self.rj_cli[:, k] += saldo
        self.seguro_rec = self.seguro_cli.sum(1)
        self.exposto_cli = self.aberto_cli                              # o que consome limite: saldo fora da recuperação judicial
        self.aberto_cli = self.aberto_cli + self.rj_cli
        self.limite_cli = limite

    # ---------- caixa, dívida, P&L e balanço ----------
    def _caixa(self):
        N, p, cad = self.N, self.px, self.cad
        H = N + 420
        util = np.concatenate([self.util, np.ones(max(0, H - len(self.util)), dtype=int)])[:H]
        prox = np.arange(H)
        for i in range(H - 2, -1, -1):
            if not util[i]:
                prox[i] = prox[i + 1]

        def agenda(valor, dias):
            out = np.zeros(H)
            np.add.at(out, prox[np.minimum(np.arange(N) + dias, H - 1)], valor)
            return out[:N]

        cred = cad.p["impostos"]["credito_compras"]
        nota_mat = self.compras * (1 + cred)
        mix = p["mix_fornecedores"]
        pg_sac = agenda(nota_mat * mix["risco_sacado"], p["prazo_risco_sacado"])
        pg_nac = agenda(nota_mat * mix["nacional"], p["prazo_fornecedor_nacional"])
        pg_imp = agenda(nota_mat * mix["importado"], p["prazo_fornecedor_importado"])
        # fábrica: folha e depreciação são fixas no ano; o resto acompanha a produção
        ano_d = self.datas.year.to_numpy()
        dias_ano = np.where(self.datas.is_leap_year, 366, 365)

        def fixo(tabela):
            ult = max(int(a) for a in tabela)
            v = [tabela.get(str(a), tabela[str(ult)] * (1 + p["crescimento_fabrica"]) ** max(a - ult, 0)) for a in ano_d]
            return np.array(v) * 1e6 / dias_ano

        man_folha, man_dep = fixo(p["folha_fabrica"]), fixo(p["depreciacao_fabrica"])
        man_serv = self.man_inc * (1 - p["folha_na_manufatura"] - p["depreciacao_na_manufatura"])
        sobra = man_folha + man_dep + man_serv - self.man_inc           # custo que a produção do dia não absorveu
        ult_dia = self.datas.is_month_end
        ini_mes = np.array([(d.replace(day=1) - self.datas[0]).days for d in self.datas])
        ac_sobra = np.concatenate([[0.0], np.cumsum(sobra)])
        ociosidade = np.where(ult_dia, ac_sobra[1:] - ac_sobra[np.maximum(ini_mes, 0)], 0.0)   # apurada no último dia do mês
        self.ociosidade, self.custo_fabrica = ociosidade, dict(folha=man_folha, depreciacao=man_dep, variavel=man_serv, absorvido=self.man_inc)
        sga_folha = self.sga[PACOTE_FOLHA]
        sga_dep = self.sga[PACOTE_SEM_CAIXA]
        sga_serv = self.sga_total - sga_folha - sga_dep
        serv = self.d["log"] + man_serv + sga_serv
        pg_serv = agenda(serv, p["prazo_servicos"])
        pg_gar = agenda(self.d["gar"], p["prazo_garantia"])

        # folha: 84% em dois pagamentos (dia 20 e 5º dia útil seguinte), 16% no 13º (30/11 e 18/12)
        folha = man_folha + sga_folha
        per = self.datas.to_period("M")
        pg_folha = np.zeros(H)
        dec13 = np.zeros(H)
        ordem = np.concatenate([self.cal["dia_util_do_mes"].to_numpy(), np.zeros(max(0, H - len(self.cal)))])[:H]
        base0 = self.datas[0]
        meses = list(per.unique())
        total_mes = {m: folha[per == m].sum() for m in meses}
        for q, m in enumerate(meses):
            ini_m = (m.to_timestamp() - base0).days
            fim_m = ini_m + m.days_in_month
            ant = total_mes[meses[q - 1]] if q else total_mes[m]
            adiant = 0.84 * 0.40 * ant                                # adiantamento do dia 20 usa a folha do mês anterior
            pg_folha[prox[max(ini_m + 19, 0)]] += adiant
            if m == meses[-1] and fim_m > N:
                continue                                              # mês aberto: o saldo só é pago depois de fechar
            j = fim_m
            while j < H - 1 and not (util[j] and ordem[j] == 5):
                j += 1
            pg_folha[j] += 0.84 * total_mes[m] - adiant
        prov13 = 0.16 * folha
        # impostos sobre vendas: metade dia 20, metade dia 25 do mês seguinte, líquidos do crédito das compras
        debito = self.d["impostos"]
        credito = self.compras * cred
        liquido = debito - credito
        pg_imp_v = np.zeros(H)
        carrega = 0.0
        for m in meses:
            i = np.where(per == m)[0]
            if m == meses[-1] and (m.to_timestamp() - base0).days + m.days_in_month > N:
                continue                                              # mês aberto: paga só depois de fechar
            tot = liquido[i].sum() + carrega
            carrega = min(tot, 0.0)
            tot = max(tot, 0.0)
            j = (m.to_timestamp() - base0).days + m.days_in_month
            pg_imp_v[prox[j + 19]] += tot / 2
            pg_imp_v[prox[j + 24]] += tot / 2

        capex = np.zeros(N)
        for m in per.unique():
            i = np.where(per == m)[0]
            ano = str(m.year)
            tot = p["capex"].get(ano, p["capex_padrao"]) * 1e6 / 12
            peso = [0.6, 0.7, 0.9, 0.9, 1.0, 1.1, 1.0, 1.1, 1.1, 1.1, 1.2, 1.3][m.month - 1]
            ju = [q for q in i if self.util[q]]
            nd = max(self.cal.loc[i[0], "dias_uteis_no_mes"], 1)
            capex[ju] = tot * peso / nd

        selic = self.mk["selic_aa"].to_numpy() / 100
        usd = self.mk["usd_brl"].to_numpy()
        dusd = np.concatenate([[0.0], usd[1:] / usd[:-1] - 1])
        ap_sac = np.cumsum(nota_mat * mix["risco_sacado"] - pg_sac)
        ap_nac = np.cumsum(nota_mat * mix["nacional"] - pg_nac)
        ap_imp = np.cumsum(nota_mat * mix["importado"] - pg_imp)
        ap_serv = np.cumsum(serv - pg_serv)

        perda_normal = p["perda_credito_normal"] * self.d["rl"]
        rec = self.recebido_cli.sum(1)
        ebit = (self.d["rl"] - self.d["mat"] - self.d["man"] - self.d["log"] - self.d["gar"]
                - self.sga_total - ociosidade - perda_normal - self.perda_cong)

        z = lambda: np.zeros(N)
        L = {k: z() for k in ("juros", "rend", "sacado", "cambio", "ir", "juros_pagos", "captacao", "amortizacao",
                              "dividendos", "ir_pago", "folha_paga", "caixa", "divida", "juros_a_pagar", "ir_saldo", "pl", "lucro")}
        i_abre = (pd.Timestamp(cad.p["motor"]["inicio_publicado"]) - base0).days - 1
        caixa, divida, jap, irs = p["caixa_abertura"] * 1e6, p["divida_abertura"] * 1e6, 0.0, 0.0
        acum13, lucro_ano, lucro_ant, ir_mes_ant = 0.0, 0.0, 180e6, 0.0
        folha_pagar = 0.0
        self.folha_saldo = z()
        ult_util_mes = {}
        for i in range(N):
            if self.util[i]:
                ult_util_mes[per[i]] = i
        for d in range(N):
            hoje = self.datas[d]
            if d == i_abre:                                           # abertura ancorada no balanço de 31/12/2023
                caixa, divida = p["caixa_abertura"] * 1e6, p["divida_abertura"] * 1e6
            u = self.util[d]
            juros = divida * (selic[d] + p["spread_divida"]) / 252 if u else 0.0
            rend = max(caixa, 0) * selic[d] * p["rendimento_caixa"] / 252 if u else 0.0
            sac = ap_sac[d] * selic[d] * p["encargo_risco_sacado"] / 252 if u else 0.0
            cambio = -ap_imp[d] * dusd[d] * p["exposicao_cambial_liquida"]
            lair = ebit[d] - juros + rend - sac + cambio
            ir = p["aliquota_ir_efetiva"] * lair
            lucro = lair - ir
            jap += juros
            irs += ir
            acum13 += prov13[d]
            pf = pg_folha[d]
            if hoje.month == 11 and d == ult_util_mes.get(per[d], -1) and self._mes_fechou(d, per):
                pf += acum13 * 0.55
                acum13 -= acum13 * 0.55
            if hoje.month == 12 and hoje.day >= 18 and u and not any(self.util[d - q] and self.datas[d - q].day >= 18 for q in range(1, 6) if d - q >= 0):
                pf += acum13
                acum13 = 0.0
            entra = rec[d] + self.seguro_rec[d] + rend
            sai = pg_sac[d] + pg_nac[d] + pg_imp[d] + pg_serv[d] + pf + pg_imp_v[d] + pg_gar[d] + capex[d] + sac - cambio
            jp = irp = cap = amo = div = 0.0
            fim_mes = d == ult_util_mes.get(per[d], -1) and self._mes_fechou(d, per)
            if fim_mes:
                jp, jap = jap, 0.0
                irp = max(min(ir_mes_ant, irs), 0.0)
                irs -= irp
                if hoje.month == 4 and lucro_ant > 0:
                    div = p["payout"] * lucro_ant
            caixa += entra - sai - jp - irp - div
            if u and caixa < p["caixa_minimo"] * 1e6:                    # abaixo do mínimo: capta no mesmo dia
                cap = np.ceil((p["caixa_alvo"] * 1e6 - caixa) / 10e6) * 10e6
            elif fim_mes and caixa > p["caixa_teto"] * 1e6 and divida > p["divida_piso"] * 1e6:
                amo = np.floor(min(caixa - p["caixa_teto"] * 1e6, divida - p["divida_piso"] * 1e6) / 10e6) * 10e6
            caixa += cap - amo
            divida += cap - amo
            lucro_ano += lucro
            if d + 1 == N or self.datas[d + 1].month != hoje.month if d + 1 < N else True:
                ir_mes_ant = max(irs, 0.0)
            if d + 1 < N and self.datas[d + 1].year != hoje.year:
                lucro_ant, lucro_ano = lucro_ano, 0.0
            folha_pagar += folha[d] - pf
            self.folha_saldo[d] = folha_pagar
            for k, val in dict(juros=juros, rend=rend, sacado=sac, cambio=cambio, ir=ir, juros_pagos=jp, captacao=cap,
                               amortizacao=amo, dividendos=div, ir_pago=irp, folha_paga=pf, caixa=caixa, divida=divida,
                               juros_a_pagar=jap, ir_saldo=irs, lucro=lucro).items():
                L[k][d] = val
        self.L = L
        self.ebit = ebit
        self.perda_normal = perda_normal
        dep = man_dep + sga_dep
        self.dep, self.capex = dep, capex
        imob = p["imobilizado_abertura"] * 1e6 + np.cumsum(capex - dep)
        imob += p["imobilizado_abertura"] * 1e6 - imob[i_abre]
        gar = np.cumsum(self.d["gar"] - pg_gar)
        imp = np.cumsum(liquido - pg_imp_v[:N])
        outros = np.full(N, p["outros_ativos_liquidos"] * 1e6)
        self.bal = {
            "Caixa e aplicações": L["caixa"],
            "Contas a receber de clientes": self.aberto_cli.sum(1),
            "Provisão para perda de crédito": -self.provisao_cli.sum(1),
            "Estoque de produto acabado": self.pa_valor,
            "Estoque de matéria-prima": self.mp_valor,
            "Custos de fábrica a apropriar": np.cumsum(sobra - ociosidade),
            "IR e CSLL diferidos": np.maximum(-L["ir_saldo"], 0),
            "Outros ativos líquidos": outros,
            "Imobilizado": imob,
            "Fornecedores: risco sacado": ap_sac,
            "Fornecedores: nacionais e importados": ap_nac + ap_imp,
            "Fornecedores: serviços e logística": ap_serv,
            "Folha e encargos a pagar": self.folha_saldo,
            "Impostos sobre vendas a pagar": imp,
            "Provisão de garantia": gar,
            "Juros a pagar": L["juros_a_pagar"],
            "IR e CSLL a pagar": np.maximum(L["ir_saldo"], 0),
            "Empréstimos": L["divida"],
        }
        corte = list(self.bal).index("Fornecedores: risco sacado")
        ativos, passivos = list(self.bal)[:corte], list(self.bal)[corte:]
        self.ativos, self.passivos = ativos, passivos
        at = sum(self.bal[k] for k in ativos)
        pa = sum(self.bal[k] for k in passivos)
        pl_calc = at - pa                                            # patrimônio pelo balanço
        pl = np.zeros(N)
        pl[i_abre] = pl_calc[i_abre]
        for d in range(i_abre + 1, N):
            pl[d] = pl[d - 1] + L["lucro"][d] - L["dividendos"][d]   # patrimônio pelo resultado
        self.pl, self.pl_calc, self.i_abre = pl, pl_calc, i_abre
        self.pg = dict(sacado=pg_sac, nacional=pg_nac, importado=pg_imp, servicos=pg_serv, garantia=pg_gar,
                       impostos=pg_imp_v[:N], folha=L["folha_paga"], capex=capex, recebido=rec, seguro=self.seguro_rec)
        self.fornecedores = {
            "Risco sacado": (nota_mat * mix["risco_sacado"], pg_sac, ap_sac, p["prazo_risco_sacado"]),
            "Materiais nacionais": (nota_mat * mix["nacional"], pg_nac, ap_nac, p["prazo_fornecedor_nacional"]),
            "Materiais importados": (nota_mat * mix["importado"], pg_imp, ap_imp, p["prazo_fornecedor_importado"]),
            "Serviços e logística": (serv, pg_serv, ap_serv, p["prazo_servicos"])}

    def _mes_fechou(self, d, per):
        """Verdadeiro se o último dia útil visto é mesmo o último do mês (evita pagar no meio do mês corrente)."""
        i = d + 1
        while i < len(self.cal) and self.cal["ano_mes"].iat[i] == self.cal["ano_mes"].iat[d]:
            if self.util[i]:
                return False
            i += 1
        return True
