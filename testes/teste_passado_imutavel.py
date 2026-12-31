"""O passado não pode mudar quando um dia novo entra.

1 e 2. Refaz a base como ela teria nascido em uma data antiga (só com o que o mercado já tinha publicado)
       e compara, número a número, com a base mais nova.
3.     Cadastra um evento novo que começa depois de hoje e confere que nada antes dele mudou.
"""
import datetime as dt
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from motor import base as motor_base  # noqa: E402
from motor import mercado  # noqa: E402
from motor.base import Base  # noqa: E402


def visto_em(d, m, hoje):
    """Corta as séries no que já era público naquele dia (atrasos reais de divulgação)."""
    h = pd.Timestamp(hoje)
    d = d[d.index <= h].copy()
    d.loc[d.index > h - pd.Timedelta(days=8), "brent"] = np.nan
    m = m.copy()
    mes = h.to_period("M")
    ipca_ate = mes - 1 if h.day >= 13 else mes - 2
    comm_ate = mes - 1 if h.day >= 22 else mes - 2
    m.loc[m.index.to_period("M") > ipca_ate, "ipca_mes"] = np.nan
    ipp_ate = mes - 2 if h.day >= 10 else mes - 3
    m.loc[m.index.to_period("M") > comm_ate, ["cobre", "aluminio", "minerio"]] = np.nan
    m.loc[m.index.to_period("M") > ipp_ate, ["aco_br", "resina_br"]] = np.nan
    return d, m.dropna(how="all")


def comparar(antiga, nova, ate):
    ate = pd.Timestamp(ate)
    ruins = []
    for nome in ("fato_vendas", "fato_resultado_diario", "fato_caixa_diario", "fato_saldo_caixa_diario", "fato_contas_receber_diario",
                 "fato_fornecedores_diario", "fato_estoque_diario", "fato_custo_indice_diario", "fato_resumo_diario"):
        a, b = antiga.t[nome], nova.t[nome]
        a, b = a[a["data"] <= ate].reset_index(drop=True), b[b["data"] <= ate].reset_index(drop=True)
        if len(a) != len(b):
            ruins.append(f"{nome}: {len(a)} linhas viraram {len(b)}")
            continue
        for c in a.columns:
            if c == "indice_materiais_em_formacao":              # usa o mercado de hoje, que ainda é provisório: pode ser revisado
                continue
            if pd.api.types.is_numeric_dtype(a[c]):
                dif = np.nanmax(np.abs(a[c].to_numpy(dtype=float) - b[c].to_numpy(dtype=float))) if len(a) else 0
                if dif > 0.011:
                    onde = a.loc[np.abs(a[c].to_numpy(dtype=float) - b[c].to_numpy(dtype=float)) > 0.011, "data"].min()
                    ruins.append(f"{nome}.{c}: diferença de até {dif:,.2f} a partir de {onde:%d/%m/%Y}")
            elif not a[c].equals(b[c]):
                ruins.append(f"{nome}.{c}: texto diferente")
    # tabelas mensais: só os meses que já tinham fechado, e o orçamento dos anos que já tinham começado
    for nome, col, corta in (("fato_balanco_mensal", "ano_mes", 7), ("fato_projecao_mensal", "versao", 7), ("fato_materiais_mensal", "ano_mes", 7),
                             ("fato_orcamento_produto_mensal", "ano_mes", 4), ("fato_orcamento_cliente_mensal", "ano_mes", 4)):
        a, b = antiga.t[nome], nova.t[nome]
        lim = str((ate + pd.Timedelta(days=1)).to_period("M") - 1) if corta == 7 else str(ate.year)
        a, b = a[a[col].str[:corta] <= lim].reset_index(drop=True), b[b[col].str[:corta] <= lim].reset_index(drop=True)
        num = a.select_dtypes("number").columns
        if len(a) != len(b):
            ruins.append(f"{nome}: {len(a)} linhas viraram {len(b)}")
        elif len(a) and np.abs(a[num].to_numpy(dtype=float) - b[num].to_numpy(dtype=float)).max() > 1.01:
            ruins.append(f"{nome}: diferença de até {np.abs(a[num].to_numpy(dtype=float) - b[num].to_numpy(dtype=float)).max():,.2f}")
    return ruins


