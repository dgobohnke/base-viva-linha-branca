"""Escreve a base em formatos que qualquer ferramenta lê: CSV, Parquet, JSON e SQLite."""
import json
import sqlite3
import zipfile

import numpy as np
import pandas as pd

from . import dicionario
from .config import DADOS


def _csv(df, caminho):
    df.to_csv(caminho, index=False, date_format="%Y-%m-%d", lineterminator="\n")


def tabelas(t, novos_desde):
    """CSV por tabela (vendas em um arquivo por ano), Parquet inteiro e a pasta só com os dias novos."""
    for pasta in ("csv", "parquet", "novo_dia"):
        (DADOS / pasta).mkdir(parents=True, exist_ok=True)
    for velho in (DADOS / "novo_dia").glob("*.csv"):
        velho.unlink()
    for nome, df in t.items():
        if nome == "fato_vendas":
            for ano, g in df.groupby(df["data"].dt.year):
                _csv(g, DADOS / "csv" / f"fato_vendas_{ano}.csv")
        else:
            _csv(df, DADOS / "csv" / f"{nome}.csv")
        df.to_parquet(DADOS / "parquet" / f"{nome}.parquet", index=False, compression="snappy")
        if nome.startswith("fato_") and "data" in df.columns and nome != "fato_balanco_mensal":
            x = df[df["data"] > novos_desde]
            if "cenario" in df.columns:
                x = x[x["cenario"] == "Real"]
            if len(x):
                _csv(x, DADOS / "novo_dia" / f"{nome}.csv")


