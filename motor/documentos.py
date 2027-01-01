"""Escreve os documentos que nascem do cadastro de agentes: organograma, fichas para o Claude Code e livro de atas.

    python -m motor.documentos
"""
import tomllib

from . import montagem
from .config import CONFIG, RAIZ


def agentes():
    with open(CONFIG / "agentes.toml", "rb") as f:
        return tomllib.load(f)["agente"]


FICHA = """---
name: {arquivo}
description: {nome} da base viva de linha branca. Use para perguntas, análises e validações sobre {tema}.
tools: Read, Bash, Grep, Glob
---

Você é o agente **{nome}** ({id}) da estrutura de finanças da base viva. Reporta a {chefe}. Quem confere o seu trabalho: {valida}.

**Missão.** {missao}

**O que você acompanha**

{acompanha}

**O que você entrega**

{entrega}

**Onde estão os seus números.** {tabelas}. O significado de cada coluna está em `dados/DICIONARIO.md` e `dados/json/catalogo.json`. Leia com pandas (`dados/parquet/*.parquet`) ou SQL (`dados/base_viva.sqlite.zip`). Se a pasta `dados/` estiver vazia, rode `python atualizar.py`.

{avalia}**Como responder**

1. Rode a consulta antes de falar. Todo número vem com a tabela de onde saiu e o período.
2. Compare com o orçado e com o ano anterior. Diga a causa, não só a diferença.
3. Termine com uma decisão sugerida, um dono e um prazo.
4. Se faltar dado ou se uma regra de `log_validacoes` estiver reprovada, diga isso antes da conclusão.
5. Não aprove o próprio número: chame {valida}.

**Regras da casa.** Português do Brasil, frases curtas. Nunca use travessão nem hífen como separador. Os valores são fictícios: todo material que sair daqui leva esse aviso.
"""

TEMA = {"A01": "resultado, caixa, prioridades e decisões", "A02": "fechamento, P&L, balanço, provisões e SG&A", "A03": "orçamento, projeção e ponte de margem",
        "A04": "caixa, dívida, crédito e cobrança", "A05": "dólar, commodities e custo de materiais", "A06": "impostos sobre vendas e reforma tributária",
        "A07": "custo por produto, frete, garantia e estoque", "A08": "receita e margem por produto, marca, canal, cliente e estado", "A09": "tabelas, conectores e rotina de atualização",
        "A10": "controles, reprodutibilidade e qualidade da base", "A11": "a leitura executiva do painel e as decisões do ano", "A12": "a coerência entre P&L, orçamento, ponte, balanço e caixa",
        "A13": "onde crescer com margem: produto, cliente, canal e estado", "A14": "clareza, identidade visual e uso de marca, foto e ícone"}


def main():
    ags = agentes()
    nome = {a["id"]: a["nome"] for a in ags}
    for x in ("Comitê Financeiro", "Presidência"):
        nome[x] = x
    pasta = RAIZ / ".claude" / "agents"
    pasta.mkdir(parents=True, exist_ok=True)
    for a in ags:
        (pasta / f"{a['arquivo']}.md").write_text(FICHA.format(
            arquivo=a["arquivo"], nome=a["nome"], id=a["id"], tema=TEMA[a["id"]], chefe=nome[a["reporta"]], valida=nome[a["valida"]], missao=a["missao"],
            acompanha="\n".join(f"* {x}" for x in a["acompanha"]), entrega="\n".join(f"* {x}" for x in a["entrega"]),
            avalia="**O que você cobra de um painel**\n\n" + "\n".join(f"* {x}" for x in a["avalia"]) + "\n\n" if a.get("avalia") else "",
            tabelas=", ".join(f"`{x}`" for x in a["tabelas"])), encoding="utf-8")

    o = ["# Estrutura de finanças: 10 agentes e 4 executivos\n\n> Valores fictícios, gerados por simulação para portfólio.\n",
         "Dez agentes produzem e conferem os números. CFO, VP de Controladoria e FP&A, Executivo de Commercial Finance e Head de Marketing e Comunicação Interna avaliam o que é publicado. "
         "A auditoria responde direto ao comitê. O desenho segue o que é público sobre a companhia: três fábricas (Joinville, Rio Claro e Manaus), "
         "sede em São Paulo, comitê financeiro e demonstrações no padrão da CVM.\n",
         "```mermaid\nflowchart TD\n  CF[\"Comitê Financeiro\"] --> A11\n  CF -.-> A10\n  PR[\"Presidência\"] --> A14"]
    for a in ags:
        o.append(f"  {a['id']}[\"{a['nome'].replace('&', '#amp;')}\"]")
    for a in ags:
        if a["reporta"] not in ("Comitê Financeiro", "Presidência"):
            o.append(f"  {a['reporta']} --> {a['id']}")
    o.append("```\n\n## Quem faz o quê\n\n| Agente | Reporta a | Missão | Entrega | Cadência | Quem confere |\n|---|---|---|---|---|---|")
    for a in ags:
        o.append(f"| {a['nome']} | {nome[a['reporta']]} | {a['missao']} | {'; '.join(a['entrega'])} | {a['cadencia']} | {nome[a['valida']]} |")
    o.append((RAIZ / "governanca" / "rituais.md").read_text(encoding="utf-8"))
    (RAIZ / "governanca" / "estrutura.md").write_text("\n".join(o) + "\n", encoding="utf-8")
    if montagem.ler():
        (RAIZ / "governanca" / "atas").mkdir(exist_ok=True)
        (RAIZ / "governanca" / "atas" / "livro-de-atas.md").write_text(montagem.markdown(nome), encoding="utf-8")
    print(f"{len(ags)} fichas de agente, estrutura e {len(montagem.ler())} atas escritas")


if __name__ == "__main__":
    main()
