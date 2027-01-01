#!/usr/bin/env python3
"""Ordem pública de mais vendidos: quais produtos puxam o volume de verdade.

    python ferramentas/ranking.py             lê as lojas e grava config/ranking_publico.csv
    python ferramentas/ranking.py --aplicar   também atualiza a coluna "peso" de config/produtos.csv

De onde vem. Seis lojas publicam o catálogo ordenado por mais vendidos: as oficiais (Brastemp e Consul), Compra Certa,
Bemol, Quero-Quero e Webcontinental. O Mercado Livre não permite leitura automática: a posição e a faixa de vendas que
aparecem na busca foram anotadas à mão em SINAL_ML.

Como vira peso. Cada posição vale 1 / (posição + 6) ^ 0,95: o primeiro vende muito e a cauda é longa. Modelos fora do
cadastro entram no produto mais próximo (mesma marca, tipo e capacidade). O sinal público pesa 60% e a premissa anterior
40%. Em ar-condicionado o sinal pesa 20%, porque em janeiro o split esgota e a ordem da loja engana.
Aplicar muda o passado inteiro da base: rode python testes/teste_passado_imutavel.py e diga isso no commit.
"""
import argparse
import collections
import csv
import datetime as dt
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request

CONFIG = pathlib.Path(__file__).resolve().parent.parent / "config"
LOJAS = {  # loja: (buscas, peso)
    "brastemp": ([""], 1.0), "consul": ([""], 1.0), "compracerta": (["brastemp", "consul"], 0.9), "bemol": (["consul"], 0.6),
    "queroquero": (["brastemp", "consul"], 0.8), "webcontinental": (["brastemp", "consul"], 0.8)}
SINAL_ML = {  # lido em 01/01/2027
    "BRM46": ("1º em geladeiras, mais de 10 mil vendidos", 2.4), "CRD37": ("5º em geladeiras, mais de 10 mil vendidos", 2.2), "CRM44": ("mais de 5 mil avaliações", 2.0),
    "CRM50": ("6º em geladeiras", 1.2), "CRM40": ("6º em geladeiras", 1.1), "CRB36": ("mais de mil vendidos", 1.2), "CRM56": ("mais vendido na loja Zema", 1.3),
    "CWM12": ("2º em lavadoras, mais de 10 mil vendidos", 2.4), "CWH13": ("13 kg, mais de 5 mil vendidos", 1.8), "CWN14": ("15 kg, mais de 5 mil vendidos", 1.5), "CWN16": ("mais vendido na loja Zema", 1.5),
    "BWF14": ("13 kg, mais de 5 mil vendidos", 2.0), "BWF16": ("16 kg, mais de 5 mil vendidos", 2.2), "BWF18": ("mais vendido na loja Zema", 1.4),
    "BFO4N": ("mais vendido em fogões Brastemp", 2.4), "BFS5N": ("mais vendido em fogões 5 bocas", 2.4), "BDS75": ("mais vendido em cooktops", 2.0),
    "BMS46": ("mais vendido em micro-ondas", 2.4), "BLF08": ("mais vendido em lava-louças 8 serviços", 2.4), "CBK12": ("mais vendido em split Consul", 2.4), "CBK09": ("mais vendido em split Consul 9.000 BTU", 2.0)}
# modelo lido na loja -> produto do cadastro
FAMILIA = [(re.compile(r"(?<![A-Z0-9])" + a), b) for a, b in [
    ("BRM4[2-6]", "BRM46"), ("BRM5[12]", "BRM52"), ("BRM(5[3-9]|60)", "BRM60"), ("BRM6[1-9]", "BRM62"), (r"BRE(5\d|66)", "BRE66"), (r"BRE(68|8\d?)", "BRE68"), (r"BRO7\d", "BRO78"), (r"BRO8\d", "BRO88"),
    ("BV[RG]", "BVR28"), ("BRA0", "BRA08"), (r"CR[AC]3\d", "CRA30"), ("CRB36", "CRB36"), ("CRB39", "CRB39"), ("CRD", "CRD37"), (r"CRM(3\d|40)", "CRM40"), ("CRM4[1-9]", "CRM44"), ("CRM5[0-2]", "CRM50"),
    ("CRM5[3-9]", "CRM56"), ("CRE", "CRE45"), ("CHA", "CHA31"), ("CHB", "CHB53"), ("CVU(18|20|26)", "CVU20"), ("CVU30", "CVU30"), (r"CRC0\d", "CRC08"), (r"CR[CA]1\d", "CRC12"),
    ("BWD", "BWD16"), ("BWY", "BWY16"), ("BW17L", "BW17L"), ("BWR|BW[FKMTJ]12", "BWR12"), ("BW[FKMTJ]1[34]", "BWF14"), ("BW[FKMTJQ]1[56]", "BWF16"), ("BW[FKMT]1[78]", "BWF18"), ("BN[FOQX]", "BNF12"),
    ("BSI", "BSI10"), ("BSR", "BSR10"), ("CW[BEM]0?9", "CWM09"), ("CW[BEH]10", "CWB10"), ("CW[MEHK]12", "CWM12"), ("CW[HNLK]13", "CWH13"), ("CW[NHKL]1[45]", "CWN14"), ("CW[NKLH]16", "CWN16"), ("CW[KNL]1[78]", "CWK18"),
    ("BF[O0]4", "BFO4N"), ("BFS5", "BFS5N"), ("BFS6", "BFS6N"), ("BFD", "BFD5N"), (r"BY[OT]\d", "BYO4E"), ("BYS", "BYS5P"), ("BD[DSKTE]?6[0-2]", "BDS62"), ("BD[DSKTE]?7[56]", "BDS75"), ("BDJ", "BDJ60"),
    (r"BOA\d", "BOA84"), (r"BO[BC2]\d", "BOB84"), (r"BA[IVTPFE]\d", "BAI91"), ("CF[O0]4T?V", "CFO4V"), ("CF[O0]4", "CFO4N"), ("CFS5V", "CFS5V"), ("CFS5", "CFS5N"), ("CFS6", "CFS6N"), ("CD060", "CD060"), ("CD075", "CD075"),
    (r"CO[B0]\d", "COB84"), ("CA060", "CA060"), ("CA[P0]90", "CAP90"), (r"BMS2\d", "BMS23"), (r"BMS4\d", "BMS46"), ("BM[GX]", "BMG45"), ("BMJ", "BMJ38"), ("BMC", "BMC29"), ("BM146|BMO", "BM146"),
    (r"CMS[23]\d", "CMS23"), (r"CMS4\d", "CMS46"), ("CMA", "CMA20"), ("CM146", "CM146"), ("BLF08", "BLF08"), ("BL[FB]10", "BLF10"), ("BLF(12|45)", "BLF45"), ("BL[FB](14|60|61)", "BLF61"), ("BLF62", "BLF62"),
    ("CB[FGKN]09", "CBK09"), ("CB[FGKNL]12", "CBK12"), ("CB[FGKN]18", "CBK18"), ("CB[FGKN]2[24]", "CBK22"), ("CB[RMQJ](09|12)", "CBR12"), ("CC[BIFKN]07", "CCK07"), ("CC[BIFN]10", "CCN10")]]