def sqlite(t):
    """Um arquivo só, com chaves e índices. Vai compactado para o GitHub."""
    arq = DADOS / "base_viva.sqlite"
    arq.unlink(missing_ok=True)
    con = sqlite3.connect(arq)
    for nome, df in t.items():
        x = df.copy()
        for c in x.columns:
            if str(x[c].dtype).startswith("datetime"):
                x[c] = x[c].dt.strftime("%Y-%m-%d")
        x.to_sql(nome, con, index=False, chunksize=20000)
    for nome, cols in {"fato_vendas": ["data", "produto_id", "cliente_id", "uf"], "fato_resumo_diario": ["data", "cenario"], "fato_resultado_diario": ["data", "conta_id"],
                       "fato_estoque_diario": ["data", "produto_id"], "fato_contas_receber_diario": ["data", "cliente_id"], "fato_kpi_diario": ["data", "kpi_id"], "fato_produto_mensal": ["data_mes", "produto_id"]}.items():
        for c in cols:
            con.execute(f"create index ix_{nome}_{c} on {nome}({c})")
    con.executescript("""
    create view visao_vendas as
      select v.*, p.sku, p.descricao, p.marca, p.categoria, p.subcategoria, p.fabrica, c.cliente, c.grupo_economico, c.canal, u.estado, u.regiao,
             substr(v.data,1,7) as ano_mes
      from fato_vendas v join dim_produto p using(produto_id) join dim_cliente c using(cliente_id) join dim_uf u using(uf);
    create view visao_resultado_mensal as
      select r.ano_mes, r.cenario, d.ordem, d.conta, d.grupo, r.valor, r.mes_fechado from fato_resultado_mensal r join dim_conta d using(conta_id);
    """)
    con.commit()
    con.execute("vacuum")
    con.close()
    with zipfile.ZipFile(DADOS / "base_viva.sqlite.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(arq, arq.name)
    return arq


def _l(s, casas=0):
    return [None if pd.isna(x) else (int(round(x)) if casas == 0 else round(float(x), casas)) for x in s]


def painel(b, v, meta):
    """Resumo pequeno para páginas HTML: um único arquivo com tudo que um primeiro dashboard precisa."""
    t = b.t
    fim = pd.Timestamp(b.fim)
    k = t["fato_kpi_diario"]
    k = k[k["data"] == fim]
    ag = {a["id"]: a["nome"] for a in b.agentes}
    r = t["fato_resumo_diario"]
    d = r.groupby(["data", "cenario"])[["receita_liquida", "dcm"]].sum().unstack()
    d = d.loc[fim - pd.Timedelta(days=399): fim]
    cx = t["fato_saldo_caixa_diario"].set_index("data").reindex(d.index)
    mk = t["fato_mercado_diario"].set_index("data").reindex(d.index)
    m = t["fato_resultado_mensal"]
    m = m[m["ano_mes"] <= f"{fim.year}-12"]
    pr = m.pivot_table(index="ano_mes", columns=["cenario", "conta_id"], values="valor", aggfunc="sum")
    meses = list(pr.index)
    uf = t["dim_uf"].set_index("uf")["regiao"]
    cl = t["dim_cliente"].set_index("cliente_id")["cliente"]
    pd_ = t["dim_produto"].set_index("produto_id")
    r2 = r.assign(ano_mes=r["data"].dt.strftime("%Y-%m"))
    por = {}
    for eixo in ("categoria", "marca", "canal"):
        g = r2.groupby([eixo, "cenario", "ano_mes"])[["receita_liquida", "dcm", "margem_bruta"]].sum()
        por[eixo] = {n: {"receita": _l(g.loc[(n, "Real")]["receita_liquida"].reindex(meses)), "margem_bruta": _l(g.loc[(n, "Real")]["margem_bruta"].reindex(meses)),
                         "dcm": _l(g.loc[(n, "Real")]["dcm"].reindex(meses)), "receita_orcada": _l(g.loc[(n, "Orçado")]["receita_liquida"].reindex(meses)),
                         "dcm_orcada": _l(g.loc[(n, "Orçado")]["dcm"].reindex(meses))} for n in r[eixo].unique()}
    x = v[["data", "uf", "cliente_id", "produto_id", "receita_liquida", "margem_bruta", "dcm", "quantidade"]].assign(ano_mes=v["data"].dt.strftime("%Y-%m"))
    for eixo, col, nome in (("regiao", "uf", uf), ("uf", "uf", None), ("cliente", "cliente_id", cl)):
        chave = x[col] if nome is None else nome.reindex(x[col]).to_numpy()
        g = x.assign(e=chave).groupby(["e", "ano_mes"])[["receita_liquida", "dcm"]].sum()
        por[eixo] = {n: {"receita": _l(g.loc[n]["receita_liquida"].reindex(meses)), "dcm": _l(g.loc[n]["dcm"].reindex(meses))} for n in g.index.get_level_values(0).unique()}
    a12 = x[x["data"] > fim - pd.Timedelta(days=365)].groupby("produto_id")[["receita_liquida", "margem_bruta", "dcm", "quantidade"]].sum().sort_values("receita_liquida", ascending=False)
    prod = [{"sku": pd_.at[i, "sku"], "descricao": pd_.at[i, "descricao"], "marca": pd_.at[i, "marca"], "categoria": pd_.at[i, "categoria"], "receita": int(z.receita_liquida),
             "margem_bruta": int(z.margem_bruta), "dcm": int(z.dcm), "quantidade": int(z.quantidade)} for i, z in a12.iterrows()]
    fc = t["fato_fluxo_caixa_mensal"].pivot_table(index="ano_mes", columns="linha", values="valor", aggfunc="sum", sort=False).reindex(meses)
    pt = t["fato_ponte_mensal"].groupby(["ano_mes", "efeito", "ordem"], as_index=False)["valor"].sum().sort_values("ordem")
    pj = t["fato_projecao_mensal"]
    pj = pj[pj["versao"].str[:4] == pj["versao"].max()[:4]]
    pja = {}
    for ver, g in pj.groupby("versao"):
        g = g.groupby("ano_mes")[["receita_liquida", "margem_bruta", "dcm"]].sum()
        pja[ver] = {"meses": list(g.index), "receita": _l(g["receita_liquida"]), "margem_bruta": _l(g["margem_bruta"]), "dcm": _l(g["dcm"])}
    cr = t["fato_contas_receber_diario"]
    cr = cr[cr["data"] == fim].assign(cliente=lambda z: cl.reindex(z["cliente_id"]).to_numpy()).sort_values("saldo_a_receber", ascending=False)
    fo = t["fato_fornecedores_diario"]
    fo = fo[fo["data"] == fim]
    ab = t["fato_resultado_diario"]
    ab = ab[(ab["cenario"] == "Orçado") & (ab["data"] >= fim.replace(day=1)) & (ab["data"] <= fim)].groupby("conta_id")["valor"].sum()
    out = {
        **meta,
        "mes_corrente": {"mes": f"{fim:%Y-%m}", "fechado": bool(fim.is_month_end), "orcado_ate_a_data": {str(c): int(round(z)) for c, z in ab.items()}},
        "indicadores": [{"id": z.kpi_id, "nome": z.indicador, "agente": ag[z.agente_id], "unidade": z.unidade, "valor": z.valor, "meta": None if pd.isna(z.meta) else z.meta, "farol": z.farol} for z in k.itertuples()],
        "diario": {"datas": [f"{i:%Y-%m-%d}" for i in d.index], "receita": _l(d[("receita_liquida", "Real")]), "receita_orcada": _l(d[("receita_liquida", "Orçado")]),
                   "dcm": _l(d[("dcm", "Real")]), "caixa": _l(cx["caixa_final"]), "divida_liquida": _l(cx["divida_liquida"]), "dolar": _l(mk["dolar"], 4)},
        "mensal": {"meses": meses, "contas": {str(i): n for i, n in t["dim_conta"].set_index("conta_id")["conta"].items()},
                   "real": {str(c): _l(pr["Real"][c]) for c in pr["Real"].columns}, "orcado": {str(c): _l(pr["Orçado"][c]) for c in pr["Orçado"].columns}},
        "mensal_por": por, "produtos_12_meses": prod, "projecao_do_ano": pja,
        "carteira_hoje": [{"cliente": z.cliente, "saldo": int(z.saldo_a_receber), "vencido": int(z.vencido), "em_recuperacao_judicial": int(z.em_recuperacao_judicial), "provisao": int(z.provisao_perda),
                           "limite": int(z.limite_credito), "uso_do_limite": round(z.uso_do_limite, 4)} for z in cr.itertuples()],
        "fornecedores_hoje": [{"tipo": z.tipo_fornecedor, "saldo": int(z.saldo_a_pagar), "prazo_dias": int(z.prazo_dias)} for z in fo.itertuples()],
        "fluxo_caixa_mensal": {c: _l(fc[c]) for c in fc.columns},
        "ponte_dcm": {m_: {z.efeito: int(round(z.valor)) for z in g.itertuples()} for m_, g in pt.groupby("ano_mes")},
    }
    (DADOS / "json").mkdir(exist_ok=True)
    txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"), default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    (DADOS / "json" / "painel.json").write_text(txt, encoding="utf-8")
    return len(txt)


def catalogo(t, meta):
    cat = dicionario.catalogo(t, meta)
    (DADOS / "json").mkdir(exist_ok=True)
    (DADOS / "json" / "catalogo.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
    (DADOS / "DICIONARIO.md").write_text(dicionario.markdown(cat), encoding="utf-8")
    dia = f"{pd.Timestamp(meta['data_base']):%d/%m/%Y}"
    (DADOS / "json" / "selo.json").write_text(json.dumps({"schemaVersion": 1, "label": "base atualizada até", "message": dia, "color": "brightgreen"}, ensure_ascii=False), encoding="utf-8")
    faltam = [c["coluna"] for x in cat["tabelas"] for c in x["colunas"] if not c["descricao"]]
    return faltam


def limpar_sqlite():
    (DADOS / "base_viva.sqlite").unlink(missing_ok=True)

