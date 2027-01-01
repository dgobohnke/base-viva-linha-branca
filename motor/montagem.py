"""Atas das reuniões de montagem da base: uma fonte só (governanca/reunioes_montagem.toml) para o arquivo, o log e o livro de atas."""
import tomllib

import pandas as pd

from .config import RAIZ

ARQ = RAIZ / "governanca" / "reunioes_montagem.toml"


def ler():
    if not ARQ.exists():
        return []
    with open(ARQ, "rb") as f:
        return tomllib.load(f)["reuniao"]


def linhas():
    out = []
    for r in ler():
        for n, d in enumerate(r["decisoes"], 1):
            out.append({"ata_id": r["id"], "data_reuniao": r["data"], "tipo": "Montagem", "item": n, "tema": r["tema"], "constatacao": r["evidencia"],
                        "decisao": d["texto"], "responsavel_id": d["dono"], "prazo": r["data"], "origem": "montagem"})
    return pd.DataFrame(out, columns=["ata_id", "data_reuniao", "tipo", "item", "tema", "constatacao", "decisao", "responsavel_id", "prazo", "origem"])


def markdown(nomes):
    """Livro de atas em Markdown. nomes: id do agente para nome."""
    o = ["# Livro de atas da montagem\n\nReuniões para decidir, testar e corrigir a base, conduzidas pelo Claude nos papéis dos agentes, a partir de 31/12/2026. "
         "Os números são os que a base mostrou em cada etapa. A auditoria da R13 foi feita por três agentes separados, que não participaram da montagem.\n\n"
         "> Valores da empresa são fictícios.\n"]
    for r in ler():
        o.append(f"\n## {r['id']} · {r['tema']}\n\n{r['data']:%d/%m/%Y} · {', '.join(nomes[x] for x in r['participantes'])}\n\n**Pauta.** {r['pauta']}\n\n"
                 f"**O que os números mostraram.** {r['evidencia']}\n")
        if r.get("debate"):
            o.append("\n**Debate.**\n\n" + "\n".join(f"* {nomes[f['agente']]}: {f['fala']}" for f in r["debate"]) + "\n")
        o.append("\n**Decisões.**\n\n" + "\n".join(f"* {d['texto']} (dono: {nomes[d['dono']]})" for d in r["decisoes"]) + "\n")
    return "\n".join(o)