def com_evento(evento):
    """Cadastro igual ao real, com um evento a mais."""
    class Cadastro(motor_base.Cadastro):
        def __init__(self):
            super().__init__()
            self.eventos = pd.concat([self.eventos, pd.DataFrame([evento])], ignore_index=True)
    return Cadastro


def futuro_inventado(d, m, ate):
    """Estende o mercado com números sorteados, só para testar a rotina dos próximos meses."""
    rng = np.random.default_rng(7)
    ini = d.index.max() + pd.Timedelta(days=1)
    dias = pd.date_range(ini, ate)
    usd, br = d["usd_brl"].dropna().iloc[-1], d["brent"].dropna().iloc[-1]
    novo = pd.DataFrame(index=dias, columns=d.columns, dtype=float)
    for x in dias:
        novo.loc[x, "selic_aa"] = d["selic_aa"].dropna().iloc[-1]
        if x.weekday() < 5:
            usd *= float(np.exp(rng.normal(0, 0.008)))
            br *= float(np.exp(rng.normal(0, 0.018)))
            novo.loc[x, ["usd_brl", "brent"]] = [round(usd, 4), round(br, 2)]
    d2 = pd.concat([d, novo])
    m2 = m.copy()
    for x in pd.date_range(m.index.max(), ate, freq="MS"):
        for c in ("cobre", "aluminio", "minerio", "aco_br", "resina_br"):
            if pd.isna(m2.at[x, c]) if x in m2.index else True:
                m2.loc[x, c] = m2[c].dropna().iloc[-1] * float(np.exp(rng.normal(0, 0.04)))
        if pd.isna(m2.at[x, "ipca_mes"]):
            m2.loc[x, "ipca_mes"] = round(float(rng.normal(0.42, 0.2)), 2)
    return d2, m2.sort_index()


def rodar(cortes, base_final, d, m, log):
    falhas = 0
    for corte in cortes:
        antiga = Base(corte, log, visto_em(d, m, corte))
        r = comparar(antiga, base_final, corte)
        print(f"  visto em {corte:%d/%m/%Y}: {'passado intacto' if not r else 'MUDOU'}")
        for x in r[:6]:
            print("     ", x)
        falhas += len(r)
    return falhas


if __name__ == "__main__":
    log = []
    fim = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today() - dt.timedelta(1)
    d, m = mercado.atualizar(fim, log)
    print("1. Dados reais: ontem contra os últimos dias")
    inicio = dt.date(2026, 12, 30)                       # data de referência dos preços: a base viva começa aqui
    cortes = [x for x in (fim - dt.timedelta(1), fim - dt.timedelta(7), fim - dt.timedelta(30)) if x >= inicio] or [fim - dt.timedelta(1)]
    falhas = rodar(cortes, Base(fim, log, (d, m)), d, m, log)
    print("2. Futuro inventado: a rotina dos próximos meses, com atrasos reais de divulgação")
    alvo = fim + dt.timedelta(200)
    d2, m2 = futuro_inventado(d, m, pd.Timestamp(alvo))
    final = Base(alvo, log, visto_em(d2, m2, alvo))
    falhas += rodar([fim, fim + dt.timedelta(2), fim + dt.timedelta(16), fim + dt.timedelta(33), fim + dt.timedelta(61), fim + dt.timedelta(120), alvo - dt.timedelta(1)],
                    final, d2, m2, log)
    print("3. Evento novo cadastrado para depois de hoje não mexe no que já foi publicado")
    dia = fim + dt.timedelta(45)
    original = motor_base.Cadastro
    motor_base.Cadastro = com_evento({"id": "E99", "inicio": pd.Timestamp(dia), "fim": pd.Timestamp(dia) + pd.Timedelta(days=90), "escopo": "cliente", "chave": "Magazine Luiza",
                                      "multiplicador_receita": 0.4, "ajuste_dcm_pp": 0, "afeta_total": 0, "tipo": "teste", "descricao": "Evento de teste", "fonte": "teste"})
    try:
        r = comparar(final, Base(alvo, log, visto_em(d2, m2, alvo)), dia - dt.timedelta(1))
    finally:
        motor_base.Cadastro = original
    print(f"  evento em {dia:%d/%m/%Y}: {'antes dele, nada mudou' if not r else 'MUDOU'}")
    for x in r[:8]:
        print("     ", x)
    falhas += len(r)
    print("resultado:", "aprovado" if not falhas else f"{falhas} diferenças")
    sys.exit(1 if falhas else 0)
