"""Mercado real: dólar, Selic e IPCA (Banco Central), petróleo, cobre, alumínio e minério (FRED)
e preço ao produtor de aço e resinas no Brasil (IPP do IBGE, grupos 24.2 e 20.3).

O histórico fica congelado em dados/fonte_mercado_*.csv. A cada execução só entram pontos novos.
Se uma fonte cair, a base segue com o último valor conhecido e o log avisa.
"""
import csv
import io
import json
import time

import numpy as np
import pandas as pd
import requests

from .config import DADOS

SGS = {"usd_brl": 1, "selic_aa": 432, "ipca_mes": 433}
FRED = {"brent": "DCOILBRENTEU", "cobre": "PCOPPUSDM", "aluminio": "PALUMUSDM", "minerio": "PIORECRUSDM"}
DIARIAS = ["usd_brl", "selic_aa", "brent"]
IPP = {"aco_br": 47259, "resina_br": 47189}      # IBGE, tabela 6723: siderurgia; resinas e elastômeros
MENSAIS = ["ipca_mes", "cobre", "aluminio", "minerio", "aco_br", "resina_br"]
INICIO = "2022-10-01"


def _baixar(url, tentativas=3, sem_dado=None):
    erro = None
    for i in range(tentativas):
        try:
            r = requests.get(url, timeout=25)
            if sem_dado is not None and r.status_code == 404:
                return sem_dado                 # o Banco Central responde 404 quando o período ainda não tem dado: não é falha
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:  # rede instável não pode derrubar a rotina diária
            erro = e
            time.sleep(2 * (i + 1))
    raise erro


def _sgs(codigo, ini, fim):
    url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
           f"&dataInicial={ini:%d/%m/%Y}&dataFinal={fim:%d/%m/%Y}")
    linhas = json.loads(_baixar(url, sem_dado="[]"))
    return {pd.to_datetime(x["data"], format="%d/%m/%Y"): float(x["valor"]) for x in linhas}


def _fred(serie, ini):
    txt = _baixar(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}&cosd={ini:%Y-%m-%d}")
    saida = {}
    for linha in list(csv.reader(io.StringIO(txt)))[1:]:
        if len(linha) == 2 and linha[1] not in ("", "."):
            saida[pd.Timestamp(linha[0])] = float(linha[1])
    return saida


def _ipp(grupo, ini, fim):
    url = (f"https://servicodados.ibge.gov.br/api/v3/agregados/6723/periodos/{ini:%Y%m}-{fim:%Y%m}/variaveis/10008"
           f"?localidades=N1[all]&classificacao=844[{grupo}]")
    dados = json.loads(_baixar(url))
    if not dados:
        return {}
    serie = dados[0]["resultados"][0]["series"][0]["serie"]
    return {pd.Timestamp(int(m[:4]), int(m[4:]), 1): float(v) for m, v in serie.items() if v not in ("...", "-", "..")}


def _buscar(col, ini, fim):
    if col in SGS:
        return _sgs(SGS[col], ini, fim)
    return _ipp(IPP[col], ini, fim) if col in IPP else _fred(FRED[col], ini)


def atualizar(fim, log):
    """Busca só o que falta e devolve (tabela diária, tabela mensal) sem alterar o passado."""
    DADOS.mkdir(exist_ok=True)
    arq = {"d": DADOS / "fonte_mercado_diario.csv", "m": DADOS / "fonte_mercado_mensal.csv"}
    guardado = {}
    for k in arq:
        guardado[k] = (pd.read_csv(arq[k], parse_dates=["data"]).set_index("data")
                       if arq[k].exists() else pd.DataFrame())
    fim = pd.Timestamp(fim)
    for k, colunas in (("d", DIARIAS), ("m", MENSAIS)):
        base = guardado[k]
        for col in colunas:
            conhecido = base[col].dropna() if col in base else pd.Series(dtype=float)
            ini = pd.Timestamp(INICIO) if conhecido.empty else conhecido.index.max() + pd.Timedelta(days=1)
            if ini > fim:
                continue
            try:
                novos = _buscar(col, ini, fim)
                novos = {d: v for d, v in novos.items() if ini <= d <= fim}
            except Exception as e:
                codigo = getattr(getattr(e, "response", None), "status_code", None)
                log.append(("alerta", f"Fonte de mercado indisponível ({col}): {type(e).__name__}{f' {codigo}' if codigo else ''}. Mantido o último valor."))
                novos = {}
            if novos:
                base = base.reindex(base.index.union(pd.DatetimeIndex(novos.keys())))
                for d, v in novos.items():
                    base.loc[d, col] = v
        base.index.name = "data"
        guardado[k] = base.sort_index()
        guardado[k].to_csv(arq[k])
    return guardado["d"], guardado["m"]


def serie_diaria(diario, mensal, datas):
    """Leva tudo para dia corrido. Séries mensais valem para o mês inteiro; faltas usam o último valor."""
    m = pd.DataFrame(index=datas)
    for col in DIARIAS:
        m[col] = diario[col].dropna().reindex(datas.union(diario.index)).ffill().reindex(datas).bfill()
    for col in ("cobre", "aluminio", "minerio"):
        s = mensal[col].dropna()
        m[col] = s.reindex(datas.union(s.index)).ffill().reindex(datas).bfill()
    # aço e resinas: o preço do mês vale para o mês seguinte (tempo do contrato). Assim o número já saiu quando chega ao custo
    for col in IPP:
        s = mensal[col].dropna()
        s.index = s.index + pd.offsets.MonthBegin(1)
        m[col] = s.reindex(datas.union(s.index)).ffill().reindex(datas).bfill()
    ipca = mensal["ipca_mes"].dropna() / 100
    # índice de preços: o mês divulgado cresce dia a dia; meses ainda sem divulgação repetem a média de 12 meses
    media = float((1 + ipca.tail(12)).prod() ** (1 / 12) - 1)
    ini = min(datas[0], ipca.index[0]).replace(day=1)
    todos = pd.date_range(ini, datas[-1], freq="D")
    taxa = np.array([ipca.get(pd.Timestamp(d.year, d.month, 1), media) for d in todos])
    dias_mes = todos.days_in_month.to_numpy()
    indice = np.cumprod((1 + taxa) ** (1 / dias_mes))
    m["ipca_indice"] = pd.Series(indice, index=todos).reindex(datas) * 100
    return m
