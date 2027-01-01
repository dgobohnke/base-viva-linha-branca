#!/usr/bin/env python3
"""Baixa a malha dos estados no IBGE e grava o desenho pronto em painel/mapa.json.

    python ferramentas/mapa.py

Só precisa rodar de novo se o IBGE mudar a malha. Projeção cônica equivalente (Albers) para a América do Sul:
preserva a área, então um estado não parece maior do que é.
"""
import json
import math
import pathlib
import urllib.request

URL = "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=UF"
UF = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI", 23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA",
      31: "MG", 32: "ES", 33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
LARGURA = 1000
L0, F0, F1, F2 = (math.radians(x) for x in (-54, -12, -2, -22))   # meridiano central, origem e paralelos padrão (IBGE)
N = (math.sin(F1) + math.sin(F2)) / 2
C = math.cos(F1) ** 2 + 2 * N * math.sin(F1)
R0 = math.sqrt(C - 2 * N * math.sin(F0)) / N


def proj(lon, lat):
    r, a = math.sqrt(C - 2 * N * math.sin(math.radians(lat))) / N, N * (math.radians(lon) - L0)
    return r * math.sin(a), -(R0 - r * math.cos(a))


def area(p):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) / 2


def centro(p):
    a = area(p)
    x = sum((x0 + x1) * (x0 * y1 - x1 * y0) for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) / (6 * a)
    y = sum((y0 + y1) * (x0 * y1 - x1 * y0) for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) / (6 * a)
    return x, y


def main():
    with urllib.request.urlopen(URL, timeout=60) as r:
        g = json.load(r)
    poli = {}
    for f in g["features"]:
        geo = f["geometry"]
        partes = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        # fora as ilhas oceânicas (Trindade, Noronha), que esticariam o mapa para dentro do Atlântico
        an = [[proj(*pt[:2]) for pt in anel] for parte in partes for anel in parte if max(pt[0] for pt in anel) < -34]
        poli[UF[int(f["properties"]["codarea"])]] = an
    xs = [x for a in poli.values() for p in a for x, _ in p]
    ys = [y for a in poli.values() for p in a for _, y in p]
    k, x0, y0 = LARGURA / (max(xs) - min(xs)), min(xs), min(ys)
    e = {}
    for uf, aneis in sorted(poli.items()):
        px = [[((x - x0) * k, (y - y0) * k) for x, y in p[:-1]] for p in aneis]
        px = [p for p in px if abs(area(p)) > 3]
        maior = max(px, key=lambda p: abs(area(p)))
        cx, cy = centro(maior)
        e[uf] = {"d": "".join("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in p) + "Z" for p in px), "c": [round(cx, 1), round(cy, 1)]}
    saida = pathlib.Path(__file__).resolve().parent.parent / "painel" / "mapa.json"
    saida.write_text(json.dumps({"fonte": "IBGE, malha das unidades da federação", "largura": LARGURA, "altura": round((max(ys) - y0) * k, 1), "uf": e}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(e)} estados, {saida.stat().st_size // 1024} KB, altura {(max(ys) - y0) * k:.0f}")


if __name__ == "__main__":
    main()