PECA = re.compile(r"GARANTIA|INSTALA|^KIT|COMBO|PARA (GELADEIRA|FOG|M[ÁA]QUINA|REFRIG|LAVADORA|FREEZER|MICRO)")


def le(loja, busca, ate=300):
    itens = []
    for i in range(0, ate, 50):
        q = {"O": "OrderByTopSaleDESC", "_from": i, "_to": i + 49, **({"ft": busca} if busca else {})}
        r = urllib.request.Request(f"https://www.{loja}.com.br/api/catalog_system/pub/products/search?{urllib.parse.urlencode(q)}", headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=40) as f:
                pagina = json.load(f)
        except Exception as e:                              # loja fora do ar: segue com as outras
            print(f"  {loja} {busca}: {type(e).__name__}")
            break
        itens += [(p.get("productReference") or "", p["productName"], (p.get("categories") or [""])[0]) for p in pagina]
        if len(pagina) < 50:
            break
        time.sleep(0.4)
    return itens


def produto(ref, nome, cat):
    t = f"{ref} {nome}".upper().replace("_OUT", "")
    if PECA.search(t) or "eças" in cat:
        return None
    return next((s for r, s in FAMILIA if r.search(t)), None)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--aplicar", action="store_true")
    x = a.parse_args()
    with open(CONFIG / "produtos.csv", encoding="utf-8") as f:
        prod = list(csv.DictReader(f))
    nota, pos = collections.defaultdict(float), collections.defaultdict(dict)
    for loja, (buscas, peso) in LOJAS.items():
        for b in buscas:
            r, conta = 0, collections.defaultdict(float)
            for item in le(loja, b):
                s = produto(*item)
                if s:
                    r += 1
                    conta[s] += 1 / (r + 6) ** 0.95
                    pos[s].setdefault(loja, r)
            total = sum(conta.values()) or 1
            for s, v in conta.items():
                nota[s] += peso * v / total
        print(f"{loja}: {sum(loja in p for p in pos.values())} produtos do cadastro encontrados")
    saida, novo = [], {}
    for cat, marca in dict.fromkeys((p["categoria"], p["marca"]) for p in prod):
        g = [p for p in prod if (p["categoria"], p["marca"]) == (cat, marca)]
        if cat == "Peças de reposição" or not any(nota[p["sku"]] for p in g):
            continue
        k = 0.2 if cat == "Air treatment" else 0.6
        antes = [float(p["peso"]) / float(p["preco_consumidor"]) for p in g]
        piso = 0.15 * min(nota[p["sku"]] for p in g if nota[p["sku"]])
        un = [((nota[p["sku"]] + piso) * SINAL_ML.get(p["sku"], ("", 1.0))[1]) ** k * (z / sum(antes)) ** (1 - k) for p, z in zip(g, antes)]
        rec = [u * float(p["preco_consumidor"]) for u, p in zip(un, g)]
        for p, u, v in zip(g, un, rec):
            novo[p["sku"]] = sum(float(z["peso"]) for z in g) * v / sum(rec)
            saida.append([p["sku"], cat, marca, f"{u / sum(un):.4f}", *[pos[p["sku"]].get(l, "") for l in LOJAS], SINAL_ML.get(p["sku"], ("",))[0], dt.date.today().isoformat()])
    with open(CONFIG / "ranking_publico.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sku", "categoria", "marca", "parte_das_unidades_na_marca", *[f"posicao_{l}" for l in LOJAS], "mercado_livre", "lido_em"])
        w.writerows(saida)
    if x.aplicar:
        for p in prod:
            if p["sku"] in novo:
                p["peso"] = f"{novo[p['sku']]:.1f}"
        with open(CONFIG / "produtos.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, prod[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(prod)
    print(f"{len(saida)} produtos em config/ranking_publico.csv{', pesos aplicados' if x.aplicar else ''}")


if __name__ == "__main__":
    main()
