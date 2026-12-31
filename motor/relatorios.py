"""Relatórios diário, semanal e mensal, cada um com a ata da reunião que ele alimenta."""
import numpy as np
import pandas as pd

from .calendario import MESES
from .pagina import Pagina, brl, mi, num, pct, pp

def _dm(d):
    return f"{d:%d/%m/%Y}"


def _do(nome):
    return ("do " if nome.startswith("Grupo") else "de ") + nome


class Relatorios:
    def __init__(self, base, validacoes):
        self.b, self.val = base, validacoes
        t = base.t
        self.t = t
        self.selo = base.cad.p["empresa"]["selo"]
        self.empresa = base.cad.p["empresa"]["nome"]
        self.r = t["fato_resumo_diario"]
        p, c, u = t["dim_produto"].set_index("produto_id"), t["dim_cliente"].set_index("cliente_id"), t["dim_uf"].set_index("uf")
        v = t["fato_vendas"][["data", "produto_id", "cliente_id", "uf", "quantidade", "receita_liquida", "dcm"]].copy()
        v["sku"] = p["sku"].reindex(v["produto_id"]).to_numpy()
        v["descricao"] = p["descricao"].reindex(v["produto_id"]).to_numpy()
        v["marca"] = p["marca"].reindex(v["produto_id"]).to_numpy()
        v["cliente"] = c["cliente"].reindex(v["cliente_id"]).to_numpy()
        v["regiao"] = u["regiao"].reindex(v["uf"]).to_numpy()
        v["ano_mes"] = v["data"].dt.strftime("%Y-%m")
        self.v = v
        self.kpi = t["fato_kpi_diario"].set_index(["data", "kpi_id"])
        self.ag = {a["id"]: a["nome"] for a in base.agentes}
        self.cal = t["dim_calendario"].set_index("data")
        self.contas = t["dim_conta"].set_index("conta_id")
        self.reunioes = []
        x = validacoes
        self.txt_val = f"{(x['status'] == 'aprovado').sum()} de {len(x)} regras aprovadas"
        self.hoje = pd.Timestamp(base.fim) + pd.Timedelta(days=1)
        self.util = base.cal.set_index("data")["dia_util"]
        # orçado por cliente dentro do mês: segue o ritmo diário do canal
        o = self.r[self.r["cenario"] == "Orçado"].pivot_table(index="data", columns="canal", values="receita_liquida", aggfunc="sum").fillna(0)
        self.peso_dia = o / o.groupby(o.index.strftime("%Y-%m")).transform("sum")
        k = t["dim_cliente"]
        varios = k["grupo_economico"].map(k["grupo_economico"].value_counts()) > 1
        proprio = k["grupo_economico"].isin(["Venda própria", "Diversos"])
        self.rotulo = pd.Series(np.where(varios & ~proprio, k["grupo_economico"], k["cliente"]), index=k["cliente_id"])
        self.externo = pd.Series(~proprio.to_numpy(), index=k["cliente_id"])
        self.canal_cli = k.set_index("cliente_id")["canal"]
        self.orc_cli = t["fato_orcamento_cliente_mensal"].pivot_table(index="ano_mes", columns="cliente_id", values="receita_liquida", aggfunc="sum").fillna(0)

    # ---------- apoio ----------
    def _k(self, d, cod):
        try:
            x = self.kpi.loc[(pd.Timestamp(d), cod)]
            return x["valor"], x["meta"], x["farol"]
        except KeyError:
            return np.nan, np.nan, "informativo"

    def _util(self, d, n):
        """n-ésimo dia útil depois de d."""
        x = pd.Timestamp(d)
        while n:
            x += pd.Timedelta(days=1)
            n -= int(self.util.loc[x])
        return x

    def _semana_ano_antes(self, sem):
        """Mesma semana ISO do ano anterior (a semana 53 compara com a 52)."""
        c = self.b.cal
        for n in (int(sem[6:]), int(sem[6:]) - 1):
            i = c[c["semana_iso"] == f"{int(sem[:4]) - 1}-S{n:02d}"]["data"]
            if len(i):
                return i.min(), i.max()

    def _desvio_cliente(self, ini, fim):
        """Receita real menos orçada por cliente ou grupo, no período."""
        ini, fim = pd.Timestamp(ini), pd.Timestamp(fim)
        o = 0
        w = self.peso_dia.loc[ini:fim]
        for am, g in w.groupby(w.index.strftime("%Y-%m")):
            o = o + self.orc_cli.loc[am] * g.sum().reindex(self.canal_cli.reindex(self.orc_cli.columns)).to_numpy()
        v = self.v[(self.v["data"] >= ini) & (self.v["data"] <= fim)].groupby("cliente_id")["receita_liquida"].sum()
        x = pd.DataFrame({"real": v, "orcado": o}).fillna(0)
        x = x.groupby(self.rotulo.reindex(x.index).to_numpy()).sum()
        x["dif"] = x["real"] - x["orcado"]
        return x.sort_values("dif")

    def _formacao(self, d):
        """Quanto o custo de materiais ainda vai andar, ponderado pelo gasto de cada categoria. Devolve a variação e o gasto mensal."""
        d = pd.Timestamp(d)
        ci = self.t["fato_custo_indice_diario"]
        ci = ci[ci["data"] == d].set_index("categoria")
        r = self.r[(self.r["cenario"] == "Real") & (self.r["data"] > d - pd.Timedelta(days=90)) & (self.r["data"] <= d)].groupby("categoria")["custo_materiais"].sum()
        x = ci["indice_materiais_em_formacao"] / ci["indice_materiais"] - 1
        return float((x * r).sum() / r.sum()), float(r.sum() / 3)

    def _item_campanha(self, ini, fim, prazo):
        """Campanha forte no período entra na pauta: quanto custou de margem."""
        ini, fim = pd.Timestamp(ini), pd.Timestamp(fim)
        ativas = [c for c in self.b.dem.campanhas if c[1] <= fim and c[2] >= ini and c[3].get("D2C", 0) >= 0.025]
        if not ativas:
            return []
        nome, a, z, desc = max(ativas, key=lambda c: c[3]["D2C"])
        r = self.r[(self.r["cenario"] == "Real") & (self.r["canal"] == "D2C")]
        dcm = lambda x: x["dcm"].sum() / x["receita_liquida"].sum() if len(x) else np.nan
        agora = dcm(r[(r["data"] >= max(a, ini)) & (r["data"] <= min(z, fim))])
        antes = dcm(r[(r["data"] >= a - pd.Timedelta(days=60)) & (r["data"] < a - pd.Timedelta(days=30))])
        txt = f"{nome}: desconto de até {pct(desc['D2C'], 0 if round(desc['D2C'] * 100, 6) % 1 == 0 else 1)} na venda direta. DCM do canal em {pct(agora)}"
        txt += f", contra {pct(antes)} antes da campanha." if antes == antes else "."
        return [("Campanha", txt, "Manter o desconto só nos itens da campanha e voltar ao preço normal no dia seguinte.", "A08", prazo)]

    def _credito(self, d, prazo):
        """Situação da carteira, com a recuperação judicial na frente quando existe."""
        d = pd.Timestamp(d)
        cr = self.t["fato_contas_receber_diario"]
        x = cr[cr["data"] == d].set_index("cliente_id")
        tot, venc, rj = x["saldo_a_receber"].sum(), x["vencido"].sum(), x["em_recuperacao_judicial"].sum()
        y = x[self.externo.reindex(x.index).to_numpy()].sort_values("vencido", ascending=False).iloc[0]
        maior = self.t["dim_cliente"].set_index("cliente_id")["cliente"][y.name]
        if rj > 1e6:
            dentro = x[x["em_recuperacao_judicial"] > 0]
            nome = self.rotulo[dentro["em_recuperacao_judicial"].idxmax()]
            e = [e for e in self.b.cad.p["credito_evento"] if pd.Timestamp(e["data"]) <= d][-1]
            txt = (f"{nome} em recuperação judicial: {brl(rj)} parados na carteira, com provisão de {brl(dentro['provisao_perda'].sum())}. "
                   f"Os demais vencidos somam {pct(venc / tot)}.")
            if d <= pd.Timestamp(e["a_vista_ate"]):
                dec = f"Embarcar para {nome} só com pagamento antecipado até {_dm(pd.Timestamp(e['a_vista_ate']))}."
            else:
                dec = f"{nome}: prazo de {e['prazo_depois']} dias e limite de {brl(sum(e['limite_depois_mi'].values()) * 1e6, 0)}. Nada acima disso sem garantia."
            return ("Crédito", txt, dec, "A04", prazo)
        p = venc / tot
        return ("Crédito", f"Vencidos em {pct(p)} da carteira. Maior vencido: {maior}, {brl(y['vencido'])}.",
                f"Cobrar {maior} e rever o limite." if p > 0.03 else "Manter a régua normal de cobrança.", "A04", prazo)

    def _validou(self, quando):
        atras = pd.Timestamp(quando).normalize() < self.hoje
        return f"Período conferido na carga inicial de {_dm(self.hoje)}: {self.txt_val}." if atras else f"{self.txt_val}."

    def _corte(self, ini, fim, eixo, cenario="Real"):
        r = self.r
        m = (r["data"] >= pd.Timestamp(ini)) & (r["data"] <= pd.Timestamp(fim)) & (r["cenario"] == cenario)
        return r[m].groupby(eixo)[["receita_liquida", "dcm", "quantidade"]].sum()

    def _ano_antes(self, d):
        d = pd.Timestamp(d)
        return d.replace(year=d.year - 1, day=28) if (d.month, d.day) == (2, 29) else d.replace(year=d.year - 1)

    def _quadro(self, pag, ini, fim, eixo, titulo_col, dia=None, ordem=None, antes=None):
        real, orc = self._corte(ini, fim, eixo), self._corte(ini, fim, eixo, "Orçado")
        a0, a1 = antes or (self._ano_antes(ini), self._ano_antes(fim))
        ant = self._corte(a0, a1, eixo) if pd.Timestamp(a0).date() >= self.b.ini_pub else None
        idx = ordem or list(real["receita_liquida"].sort_values(ascending=False).index)
        d = self._corte(dia, dia, eixo) if dia is not None else None
        linhas = []
        for k in idx + ["Total"]:
            f = lambda x, c: (x[c].sum() if k == "Total" else x[c].get(k, 0)) if x is not None else np.nan
            rl, ro, dc, do = f(real, "receita_liquida"), f(orc, "receita_liquida"), f(real, "dcm"), f(orc, "dcm")
            l = [k]
            if d is not None:
                l.append(mi(f(d, "receita_liquida")))
            l += [mi(rl), pct(dc / rl) if rl else "·", pct(rl / ro - 1, 1, True) if ro else "·"]
            if ant is not None:
                ra = f(ant, "receita_liquida")
                l.append(pct(rl / ra - 1, 1, True) if ra else "·")
            l.append(pp(dc / rl - do / ro) if rl and ro else "·")
            linhas.append(l)
        col = [titulo_col] + (["Dia"] if d is not None else []) + ["Receita" if d is None else "Mês", "DCM", "Contra orçado"] + ([("Mesma semana do ano ant." if antes else "Contra ano ant.")] if ant is not None else []) + ["DCM contra orçado"]
        pag.tabela(col, linhas, fortes=[len(linhas) - 1], nota="Receita líquida em R$ milhões.")
        return real, orc

    def _pior(self, ini, fim):
        """Onde está o maior buraco de receita: categoria e canal."""
        a = self._corte(ini, fim, ["categoria", "canal"])["receita_liquida"]
        o = self._corte(ini, fim, ["categoria", "canal"], "Orçado")["receita_liquida"]
        x = a.sub(o, fill_value=0).sort_values()
        return x.index[0], x.iloc[0], x.index[-1], x.iloc[-1]

    def _ata(self, pag, ata_id, tipo, quando, itens, participantes):
        pag.secao(f"Ata da reunião ({tipo.lower()})")
        atras = pd.Timestamp(quando).normalize() < self.hoje
        origem = "Ata retroativa, gerada na carga inicial da base" if atras else "Ata gerada pela rotina"
        pag.nota(f"{_dm(quando)} às 9h47 · Participantes: {participantes}. {origem} a partir dos números do período.")
        pag.ata([(i[0], i[1], i[2], self.ag[i[3]], _dm(i[4])) for i in itens])
        for n, i in enumerate(itens, 1):
            self.reunioes.append({"ata_id": ata_id, "data_reuniao": pd.Timestamp(quando).normalize(), "tipo": tipo, "item": n, "tema": i[0], "constatacao": i[1],
                                  "decisao": i[2], "responsavel_id": i[3], "prazo": pd.Timestamp(i[4]).normalize(), "origem": "carga inicial" if atras else "rotina"})

    def _fatos(self, ini, fim):
        """Eventos do cadastro que começam no período, sem repetir a mesma história para cada bandeira."""
        e = self.t["dim_evento"]
        e = e[(e["inicio"] >= pd.Timestamp(ini)) & (e["inicio"] <= pd.Timestamp(fim))].sort_values("inicio").drop_duplicates("descricao")
        return [(f"{x.inicio:%d/%m}", f"{x.descricao}" + (f" ({x.chave})" if x.escopo in ("cliente", "uf", "categoria") else "") + ". Fonte: " + x.fonte + ".") for x in e.itertuples()]

    def _rodape(self):
        return f"{self.empresa} · {self.selo} Validação da base: {self.txt_val} na rodada de {_dm(self.hoje)}."

    # ---------- diário ----------
    def diario(self, dia):
        d = pd.Timestamp(dia)
        ini = d.replace(day=1)
        k = lambda c: self._k(d, c)
        rl, meta, _ = k("K01")
        mes, _, f2 = k("K02")
        proj, pmeta, f5 = k("K05")
        dcm, dmeta, f4 = k("K04")
        cx, _, f7 = k("K07")
        dolar = self.t["fato_mercado_diario"].set_index("data").loc[d, "dolar"]
        fx, _, f12 = k("K12")
        info = self.cal.loc[d]
        ev = f" · {info['evento_varejo']}" if info["evento_varejo"] else ""
        pag = Pagina(f"Flash diário de {_dm(d)}", f"{self.empresa} · {info['nome_dia']}{ev}{' · feriado: ' + info['feriado'] if info['feriado'] else ''}", self.selo)
        mtd = self._corte(ini, d, "marca")["receita_liquida"].sum()
        acima = lambda x: f"{pct(abs(x))} {'acima' if x >= 0 else 'abaixo'}"
        pag.frase(f"{brl(rl)} de receita líquida no dia, {acima(rl / meta - 1)} do orçado. O mês soma {brl(mtd)}, {acima(mes)} do orçado até aqui, "
                  f"e deve fechar perto de {brl(proj)}.")
        pag.cartoes([
            ("Receita do dia", brl(rl), f"orçado {brl(meta)}", None),
            ("Mês contra orçado", pct(mes, 1, True), f"{brl(mtd)} no mês", f2),
            ("Projeção do mês", brl(proj), f"orçado {brl(pmeta)}", f5),
            ("DCM do mês", pct(dcm), f"orçado {pct(dmeta)}", f4),
            ("Caixa", brl(cx), "mínimo de R$ 950 mi", f7),
            ("Dólar", "R$ " + num(dolar, 2), f"{pct(fx, 1, True)} contra o orçado", f12)])
        antes = d - pd.Timedelta(days=1)
        while not self.util.loc[antes + pd.Timedelta(days=1)]:           # o que aconteceu desde a última reunião
            antes -= pd.Timedelta(days=1)
        fatos = self._fatos(antes + pd.Timedelta(days=1), d)
        if fatos:
            pag.secao("Fatos")
            pag.lista(fatos)
        r = self.r[(self.r["data"] >= ini) & (self.r["data"] <= ini + pd.offsets.MonthEnd(0))]
        g = r.groupby(["data", "cenario"])["receita_liquida"].sum().unstack().reindex(pd.date_range(ini, ini + pd.offsets.MonthEnd(0)))
        real = (g["Real"].cumsum() / 1e6).where(g.index <= d) if "Real" in g else pd.Series(index=g.index, dtype=float)
        orc = g["Orçado"].fillna(0).cumsum() / 1e6
        pag.secao("Receita acumulada do mês")
        pag.linhas("R$ milhões, acumulado dia a dia", [f"{x:%d/%m}" for x in g.index],
                   [("Real", [None if pd.isna(x) else float(x) for x in real], "real"), ("Orçado", [float(x) for x in orc], "apoio")], lambda x: num(x))
        pag.secao("Por categoria")
        self._quadro(pag, ini, d, "categoria", "Categoria", dia=d)
        pag.secao("Por marca")
        self._quadro(pag, ini, d, "marca", "Marca", dia=d)
        pag.secao("Por canal")
        self._quadro(pag, ini, d, "canal", "Canal", dia=d)
        m = self.v[(self.v["data"] >= ini) & (self.v["data"] <= d)]
        pag.secao("Produtos e regiões do mês")
        g = m.groupby(["sku", "descricao"])[["receita_liquida", "dcm", "quantidade"]].sum().sort_values("receita_liquida", ascending=False).head(8)
        pag.tabela(["Produto", "Receita", "Unidades", "DCM"], [[f"{a} · {b}", mi(x.receita_liquida), num(x.quantidade), pct(x.dcm / x.receita_liquida)] for (a, b), x in g.iterrows()],
                   nota="Os 8 maiores do mês. Receita líquida em R$ milhões.")
        g = m.groupby("regiao")[["receita_liquida", "dcm"]].sum().sort_values("receita_liquida", ascending=False)
        pag.tabela(["Região", "Receita", "Parte", "DCM"], [[a, mi(x.receita_liquida), pct(x.receita_liquida / g.receita_liquida.sum()), pct(x.dcm / x.receita_liquida)] for a, x in g.iterrows()])
        pag.secao("Painel de indicadores")
        self._painel(pag, d)
        quando = self._util(d, 1)
        if quando == self._proximo(d):
            self._ata(pag, f"D{d:%Y%m%d}", "Diária", quando, self._itens_diarios(d, antes + pd.Timedelta(days=1), ini, mes, dcm, dmeta, proj, pmeta), "FP&A, Finanças Comerciais, Suprimentos, Tesouraria, Custos Industriais, Dados e BI")
        else:
            pag.secao("Reunião")
            pag.nota(f"Amanhã não é dia útil. Este dia entra na pauta de {_dm(quando)}.")
        return pag

    def _proximo(self, d):
        return pd.Timestamp(d) + pd.Timedelta(days=1)

    def _painel(self, pag, d):
        lin = []
        for cod in ["K02", "K03", "K04", "K06", "K07", "K08", "K09", "K10", "K19", "K20", "K11", "K12", "K13", "K14", "K15", "K17"]:
            try:
                x = self.kpi.loc[(pd.Timestamp(d), cod)]
            except KeyError:
                continue
            f = {"%": lambda z: pct(z), "R$": lambda z: brl(z), "dias": lambda z: num(z, 1) + " dias", "itens": lambda z: num(z)}[x["unidade"]]
            lin.append((x["indicador"], f(x["valor"]), f(x["meta"]), x["farol"], self.ag[x["agente_id"]]))
        pag.indicadores(lin)

    def _itens_diarios(self, d, desde, ini, mes, dcm, dmeta, proj, pmeta):
        out = []
        (pc, pn), pv, (mc, mn), mv = self._pior(ini, d)
        p1, p3 = self._util(d, 2), self._util(d, 4)
        faltam = int(self.b.cal.set_index("data").loc[d, "dias_uteis_restantes"])
        if mes < -0.02:
            acao = (f"Levar ação comercial de {pc} para {pn} com efeito ainda no mês." if faltam > 3
                    else f"Levar a causa para o fechamento e ajustar o plano de {MESES[d.month % 12]}.")
            x = self._desvio_cliente(ini, d)
            out.append(("Receita", f"Mês {pct(abs(mes))} abaixo do orçado. O maior buraco é {pc} em {pn}: {brl(abs(pv))}. Por cliente, {x.index[0]} é o que mais falta: {brl(abs(x['dif'].iloc[0]))}.", acao, "A08", p1))
        else:
            out.append(("Receita", f"Mês em {pct(mes, 1, True)} contra o orçado. Maior ajuda: {mc} em {mn}, {brl(mv, sinal=True)}.",
                        "Manter o plano e proteger o abastecimento dos produtos que puxam o resultado.", "A08", p1))
        dif = dcm - dmeta
        if dif < -0.005:
            real, orc = self._corte(ini, d, "categoria"), self._corte(ini, d, "categoria", "Orçado")
            x = (real["dcm"] / real["receita_liquida"] - orc["dcm"] / orc["receita_liquida"]).sort_values()
            out.append(("Margem", f"DCM de {pct(dcm)}, {pct(abs(dif), 1).replace('%', ' p.p.')} abaixo do orçado. {x.index[0]} é a categoria que mais perde.",
                        f"Abrir a ponte de {x.index[0]} em preço, câmbio e commodities.", "A03", p1))
        else:
            out.append(("Margem", f"DCM de {pct(dcm)} contra {pct(dmeta)} no orçado.", "Sem ação extra hoje.", "A03", p1))
        out += self._item_campanha(desde, d, p1)
        fx, _, f = self._k(d, "K12")
        cresce, _ = self._formacao(d)
        out.append(("Custo", f"Dólar {pct(fx, 1, True)} contra o orçado. O mercado dos últimos 30 dias leva o custo de materiais a {pct(cresce, 1, True)} em 60 a 90 dias.",
                    "Atualizar a projeção de custo e avisar a mesa de preços." if abs(cresce) > 0.015 else "Seguir monitorando.", "A05", p3))
        out.append(self._credito(d, p1))
        cob, _, fc = self._k(d, "K14")
        rup, _, _ = self._k(d, "K15")
        out.append(("Estoque", f"Cobertura de {num(cob, 1)} dias e {'nenhum produto' if rup == 0 else '1 produto' if rup == 1 else num(rup) + ' produtos'} sem estoque.",
                    "Repriorizar a produção dos itens zerados." if rup > 0 else "Seguir o plano de produção.", "A07", p3))
        out.append(("Base de dados", f"Dia carregado. {self._validou(self._util(d, 1))}", "Publicar a base do dia." if (self.val["status"] != "reprovado").all() else "Segurar a publicação até corrigir.", "A09", self._proximo(d)))
        return out

    # ---------- semanal ----------
    def semanal(self, domingo):
        f = pd.Timestamp(domingo)
        i = f - pd.Timedelta(days=6)
        sem = self.cal.loc[f, "semana_iso"]
        real, orc = self._corte(i, f, "categoria"), self._corte(i, f, "categoria", "Orçado")
        ant = self._corte(i - pd.Timedelta(days=7), f - pd.Timedelta(days=7), "categoria")
        rl, ro, ra = real["receita_liquida"].sum(), orc["receita_liquida"].sum(), ant["receita_liquida"].sum()
        dc = real["dcm"].sum() / rl
        pag = Pagina(f"Performance da semana {int(sem[6:])} de {sem[:4]}", f"{self.empresa} · {_dm(i)} a {_dm(f)}", self.selo)
        x = rl / ro - 1
        pag.frase(f"A semana fechou com {brl(rl)} de receita líquida, {pct(abs(x))} {'acima' if x >= 0 else 'abaixo'} do orçado e {pct(rl / ra - 1, 1, True)} contra a semana anterior. DCM de {pct(dc)}.")
        kx = lambda c: self._k(f, c)
        cr = self.t["fato_contas_receber_diario"]
        em_rj = cr[cr["data"] == f]["em_recuperacao_judicial"].sum()
        pag.cartoes([("Receita da semana", brl(rl), f"orçado {brl(ro)}", None), ("DCM da semana", pct(dc), f"orçado {pct(orc['dcm'].sum() / ro)}", None),
                     ("Caixa no domingo", brl(kx("K07")[0]), f"dívida líquida {brl(kx('K08')[0])}", kx("K07")[2]),
                     ("Vencidos", pct(kx("K09")[0]), f"da carteira, com {brl(em_rj)} em recuperação judicial" if em_rj > 1e6 else "da carteira de clientes", kx("K09")[2])])
        pag.secao("Receita semanal")
        r = self.r[(self.r["data"] > f - pd.Timedelta(days=7 * 26)) & (self.r["data"] <= f)]
        g = r.assign(s=(r["data"] - pd.to_timedelta(r["data"].dt.weekday, unit="D"))).groupby(["s", "cenario"])["receita_liquida"].sum().unstack() / 1e6
        pag.linhas("R$ milhões por semana, últimas 26 semanas", [f"{z:%d/%m}" for z in g.index], [("Real", g["Real"].astype(float).tolist(), "real"), ("Orçado", g["Orçado"].astype(float).tolist(), "apoio")], lambda z: num(z))
        fatos = self._fatos(i, f)
        if fatos:
            pag.secao("Fatos da semana")
            pag.lista(fatos)
        volta = self._semana_ano_antes(sem)
        pag.secao("Por categoria")
        self._quadro(pag, i, f, "categoria", "Categoria", antes=volta)
        pag.secao("Por canal")
        self._quadro(pag, i, f, "canal", "Canal", antes=volta)
        pag.secao("Clientes que mais mexeram no resultado")
        dc_ = self._desvio_cliente(i, f)
        lados = pd.concat([dc_.head(4), dc_.tail(3).iloc[::-1]])
        pag.tabela(["Cliente", "Receita", "Orçado", "Diferença"], [[a, mi(z.real), mi(z.orcado), mi(z.dif, 1, True)] for a, z in lados.iterrows()], nota="R$ milhões. Orçado do mês repartido pelo ritmo diário do canal.")
        pag.secao("Venda do varejo ao consumidor e estoque no canal")
        so = self.t["fato_sellout_semanal"]
        s = so[so["semana_iso"] == sem].groupby("categoria")[["venda_ao_varejo_un", "venda_ao_consumidor_un", "estoque_no_canal_un"]].sum()
        s4 = so[(so["semana_inicio"] > i - pd.Timedelta(days=22)) & (so["semana_inicio"] <= i)].groupby("categoria")["venda_ao_consumidor_un"].sum() / 4
        pag.tabela(["Categoria", "Fábrica ao varejo", "Varejo ao consumidor", "Estoque no canal", "Semanas"], [[c, num(z.venda_ao_varejo_un), num(z.venda_ao_consumidor_un), num(z.estoque_no_canal_un), num(z.estoque_no_canal_un / s4[c], 1)] for c, z in s.iterrows()],
                   nota="Unidades. Varejo nacional, regional e marketplaces. Venda ao consumidor estimada.")
        sem_canal = s["estoque_no_canal_un"].sum() / s4.sum()
        pag.secao("Mapa de crédito")
        cr = self.t["fato_contas_receber_diario"]
        z = cr[cr["data"] == f].merge(self.t["dim_cliente"][["cliente_id", "cliente"]], on="cliente_id").sort_values("saldo_a_receber", ascending=False).head(10)
        pag.tabela(["Cliente", "A receber", "Vencido", "Em recup. judicial", "Provisão", "Limite", "Uso do limite"],
                   [[a.cliente, mi(a.saldo_a_receber), mi(a.vencido), mi(a.em_recuperacao_judicial) if a.em_recuperacao_judicial else "·", mi(a.provisao_perda), mi(a.limite_credito, 0), pct(a.uso_do_limite, 0)] for a in z.itertuples()],
                   nota="R$ milhões. Os 10 maiores saldos. O que está em recuperação judicial não consome o limite novo.")
        pag.secao("Fornecedores e risco sacado")
        fo = self.t["fato_fornecedores_diario"]
        g = fo[(fo["data"] >= i) & (fo["data"] <= f)].groupby("tipo_fornecedor").agg(c=("compras_no_dia", "sum"), p=("pago_no_dia", "sum"), s=("saldo_a_pagar", "last"), z=("prazo_dias", "last")).sort_values("s", ascending=False)
        pag.tabela(["Tipo", "Compras", "Pago", "Saldo a pagar", "Prazo (dias)"], [[a, mi(x_.c), mi(x_.p), mi(x_.s), num(x_.z)] for a, x_ in g.iterrows()] + [["Total", mi(g.c.sum()), mi(g.p.sum()), mi(g.s.sum()), "·"]],
                   fortes=[len(g)], nota="R$ milhões. Compras com o imposto da nota.")
        pag.secao("Radar de custo")
        ci = self.t["fato_custo_indice_diario"]
        ci = ci[ci["data"] == f].set_index("categoria")
        lin = [[c, num(a.indice_materiais, 1), pct(a.indice_materiais / a.indice_materiais_orcado - 1, 1, True), pct(a.indice_materiais_em_formacao / a.indice_materiais - 1, 1, True)] for c, a in ci.iterrows()]
        pag.tabela(["Categoria", "Índice de materiais", "Contra orçado", "Em formação (60 a 90 dias)"], lin, nota="Índice 100 em 30/12/2026. Em formação é o efeito do mercado dos últimos 30 dias, que ainda vai chegar ao custo.")
        cresce, mensal = self._formacao(f)
        pag.secao("Estoque da fábrica")
        e = self.t["fato_estoque_diario"]
        e = e[(e["data"] == f)].merge(self.t["dim_produto"][["produto_id", "categoria", "sku"]], on="produto_id")
        v28 = self.t["fato_estoque_diario"]
        v28 = v28[(v28["data"] > f - pd.Timedelta(days=28)) & (v28["data"] <= f)].merge(self.t["dim_produto"][["produto_id", "categoria"]], on="produto_id").groupby("categoria")["venda_un"].sum() / 28
        g = e.groupby("categoria").agg(un=("estoque_final_un", "sum"), valor=("valor_estoque", "sum"), zero=("estoque_final_un", lambda q: int((q <= 0).sum())))
        pag.tabela(["Categoria", "Unidades", "Valor", "Cobertura (dias)", "Sem estoque"], [[c, num(a.un), mi(a.valor), num(a.un / v28[c], 0), num(a.zero)] for c, a in g.iterrows()], nota="Valor em R$ milhões.")
        pag.secao("Painel de indicadores")
        self._painel(pag, f)
        (pc, pn), pv, (mc, mn), mv = self._pior(i, f)
        q = self._util(f, 1)
        itens = [
            ("Receita", f"{pct(x, 1, True)} contra o orçado. Pior ponto: {pc} em {pn}, {brl(pv, sinal=True)}. Melhor: {mc} em {mn}, {brl(mv, sinal=True)}. "
                        f"Por cliente: {dc_.index[0]} {brl(dc_['dif'].iloc[0], sinal=True)} e {dc_.index[-1]} {brl(dc_['dif'].iloc[-1], sinal=True)}.",
             f"Plano de recuperação para {pn} em {pc}." if x < -0.02 else f"Repetir em outros canais o que funcionou em {mn}.", "A08", self._util(f, 5)),
            ("Estoque no canal", f"O varejo tem {num(sem_canal, 1)} semanas de venda em estoque (alvo de 7).",
             "Segurar embarques das categorias acima de 9 semanas." if sem_canal > 8.5 else "Antecipar reposição antes da próxima data forte." if sem_canal < 5.5 else "Manter o ritmo de embarque.", "A08", self._util(f, 5)),
            ("Custo", f"O mercado aponta {pct(cresce, 1, True)} no custo de materiais em 60 a 90 dias, cerca de {brl(cresce * mensal, sinal=True)} por mês.",
             "Levar cenário de preço e de hedge para o CFO." if cresce > 0.015 else "Capturar a queda nas negociações com fornecedores." if cresce < -0.015 else "Sem ação extra.", "A05", self._util(f, 5)),
            self._credito(f, self._util(f, 3)),
            *self._item_campanha(i, f, self._util(f, 5)),
            ("Validação", self._validou(q), "Base liberada para os dashboards.", "A10", q)]
        self._ata(pag, f"S{sem.replace('-S', '')}", "Semanal", q, itens, "CFO Brasil, FP&A, Finanças Comerciais, Suprimentos, Tesouraria, Custos Industriais, Auditoria")
        return pag

    # ---------- mensal ----------
    def _item_perda(self, R, ini, fim, quando):
        """Perda de crédito fora do normal vira item próprio da pauta."""
        perda = -R[320]
        if perda < 5e6:
            cr = self.t["fato_contas_receber_diario"]
            em_rj = cr[cr["data"] == pd.Timestamp(fim)]["em_recuperacao_judicial"].sum()
            return [self._credito(fim, self._util(quando, 1))] if em_rj > 1e6 else []
        ev = [e for e in self.b.cad.p.get("credito_evento", []) if pd.Timestamp(ini) <= pd.Timestamp(e["data"]) <= pd.Timestamp(fim)]
        nota = ev[0]["nota"] if ev else "Clientes em atraso"
        i = (pd.Timestamp(ev[0]["data"]) - pd.Timestamp(self.b.ini_aq)).days if ev else 0
        seg = self.b.fin.seguro_novo[i] if ev else 0
        texto = f"{nota}: perda de {brl(perda)} no mês." + (f" Outros {brl(seg)} têm seguro de crédito." if seg > 1e6 else "")
        return [("Crédito", texto, "Acionar o seguro, suspender venda a prazo e liberar pedido novo só com garantia." if seg > 1e6 else "Suspender venda a prazo e cobrar o saldo no processo.", "A04", self._util(quando, 1))]

    def _pnl(self, meses, cenario):
        r = self.t["fato_resultado_mensal"]
        return r[r["ano_mes"].isin(meses) & (r["cenario"] == cenario)].groupby("conta_id")["valor"].sum()

    def mensal(self, ano_mes):
        ano, m = int(ano_mes[:4]), int(ano_mes[5:])
        ini, fim = pd.Timestamp(ano, m, 1), pd.Timestamp(ano, m, 1) + pd.offsets.MonthEnd(0)
        mes, acum = [ano_mes], [f"{ano}-{q:02d}" for q in range(1, m + 1)]
        volta = lambda ms: [f"{int(q[:4]) - 1}{q[4:]}" for q in ms]
        R, O, A = self._pnl(mes, "Real"), self._pnl(mes, "Orçado"), self._pnl(volta(mes), "Real")
        Ra, Oa, Aa = self._pnl(acum, "Real"), self._pnl(acum, "Orçado"), self._pnl(volta(acum), "Real")
        tem = len(A) > 0
        nome = f"{MESES[m - 1]} de {ano}"
        pag = Pagina(f"Fechamento de {nome}", f"{self.empresa} · P&L, fluxo de caixa e balanço", self.selo)
        x = R[104] / O[104] - 1
        porque = [e["nota"] for e in self.b.cad.p.get("credito_evento", []) if ini <= pd.Timestamp(e["data"]) <= fim and -R[320] > 5e6]
        pag.frase(f"{nome.capitalize()} fechou com {brl(R[104])} de receita líquida ({pct(x, 1, True)} contra o orçado), DCM de {pct(R[206] / R[104])} e EBIT de {brl(R[400])}"
                  + (f", com {brl(-R[320])} de perda pela {porque[0][0].lower() + porque[0][1:]}" if porque else "") + f". No ano, o EBIT soma {brl(Ra[400])} contra {brl(Oa[400])} no orçado.")
        c = self.t["fato_saldo_caixa_diario"].set_index("data")
        fcx = self.t["fato_fluxo_caixa_mensal"]
        fl = lambda ms, cods: fcx[fcx["ano_mes"].isin(ms) & fcx["codigo_cvm"].isin(cods)]["valor"].sum()
        op, inv = fl(mes, ["6.01.01", "6.01.02"]), fl(mes, ["6.02"])
        pag.cartoes([("Receita líquida", brl(R[104]), f"orçado {brl(O[104])}", None), ("DCM", pct(R[206] / R[104]), f"orçado {pct(O[206] / O[104])}", None),
                     ("EBIT", brl(R[400]), f"orçado {brl(O[400])}", None), ("Lucro líquido", brl(R[700]), f"orçado {brl(O[700])}", None),
                     ("Fluxo de caixa livre", brl(op + inv), "operação menos investimentos", None), ("Caixa", brl(c.loc[fim, "caixa_final"]), f"dívida líquida {brl(c.loc[fim, 'divida_liquida'])}", None)])
        fatos = self._fatos(ini, fim)
        if fatos:
            pag.secao("Fatos do mês")
            pag.lista(fatos)
        # P&L
        def quadro_pnl(R, O, A, titulo):
            pag.secao(titulo)
            lin, fortes = [], []
            for n, (cid, info) in enumerate(self.contas.sort_values("ordem").iterrows()):
                if cid not in R:
                    continue
                r_, o_ = R[cid], O.get(cid, 0)
                l = [info["conta"], mi(r_), mi(o_), mi(r_ - o_, 1, True)]
                if len(A):
                    l.append(mi(A.get(cid, 0)))
                l.append(pct(r_ / R[104]))
                if info["tipo"] == "subtotal":
                    fortes.append(len(lin))
                lin.append(l)
            pag.tabela(["R$ milhões", "Real", "Orçado", "Diferença"] + (["Ano ant."] if len(A) else []) + ["% da receita"], lin, fortes=fortes)
        quadro_pnl(R, O, A, "P&L do mês")
        # ponte
        p = self.t["fato_ponte_mensal"]
        def ponte(ms):
            g = p[p["ano_mes"].isin(ms)].groupby(["ordem", "efeito"])["valor"].sum()
            return [(e, v / 1e6, "total" if o in (1, 9) else "passo") for (o, e), v in g.items()]
        pag.secao("Ponte de DCM: do orçado ao realizado")
        itens_p = ponte(mes)
        pag.ponte("R$ milhões no mês", itens_p, lambda v, s=False: num(v, 1, s))
        pag.secao("Por categoria")
        self._quadro(pag, ini, fim, "categoria", "Categoria")
        pag.secao("Por marca")
        self._quadro(pag, ini, fim, "marca", "Marca")
        pag.secao("Por canal")
        self._quadro(pag, ini, fim, "canal", "Canal")
        v = self.v[self.v["ano_mes"] == ano_mes]
        tot = v["receita_liquida"].sum()
        pag.secao("Clientes que mais mexeram no resultado")
        dc_ = self._desvio_cliente(ini, fim)
        lados = pd.concat([dc_.head(5), dc_.tail(4).iloc[::-1]])
        pag.tabela(["Cliente", "Receita", "Orçado", "Diferença"], [[a, mi(z.real), mi(z.orcado), mi(z.dif, 1, True)] for a, z in lados.iterrows()], nota="R$ milhões. As maiores faltas e as maiores sobras contra o orçado.")
        pag.secao("Produtos, clientes e estados")
        g = v.groupby(["sku", "descricao", "marca"])[["receita_liquida", "dcm", "quantidade"]].sum().sort_values("receita_liquida", ascending=False).head(12)
        pag.tabela(["Produto", "Receita", "Unidades", "DCM"], [[f"{a} · {b} ({mk})", mi(z.receita_liquida), num(z.quantidade), pct(z.dcm / z.receita_liquida)] for (a, b, mk), z in g.iterrows()], nota="Os 12 maiores. Receita líquida em R$ milhões.")
        g = v.groupby("cliente")[["receita_liquida", "dcm"]].sum().sort_values("receita_liquida", ascending=False).head(12)
        pag.tabela(["Cliente", "Receita", "Parte", "DCM"], [[a, mi(z.receita_liquida), pct(z.receita_liquida / tot), pct(z.dcm / z.receita_liquida)] for a, z in g.iterrows()], nota="Os 12 maiores.")
        ou = self.t["fato_orcamento_uf_mensal"]
        ou = ou[ou["ano_mes"] == ano_mes].set_index("uf")["receita_liquida"]
        g = v.groupby(["uf", "regiao"])[["receita_liquida", "dcm"]].sum().sort_values("receita_liquida", ascending=False)
        pag.tabela(["Estado", "Receita", "Parte", "Contra orçado", "DCM"], [[f"{a} · {b}", mi(z.receita_liquida), pct(z.receita_liquida / tot), pct(z.receita_liquida / ou[a] - 1, 1, True), pct(z.dcm / z.receita_liquida)] for (a, b), z in g.iterrows()])
        # caixa
        pag.secao("Fluxo de caixa")
        lin, fortes = [], []
        def soma(ms, o):
            return fcx[fcx["ano_mes"].isin(ms) & (fcx["ordem"] == o)]["valor"].sum()
        nomes = fcx.drop_duplicates("ordem").set_index("ordem")["linha"]
        def bloco(titulo, ordens):
            for o in ordens:
                lin.append([nomes[o], mi(soma(mes, o)), mi(soma(acum, o))])
            fortes.append(len(lin))
            lin.append([titulo, mi(sum(soma(mes, o) for o in ordens)), mi(sum(soma(acum, o) for o in ordens))])
        bloco("Caixa das operações", range(1, 10))
        bloco("Caixa de investimentos", [10])
        bloco("Caixa de financiamentos", [11, 12, 13])
        fortes.append(len(lin))
        lin.append(["Variação do caixa", mi(soma(mes, 14)), mi(soma(acum, 14))])
        pag.tabela(["R$ milhões", "Mês", "Ano"], lin, fortes=fortes, nota="Método indireto, na ordem das demonstrações publicadas (CVM, grupo 6).")
        cx = self.t["fato_caixa_diario"]
        cx = cx[(cx["data"] >= ini) & (cx["data"] <= fim)].groupby(["linha_id", "linha"])["valor"].sum()
        pag.tabela(["Movimento do caixa (método direto)", "Mês"], [[b, mi(z)] for (a, b), z in cx.items()] + [["Variação do caixa", mi(cx.sum())]], fortes=[len(cx)])
        # balanço
        pag.secao("Balanço")
        bl = self.t["fato_balanco_mensal"]
        b1, b0 = bl[bl["ano_mes"] == ano_mes].set_index("conta"), bl[bl["ano_mes"] == f"{ano - 1}-12"].set_index("conta")
        lin, fortes = [], []
        for g_ in ("Ativo", "Passivo", "Patrimônio líquido"):
            k = b1[b1["grupo"] == g_]
            for conta, z in k.iterrows():
                lin.append([conta, mi(z["saldo"]), mi(b0["saldo"].get(conta, np.nan)) if len(b0) else "·"])
            if g_ != "Patrimônio líquido":
                fortes.append(len(lin))
                lin.append([f"Total do {g_.lower()}", mi(k["saldo"].sum()), mi(b0[b0["grupo"] == g_]["saldo"].sum()) if len(b0) else "·"])
        pag.tabela(["R$ milhões", _dm(fim), f"31/12/{ano - 1}"], lin, fortes=fortes, nota="Ativo é igual a passivo mais patrimônio líquido. O saldo com cliente em recuperação judicial segue em contas a receber, com provisão.")
        # abertura de materiais e SG&A
        pag.secao("Custo de materiais por insumo")
        mt = self.t["fato_materiais_mensal"]
        g = mt[mt["ano_mes"] == ano_mes].groupby("insumo")[["valor", "valor_orcado", "efeito_volume_mix", "efeito_cambio", "efeito_commodity", "efeito_inflacao"]].sum().sort_values("valor", ascending=False)
        lin = [[a, mi(z.valor), mi(z.valor_orcado), mi(z.efeito_volume_mix, 1, True), mi(z.efeito_cambio, 1, True), mi(z.efeito_commodity, 1, True), mi(z.efeito_inflacao, 1, True)] for a, z in g.iterrows()]
        z = g.sum()
        lin.append(["Total", mi(z.valor), mi(z.valor_orcado), mi(z.efeito_volume_mix, 1, True), mi(z.efeito_cambio, 1, True), mi(z.efeito_commodity, 1, True), mi(z.efeito_inflacao, 1, True)])
        pag.tabela(["Insumo", "Real", "Orçado", "Volume e mix", "Câmbio", "Commodity", "Inflação"], lin, fortes=[len(lin) - 1], nota="R$ milhões. Sinal positivo aumenta o custo.")
        pag.secao("SG&A por pacote")
        sg = self.t["fato_sga_mensal"]
        g = sg[sg["ano_mes"] == ano_mes].pivot_table(index="pacote", columns="cenario", values="valor", aggfunc="sum").sort_values("Real", ascending=False)
        lin = [[a, mi(z["Real"]), mi(z["Orçado"]), mi(z["Real"] - z["Orçado"], 1, True)] for a, z in g.iterrows()]
        lin.append(["Total", mi(g["Real"].sum()), mi(g["Orçado"].sum()), mi(g["Real"].sum() - g["Orçado"].sum(), 1, True)])
        pag.tabela(["Pacote", "Real", "Orçado", "Diferença"], lin, fortes=[len(lin) - 1], nota="R$ milhões.")
        im = self.t["fato_impostos_mensal"]
        g = im[im["ano_mes"] == ano_mes]
        pag.secao("Impostos sobre vendas")
        pag.tabela(["Tributo", "Valor", "Parte da nota faturada"], [[z.tributo, mi(z.valor), pct(z.parte_da_nota_faturada)] for z in g.itertuples()], nota="R$ milhões. Cálculo simplificado, não serve para fins fiscais.")
        quadro_pnl(Ra, Oa, Aa, "P&L acumulado do ano")
        pj = self.t["fato_projecao_mensal"]
        pj = pj[pj["versao"] == ano_mes]
        oa = self.t["fato_orcamento_produto_mensal"]
        oa = oa[oa["ano_mes"].str[:4] == str(ano)][["receita_liquida", "margem_bruta", "dcm"]].sum()
        pag.secao("Projeção do ano" if m < 12 else "Ano fechado contra o orçado")
        lin = [[n, mi(pj[pj["situacao"] == "Realizado"][x_].sum(), 0), mi(pj[x_].sum(), 0), mi(oa[x_], 0), pct(pj[x_].sum() / oa[x_] - 1, 1, True)] for n, x_ in (("Receita líquida", "receita_liquida"), ("Margem bruta", "margem_bruta"), ("DCM", "dcm"))]
        pag.tabela(["R$ milhões", "Real até o mês", "Projeção do ano", "Orçado do ano", "Diferença"], lin, nota="Meses que faltam: orçado corrigido pelo desvio dos últimos 3 meses.")
        if m % 3 == 0:
            q = f"{ano}T{m // 3}"
            d = self.t["fato_demonstracoes_trimestrais"]
            d = d[d["trimestre"] == q]
            pag.secao(f"Trimestre no padrão CVM ({q[4:]} de {ano})")
            pag.tabela(["Conta", "Simulado", "Publicado pela controladora"], [[f"{z.codigo_cvm} {z.conta}", num(z.simulado_mi, 1), "não publicado" if pd.isna(z.publicado_controladora_mi) else num(z.publicado_controladora_mi, 1)] for z in d.itertuples()],
                       fortes=[i for i, z in enumerate(d.itertuples()) if z.codigo_cvm in ("3.01", "3.03", "3.05", "3.11")],
                       nota="R$ milhões. A coluna da direita é o número real da controladora Whirlpool S.A. na CVM e serve só de régua. A maior distância está nas despesas: aqui elas valem 15% do custo total, por premissa; a controladora publica cerca de metade disso. Ela também tem exportação e outras receitas.")
        # reunião
        passos = {e: v for e, v, t_ in itens_p if t_ == "passo"}
        pior = min(passos, key=passos.get)
        melhor = max(passos, key=passos.get)
        quando = self._util(fim, 3)
        (pc, pn), pv, _, _ = self._pior(ini, fim)
        falta = dc_["dif"].iloc[0]
        rj = [e["nota"] for e in self.b.cad.p.get("credito_evento", []) if pd.Timestamp(e["data"]) <= fim and dc_.index[0] in {self.rotulo[c] for c in self.t["dim_cliente"].set_index("cliente")["cliente_id"].reindex(e["clientes"])}]
        if -R[320] > 5e6:
            nota_ = [e["nota"] for e in self.b.cad.p.get("credito_evento", []) if ini <= pd.Timestamp(e["data"]) <= fim]
            motivo = f" {nota_[0] if nota_ else 'Clientes em atraso'} custou {brl(-R[320])} de provisão. Sem ela, o EBIT seria {brl(R[400] - R[320] + O[320])}."
        else:
            motivo = ""
        itens = [
            ("Resultado", f"EBIT de {brl(R[400])} contra {brl(O[400])} no orçado.{motivo}", "Aprovar o fechamento e publicar o relatório." if R[400] >= O[400] - 5e6 else "Aprovar o fechamento com plano de recuperação em 30 dias.", "A01", self._util(quando, 1)),
            ("Ponte de margem", f"O que mais tirou DCM foi {pior.lower()} ({num(passos[pior], 1, True)} mi). O que mais ajudou foi {melhor.lower()} ({num(passos[melhor], 1, True)} mi).", f"Detalhar {pior.lower()} por categoria na próxima semanal.", "A03", self._util(quando, 5)),
            ("Comercial", f"Maior diferença de receita: {pc} em {pn}, {brl(pv, sinal=True)}. Por cliente: {dc_.index[0]}, {brl(falta, sinal=True)}{' (recuperação judicial)' if rj else ''}. Os demais somam {brl(dc_['dif'].iloc[1:].sum(), sinal=True)}.",
             f"Redistribuir a meta {_do(dc_.index[0])} entre as redes que estão ganhando espaço." if rj else f"Rever metas e verba de {pn}.", "A08", self._util(quando, 7)),
            *self._item_campanha(ini, fim, self._util(quando, 7)),
            ("Despesas", f"SG&A de {brl(-R[310])}, {brl(-(R[310] - O[310]), sinal=True)} contra o orçado.", "Congelar contratações e serviços novos até voltar ao orçado." if -R[310] > -O[310] * 1.02 else "Manter o controle por pacote.", "A02", self._util(quando, 5)),
            *self._item_perda(R, ini, fim, quando),
            ("Caixa", f"Caixa livre de {brl(op + inv)} e saldo de {brl(c.loc[fim, 'caixa_final'])}.", "Buscar prazo e antecipar recebíveis." if op + inv < -50e6 else "Seguir a política de caixa.", "A04", self._util(quando, 5)),
            ("Parecer da auditoria", self._validou(quando), "Fechamento liberado." if (self.val["status"] != "reprovado").all() else "Fechamento com ressalva.", "A10", quando)]
        self._ata(pag, f"M{ano}{m:02d}", "Mensal", quando, itens, "CFO Brasil e os nove agentes")
        return pag
