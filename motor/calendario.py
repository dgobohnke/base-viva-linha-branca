"""Calendário brasileiro: dias úteis, feriados nacionais e datas do varejo."""
import datetime as dt

import numpy as np
import pandas as pd

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]


def pascoa(ano):
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return dt.date(ano, mes, dia + 1)


def feriados(ano):
    p = pascoa(ano)
    f = {
        dt.date(ano, 1, 1): "Confraternização Universal",
        p - dt.timedelta(48): "Carnaval",
        p - dt.timedelta(47): "Carnaval",
        p - dt.timedelta(2): "Sexta-feira Santa",
        dt.date(ano, 4, 21): "Tiradentes",
        dt.date(ano, 5, 1): "Dia do Trabalho",
        p + dt.timedelta(60): "Corpus Christi",
        dt.date(ano, 9, 7): "Independência",
        dt.date(ano, 10, 12): "Nossa Senhora Aparecida",
        dt.date(ano, 11, 2): "Finados",
        dt.date(ano, 11, 15): "Proclamação da República",
        dt.date(ano, 12, 25): "Natal",
    }
    if ano >= 2024:
        f[dt.date(ano, 11, 20)] = "Consciência Negra"
    return f


def _enesimo(ano, mes, dia_semana, n):
    d = dt.date(ano, mes, 1)
    d += dt.timedelta((dia_semana - d.weekday()) % 7)
    return d + dt.timedelta(7 * (n - 1))


def datas_varejo(ano):
    """Datas que movem a venda de eletrodomésticos."""
    return {
        "maes": _enesimo(ano, 5, 6, 2),
        "pais": _enesimo(ano, 8, 6, 2),
        "black_friday": _enesimo(ano, 11, 3, 4) + dt.timedelta(1),
        "consumidor": dt.date(ano, 3, 15),
        "cliente": dt.date(ano, 9, 15),
    }


def montar(ini, fim):
    """Uma linha por dia, de ini a fim, com tudo que o motor e os dashboards precisam."""
    datas = pd.date_range(ini, fim, freq="D")
    cal = pd.DataFrame({"data": datas})
    d = cal["data"].dt
    cal["ano"], cal["mes"], cal["dia"] = d.year, d.month, d.day
    cal["trimestre"] = cal["ano"].astype(str) + "T" + d.quarter.astype(str)
    cal["ano_mes"] = d.strftime("%Y-%m")
    iso = d.isocalendar()
    cal["semana_iso"] = iso["year"].astype(str) + "-S" + iso["week"].astype(str).str.zfill(2)
    cal["dia_semana"] = d.weekday
    cal["nome_dia"] = [DIAS[i] for i in cal["dia_semana"]]
    cal["nome_mes"] = [MESES[m - 1] for m in cal["mes"]]

    fer = {}
    for ano in range(ini.year, fim.year + 1):
        fer.update(feriados(ano))
    cal["feriado"] = [fer.get(x.date(), "") for x in datas]
    cal["dia_util"] = ((cal["dia_semana"] < 5) & (cal["feriado"] == "")).astype(int)
    cal["dia_util_do_mes"] = cal.groupby("ano_mes")["dia_util"].cumsum()
    cal["dias_uteis_no_mes"] = cal.groupby("ano_mes")["dia_util"].transform("sum")
    cal["dias_uteis_restantes"] = cal["dias_uteis_no_mes"] - cal["dia_util_do_mes"]

    evento = np.full(len(cal), "", dtype=object)
    for i, x in enumerate(datas):
        x = x.date()
        v = datas_varejo(x.year)
        bf = v["black_friday"]
        if x == bf:
            evento[i] = "Black Friday"
        elif bf - dt.timedelta(4) <= x < bf or bf < x <= bf + dt.timedelta(3):
            evento[i] = "Semana da Black Friday"
        elif v["maes"] - dt.timedelta(14) <= x <= v["maes"]:
            evento[i] = "Dia das Mães"
        elif v["pais"] - dt.timedelta(7) <= x <= v["pais"]:
            evento[i] = "Dia dos Pais"
        elif dt.date(x.year, 3, 10) <= x <= v["consumidor"]:
            evento[i] = "Semana do Consumidor"
        elif dt.date(x.year, 9, 1) <= x <= dt.date(x.year, 9, 7):
            evento[i] = "Semana do Brasil"
        elif x == v["cliente"]:
            evento[i] = "Dia do Cliente"
        elif x.month == 1 and 2 <= x.day <= 10:
            evento[i] = "Saldão de janeiro"
        elif x.month == 12 and 1 <= x.day <= 23:
            evento[i] = "Natal"
        elif x.month == 7 or x.month == 1:
            evento[i] = "Férias escolares"
    cal["evento_varejo"] = evento
    return cal
