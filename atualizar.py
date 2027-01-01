#!/usr/bin/env python3
"""Rotina diária da base viva.

    python atualizar.py                    fecha o dia de ontem
    python atualizar.py --ate 2026-12-30   fecha até uma data
    python atualizar.py --relatorios tudo  refaz todos os relatórios

O que acontece, nesta ordem:
  1. busca dólar, Selic, IPCA, commodities e preço ao produtor (Banco Central, FRED e IBGE)
  2. gera os dias que faltam: vendas, custos, P&L, caixa, balanço e estoque
  3. roda as 26 regras de validação; se uma regra que bloqueia falhar, nada é publicado
  4. confere se o passado continuou igual
  5. publica CSV, Parquet, JSON e SQLite em dados/
  6. escreve os relatórios e as atas em relatorios/ e os números do painel executivo em dados/json/
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import warnings
from zoneinfo import ZoneInfo

import pandas as pd

warnings.filterwarnings("ignore")

from motor import montagem, painel_executivo, publicar, validacoes  # noqa: E402
from motor.base import Base  # noqa: E402
from motor.config import DADOS, RAIZ  # noqa: E402
from motor.relatorios import Relatorios  # noqa: E402

SP = ZoneInfo("America/Sao_Paulo")
REL = RAIZ / "relatorios"


def _anterior(nome):
    """Lê um log já publicado, se existir."""
    arq = DADOS / "csv" / f"{nome}.csv"
    return pd.read_csv(arq) if arq.exists() else pd.DataFrame()


def _historico(logs, vendas):
    """Compara a impressão digital das vendas com a da última rodada."""
    if logs.empty:
        return "primeira carga", None
    u = logs.iloc[-1]
    base = pd.Timestamp(u["data_base"])
    return ("intacto" if validacoes.assinatura(vendas, base) == u["assinatura"] else "revisado"), base


def _escreve(pasta, nome, pag, rodape):
    (REL / pasta).mkdir(parents=True, exist_ok=True)
    (REL / pasta / f"{nome}.html").write_text(pag.html(rodape), encoding="utf-8")
    (REL / pasta / f"{nome}.md").write_text(pag.md(rodape), encoding="utf-8")


def _em_dia(vendas):
    """Os relatórios guardados foram escritos com a mesma base de hoje? Se a história mudou, ou se não dá para saber, todos são refeitos."""
    arq = REL / "versao.json"
    if not arq.exists():
        return False
    v = json.loads(arq.read_text(encoding="utf-8"))
    return validacoes.assinatura(vendas, pd.Timestamp(v["data_base"])) == v["assinatura"]


def relatorios(b, val, modo):
    """Escreve só o que falta. O dia, a semana e o mês mais recentes são sempre refeitos. Se o passado mudou, refaz tudo."""
    r = Relatorios(b, val)
    if not _em_dia(b.t["fato_vendas"]):
        modo = "tudo"
    fim, ini = pd.Timestamp(b.fim), pd.Timestamp(b.ini_pub)
    tudo = modo == "tudo"
    feitos = 0
    dias = pd.date_range(max(ini, fim - pd.Timedelta(days=29)), fim)
    domingos = [d for d in pd.date_range(max(ini + pd.Timedelta(days=13), fim - pd.Timedelta(days=7 * 13)), fim) if d.weekday() == 6]
    # o fechamento sai no 3º dia útil do mês seguinte
    meses = [m for m in pd.period_range(ini, fim, freq="M") if m.to_timestamp(how="end").normalize() <= fim
             and r._util(m.to_timestamp(how="end").normalize(), 3) <= fim + pd.Timedelta(days=1)]
    for d in dias:
        if tudo or d == fim or not (REL / "diario" / f"{d:%Y-%m-%d}.html").exists():
            _escreve("diario", f"{d:%Y-%m-%d}", r.diario(d), r._rodape())
            feitos += 1
    for d in domingos:
        nome = b.cal.set_index("data").loc[d, "semana_iso"]
        if tudo or d == domingos[-1] or not (REL / "semanal" / f"{nome}.html").exists():
            _escreve("semanal", nome, r.semanal(d), r._rodape())
            feitos += 1
    for m in meses:
        if tudo or m == meses[-1] or not (REL / "mensal" / f"{m}.html").exists():
            _escreve("mensal", str(m), r.mensal(str(m)), r._rodape())
            feitos += 1
    (REL / "versao.json").write_text(json.dumps({"data_base": f"{fim:%Y-%m-%d}", "assinatura": validacoes.assinatura(b.t["fato_vendas"], fim)}), encoding="utf-8")
    return feitos, pd.DataFrame(r.reunioes), r.selo


def indice(selo, data_base):
    """Página de entrada dos relatórios, em HTML e Markdown."""
    from motor.calendario import DIAS, MESES
    from motor.pagina import CSS, _e

    def titulo(pasta, n):
        if pasta == "mensal":
            return f"{MESES[int(n[5:]) - 1].capitalize()} de {n[:4]}"
        if pasta == "semanal":
            ini = dt.date.fromisocalendar(int(n[:4]), int(n[6:]), 1)
            return f"Semana {int(n[6:])} de {n[:4]} ({ini:%d/%m} a {ini + dt.timedelta(6):%d/%m})"
        d = dt.date.fromisoformat(n)
        return f"{d:%d/%m/%Y} · {DIAS[d.weekday()]}"

    grupos = [("Mensal: P&L, fluxo de caixa e balanço", "mensal"), ("Semanal: performance, crédito e custo", "semanal"), ("Diário: flash do dia", "diario")]
    h, m = [], []
    for nome, pasta in grupos:
        nomes = sorted((p.stem for p in (REL / pasta).glob("*.html")), reverse=True)
        h.append(f"<h2>{_e(nome)}</h2><div class='bloco'><ul>" + "".join(f'<li><a href="{pasta}/{n}.html">{_e(titulo(pasta, n))}</a></li>' for n in nomes) + "</ul></div>")
        m.append(f"\n## {nome}\n\n" + "\n".join(f"* [{titulo(pasta, n)}]({pasta}/{n}.md)" for n in nomes))
    (REL / "index.html").write_text(f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Central de relatórios</title>'
                                    f"<style>{CSS}a{{color:var(--serie)}}</style></head><body><main><h1>Central de relatórios</h1><p class='sub'>Atualizada até {data_base:%d/%m/%Y}</p><p class='selo'>{_e(selo)}</p>{''.join(h)}</main></body></html>", encoding="utf-8")
    (REL / "README.md").write_text(f"# Central de relatórios\n\nAtualizada até {data_base:%d/%m/%Y}.\n\n> {selo}\n" + "\n".join(m) + "\n", encoding="utf-8")


def main():
    a = argparse.ArgumentParser(description="Atualiza a base viva")
    a.add_argument("--ate", help="último dia a carregar (AAAA-MM-DD); padrão: ontem em São Paulo")
    a.add_argument("--relatorios", choices=["novos", "tudo", "nenhum"], default="novos")
    a.add_argument("--manter-sqlite", action="store_true", help="deixa o arquivo .sqlite aberto além do .zip")
    x = a.parse_args()
    agora = dt.datetime.now(SP)
    fim = dt.date.fromisoformat(x.ate) if x.ate else agora.date() - dt.timedelta(days=1)
    t0, log = time.time(), []

    b = Base(fim, log)
    val = validacoes.executar(b)
    reprovadas = val[val["status"] == "reprovado"]
    if len(reprovadas):
        print("Publicação bloqueada:")
        print(reprovadas[["regra_id", "regra", "resultado"]].to_string(index=False))
        sys.exit(1)

    logs = _anterior("log_execucoes")
    passado, base_ant = _historico(logs, b.t["fato_vendas"])
    if passado == "revisado":
        log.append(("aviso", "O passado mudou em relação à última rodada (premissa editada ou fonte revisada)."))
    desde = base_ant if base_ant is not None and base_ant < pd.Timestamp(fim) else pd.Timestamp(fim) - pd.Timedelta(days=1)

    feitos, atas, selo = (0, pd.DataFrame(), b.cad.p["empresa"]["selo"]) if x.relatorios == "nenhum" else relatorios(b, val, x.relatorios)

    meta = {"empresa": b.cad.p["empresa"]["nome"], "aviso": selo, "data_base": str(fim), "gerado_em": agora.isoformat(timespec="minutes"),
            "validacao": f"{(val['status'] == 'aprovado').sum()} de {len(val)} regras aprovadas"}
    try:
        painel_executivo.gerar(b.t, b.cad, meta)
    except Exception as e:  # a base do dia sai mesmo se o painel falhar: a página fica com o último dia bom e a rotina avisa
        log.append(("aviso", f"O painel executivo não atualizou ({type(e).__name__}: {e})."))

    rodada = agora.strftime("%Y-%m-%d %H:%M")
    avisos = "; ".join(m for _, m in log) or "nenhum"
    nova = pd.DataFrame([{"rodada": rodada, "data_base": str(fim), "dias_novos": len(pd.date_range(b.ini_pub, fim)) if base_ant is None else max((pd.Timestamp(fim) - base_ant).days, 0),
                          "linhas_de_venda": len(b.t["fato_vendas"]), "passado": passado, "avisos": avisos,
                          "assinatura": validacoes.assinatura(b.t["fato_vendas"], pd.Timestamp(fim)), "segundos": round(time.time() - t0, 1)}])
    b.t["log_execucoes"] = pd.concat([logs, nova], ignore_index=True).drop_duplicates(["rodada", "data_base"], keep="last")
    v = val.drop(columns="gravidade").assign(rodada=rodada, data_base=str(fim))[["rodada", "data_base", "regra_id", "agente_id", "regra", "resultado", "criterio", "status"]]
    b.t["log_validacoes"] = pd.concat([_anterior("log_validacoes"), v], ignore_index=True).drop_duplicates(["rodada", "regra_id"], keep="last")
    ant = _anterior("log_reunioes")
    novas = pd.concat([montagem.linhas(), atas], ignore_index=True)
    for c in ("data_reuniao", "prazo"):
        novas[c] = pd.to_datetime(novas[c]).dt.strftime("%Y-%m-%d")
    if len(ant):
        ant = ant[~ant["ata_id"].isin(novas["ata_id"])]                # a ata refeita substitui a antiga inteira
    r = pd.concat([ant, novas], ignore_index=True).drop_duplicates(["ata_id", "item"], keep="last")
    b.t["log_reunioes"] = r.sort_values(["data_reuniao", "ata_id", "item"], ignore_index=True)

    publicar.tabelas(b.t, desde)
    publicar.painel(b, b.t["fato_vendas"], meta)
    publicar.sqlite(b.t)
    if not x.manter_sqlite:
        publicar.limpar_sqlite()
    sem = publicar.catalogo(b.t, meta)
    if x.relatorios != "nenhum":
        indice(selo, pd.Timestamp(fim))

    k = b.t["fato_kpi_diario"]
    k = k[k["data"] == pd.Timestamp(fim)].set_index("kpi_id")["valor"]
    resumo = [f"Base atualizada até {fim:%d/%m/%Y} em {time.time() - t0:.0f} s", f"{meta['validacao']}, passado {passado}", f"{len(b.t['fato_vendas']):,} linhas de venda, {feitos} relatórios escritos".replace(",", ".", 1),
              f"Receita do dia: R$ {k['K01'] / 1e6:.1f} mi, DCM do mês: {k['K04']:.1%}, caixa: R$ {k['K07'] / 1e9:.2f} bi".replace(".", ","), f"Avisos: {avisos}"]
    if sem:
        resumo.append("Colunas sem descrição: " + ", ".join(sorted(set(sem))))
    print("\n".join(resumo))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Base viva\n\n" + "\n".join(f"* {z}" for z in resumo) + "\n")


if __name__ == "__main__":
    main()
