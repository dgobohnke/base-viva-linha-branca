"""Monta um relatório uma vez e escreve em HTML (para ler no celular) e em Markdown (para o GitHub)."""
import html

MENOS = "\u2212"

CSS = """
:root{color-scheme:light dark;--fundo:#f6f6f4;--folha:#ffffff;--tinta:#191919;--tinta2:#5f5f5f;--linha:#e3e3df;--serie:#257de0;--apoio:#9a9a95;
--mais:#257de0;--menos:#dc3c3d;--total:#6f6f6a;--ok:#0aac23;--atencao:#fbb315;--fora:#dc3c3d;--selo:#fff4d6;--selo-tinta:#5c4300;--sombra:rgba(0,0,0,.16)}
@media (prefers-color-scheme:dark){:root{--fundo:#111111;--folha:#191919;--tinta:#efefef;--tinta2:#a3a3a3;--linha:#333333;--serie:#338ced;--apoio:#7d7d79;
--mais:#338ced;--menos:#eb6263;--total:#9c9c97;--selo:#3a2f10;--selo-tinta:#f4dc9a;--sombra:rgba(255,255,255,.18)}}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--tinta);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:860px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:24px;line-height:1.2;margin:4px 0 4px;letter-spacing:-.01em;text-wrap:balance}h2{font-size:17px;margin:28px 0 8px}
.sub{color:var(--tinta2);margin:0 0 12px}.selo{background:var(--selo);color:var(--selo-tinta);border-radius:8px;padding:8px 12px;font-size:13px;margin:0 0 18px}
.frase{font-size:17px;line-height:1.45;margin:0 0 18px}
.cartoes{display:grid;grid-template-columns:repeat(auto-fit,minmax(148px,1fr));gap:10px;margin:0 0 8px}
.cartao{background:var(--folha);border:1px solid var(--linha);border-radius:10px;padding:12px}
.cartao .r{color:var(--tinta2);font-size:13px}.cartao .v{font-size:22px;font-weight:600;line-height:1.25;margin:2px 0}.cartao .d{font-size:13px;color:var(--tinta2)}
.bloco{background:var(--folha);border:1px solid var(--linha);border-radius:10px;padding:14px;margin:0 0 12px}
.rola{overflow-x:auto;-webkit-overflow-scrolling:touch;background:linear-gradient(to left,var(--folha) 35%,transparent) right/36px 100% no-repeat local,linear-gradient(to left,var(--sombra),transparent) right/14px 100% no-repeat scroll}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:6px 8px;border-bottom:1px solid var(--linha);text-align:right;white-space:nowrap}th{color:var(--tinta2);font-weight:500;font-size:13px;white-space:normal;vertical-align:bottom;min-width:58px}
th:first-child,td:first-child{text-align:left;white-space:normal;min-width:138px;padding-left:0;position:sticky;left:0;background:var(--folha)}tr:last-child td{border-bottom:0}
tr.f td{font-weight:600}td.t,th.t{text-align:left;white-space:normal;min-width:150px}
.nota{color:var(--tinta2);font-size:13px;margin:8px 0 0}.farol{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.farol i{width:9px;height:9px;border-radius:50%;display:inline-block}ul{margin:6px 0 0;padding-left:20px}li{margin:6px 0}
svg{display:block;width:100%;height:auto;overflow:visible}svg text{fill:var(--tinta2);font-size:12px}svg text.forte{fill:var(--tinta);font-weight:600}
.cel{display:none}@media (max-width:620px){.cel{display:block}.tela{display:none}th,td{padding:6px 5px}table{font-size:13.5px}th:first-child,td:first-child{min-width:108px}}
.peq{display:flex;align-items:baseline;white-space:normal;font-size:12.5px;color:var(--tinta2)}.peq i{flex:none}
.item{padding:12px 0;border-bottom:1px solid var(--linha)}.item:first-child{padding-top:0}.item:last-child{border-bottom:0;padding-bottom:0}.item p{margin:2px 0 0}.item .q{color:var(--tinta2);font-size:13px}
.legenda{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--tinta2);margin:0 0 6px}.legenda b{display:inline-block;width:16px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}
.dica{position:fixed;pointer-events:none;background:var(--tinta);color:var(--folha);padding:6px 10px;border-radius:8px;font-size:13px;opacity:0;transition:opacity .1s;z-index:9;max-width:240px}
.alvo{fill:transparent;cursor:default;outline:none}.alvo:focus-visible{stroke:var(--tinta2);stroke-width:1.5}
footer{color:var(--tinta2);font-size:13px;margin-top:28px}
"""

JS = """
(function(){var d=document.createElement('div');d.className='dica';d.setAttribute('role','status');document.body.appendChild(d);
function m(e){var t=e.target.closest('[data-t]');if(!t){d.style.opacity=0;return}d.textContent=t.getAttribute('data-t');d.style.opacity=1;
var r=t.getBoundingClientRect(),x=e.clientX||r.left+r.width/2,y=e.clientY||r.top;var w=d.offsetWidth;
d.style.left=Math.max(8,Math.min(innerWidth-w-8,x-w/2))+'px';d.style.top=Math.max(8,y-d.offsetHeight-14)+'px'}
document.addEventListener('pointermove',m);document.addEventListener('pointerdown',m);document.addEventListener('focusin',m);
document.addEventListener('scroll',function(){d.style.opacity=0},{passive:true})})();
"""


# ---------- números em português ----------
def num(v, casas=0, sinal=False):
    s = f"{abs(v):,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    zero = float(f"{abs(v):.{casas}f}") == 0
    if v < 0 and not zero:
        return MENOS + s
    return ("+" + s) if sinal and not zero else s


def brl(v, casas=None, sinal=False):
    a = abs(v)
    pref = (MENOS if v < 0 else "+" if sinal and v > 0 else "") + "R$ "
    if a >= 999.5e6:
        return pref + num(a / 1e9, 2 if casas is None else casas) + " bi"
    if a >= 999.5e3:
        return pref + num(a / 1e6, 1 if casas is None else casas) + " mi"
    if a >= 1e3:
        return pref + num(a / 1e3, 0) + " mil"
    return pref + num(a, 0)


def mi(v, casas=1, sinal=False):
    return num(v / 1e6, casas, sinal)


def pct(v, casas=1, sinal=False):
    return num(v * 100, casas, sinal) + "%"


def pp(v, casas=1):
    return num(v * 100, casas, True) + " p.p."


FAROL = {"verde": ("No alvo", "var(--ok)"), "amarelo": ("Atenção", "var(--atencao)"), "vermelho": ("Fora do alvo", "var(--fora)"),
         "informativo": ("Acompanhar", "var(--apoio)")}


def _e(x):
    return html.escape(str(x), quote=True)


class Pagina:
    def __init__(self, titulo, subtitulo, selo):
        self.titulo, self.subtitulo, self.selo = titulo, subtitulo, selo
        self.h, self.m = [], []

    def secao(self, titulo):
        self.h.append(f"<h2>{_e(titulo)}</h2>")
        self.m.append(f"\n## {titulo}\n")

    def frase(self, texto):
        self.h.append(f'<p class="frase">{_e(texto)}</p>')
        self.m.append(texto + "\n")

    def nota(self, texto):
        self.h.append(f'<p class="nota">{_e(texto)}</p>')
        self.m.append(f"\n{texto}\n")

    def cartoes(self, itens):
        """itens: (rótulo, valor, complemento, farol ou None)"""
        c = []
        for r, v, d, f in itens:
            comp = _e(d)
            if f and f in FAROL:
                n, cor = FAROL[f]
                comp = f'<span class="farol"><i style="background:{cor}"></i>{_e(n)}</span><br>{comp}'
            c.append(f'<div class="cartao"><div class="r">{_e(r)}</div><div class="v">{_e(v)}</div><div class="d">{comp}</div></div>')
        self.h.append('<div class="cartoes">' + "".join(c) + "</div>")
        self.m.append("| Indicador | Valor | Leitura |\n|---|---|---|\n" + "\n".join(
            f"| {r} | {v} | {(FAROL[f][0] + ': ') if f in FAROL else ''}{d} |" for r, v, d, f in itens) + "\n")

    def tabela(self, colunas, linhas, fortes=(), texto=(), nota=None):
        """colunas: nomes. linhas: listas de textos. fortes: índices de linhas em destaque. texto: colunas alinhadas à esquerda."""
        def cel(x, i, tag):
            cls = ' class="t"' if i in texto else ""
            if isinstance(x, tuple) and x[0] == "farol":
                n, cor = FAROL[x[1]]
                return f'<{tag}{cls}><span class="farol"><i style="background:{cor}"></i>{n}</span></{tag}>'
            return f"<{tag}{cls}>{_e(x)}</{tag}>"
        cab = "".join(cel(c, i, "th") for i, c in enumerate(colunas))
        corpo = "".join(f'<tr{" class=f" if j in fortes else ""}>' + "".join(cel(x, i, "td") for i, x in enumerate(l)) + "</tr>" for j, l in enumerate(linhas))
        n = f'<p class="nota">{_e(nota)}</p>' if nota else ""
        self.h.append(f'<div class="bloco"><div class="rola"><table><thead><tr>{cab}</tr></thead><tbody>{corpo}</tbody></table></div>{n}</div>')
        t = lambda x: FAROL[x[1]][0] if isinstance(x, tuple) else str(x).replace("|", "/")
        self.m.append("| " + " | ".join(colunas) + " |\n|" + "|".join("---" if i == 0 or i in texto else "---:" for i in range(len(colunas))) + "|\n" + "\n".join(
            "| " + " | ".join((f"**{t(x)}**" if j in fortes else t(x)) for x in l) + " |" for j, l in enumerate(linhas)) + "\n" + (f"\n{nota}\n" if nota else ""))

    def indicadores(self, itens):
        """itens: (indicador, hoje, referência, farol, dono). Na página, farol e dono ficam sob o nome, para caber no celular."""
        corpo = "".join(f'<tr><td>{_e(n)}<span class="farol peq"><i style="background:{FAROL[f][1]}"></i><span>{_e(FAROL[f][0])} · {_e(q)}</span></span></td><td>{_e(h)}</td><td>{_e(r)}</td></tr>'
                        for n, h, r, f, q in itens)
        self.h.append(f'<div class="bloco"><div class="rola"><table><thead><tr><th>Indicador</th><th>Hoje</th><th>Referência</th></tr></thead><tbody>{corpo}</tbody></table></div></div>')
        self.m.append("| Indicador | Hoje | Referência | Farol | Dono |\n|---|---:|---:|---|---|\n" + "\n".join(f"| {n} | {h} | {r} | {FAROL[f][0]} | {q} |" for n, h, r, f, q in itens) + "\n")

    def ata(self, itens):
        """itens: (tema, constatação, decisão, dono, prazo). Na página, um bloco por tema: a decisão nunca fica escondida."""
        self.h.append('<div class="bloco">' + "".join(f'<div class="item"><b>{_e(t)}</b><p>{_e(c)}</p><p><b>Decisão:</b> {_e(d)}</p><p class="q">{_e(q)} · até {_e(p)}</p></div>' for t, c, d, q, p in itens) + "</div>")
        self.m.append("| Tema | Constatação | Decisão | Dono | Prazo |\n|---|---|---|---|---|\n" + "\n".join("| " + " | ".join(str(x).replace("|", "/") for x in l) + " |" for l in itens) + "\n")

    def lista(self, itens):
        self.h.append('<div class="bloco"><ul>' + "".join(f"<li>{('<b>' + _e(a) + '.</b> ') if a else ''}{_e(b)}</li>" for a, b in itens) + "</ul></div>")
        self.m.append("\n".join(f"* {('**' + a + '.** ') if a else ''}{b}" for a, b in itens) + "\n")

    # ---------- gráficos ----------
    @staticmethod
    def _degraus(lo, hi, n=4):
        import math
        if hi <= lo:
            hi = lo + 1
        bruto = (hi - lo) / n
        mag = 10 ** math.floor(math.log10(bruto))
        passo = min((x * mag for x in (1, 2, 2.5, 5, 10) if x * mag >= bruto), default=10 * mag)
        ini = math.floor(lo / passo) * passo
        out = [ini]
        while out[-1] < hi - 1e-9:
            out.append(out[-1] + passo)
        return out

    def linhas(self, titulo, rotulos, series, formato, zero=True):
        """series: [(nome, valores, papel)], papel 'real' (azul) ou 'apoio' (cinza)."""
        def desenha(W, H, classe, marcas):
            L, R, T, B = 44, 14, 12, 26
            todos = [v for _, vs, _ in series for v in vs if v is not None]
            deg = self._degraus(min(0, min(todos)) if zero else min(todos), max(todos))
            lo, hi = deg[0], deg[-1]
            n = len(rotulos)
            X = lambda i: L + (W - L - R) * (i / max(n - 1, 1))
            Y = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo))
            s = [f'<svg class="{classe}" viewBox="0 0 {W} {H}" role="img" aria-label="{_e(titulo)}">']
            for g in deg:
                s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="var(--linha)"/><text x="{L - 8}" y="{Y(g) + 4:.1f}" text-anchor="end">{formato(g)}</text>')
            passo = max(1, round(n / marcas))
            for i in range(0, n, passo):
                if i == 0 or n - 1 - i >= passo * 0.7:
                    s.append(f'<text x="{X(i):.1f}" y="{H - 6}" text-anchor="{"start" if i == 0 else "middle"}">{_e(rotulos[i])}</text>')
            s.append(f'<text x="{X(n - 1):.1f}" y="{H - 6}" text-anchor="end">{_e(rotulos[-1])}</text>')
            for nome, vs, papel in sorted(series, key=lambda z: z[2] == "real"):
                pts = [(X(i), Y(v)) for i, v in enumerate(vs) if v is not None]
                if not pts:
                    continue
                cor = "var(--serie)" if papel == "real" else "var(--apoio)"
                s.append('<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" fill="none" stroke="{cor}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
                x, y = pts[-1]
                s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{cor}" stroke="var(--folha)" stroke-width="2"/>')
            larg = (W - L - R) / max(n - 1, 1)
            for i in range(n):
                dica = rotulos[i] + ": " + " · ".join(f"{nome} {formato(vs[i])}" for nome, vs, _ in series if vs[i] is not None)
                s.append(f'<rect class="alvo" x="{X(i) - larg / 2:.1f}" y="{T}" width="{larg:.1f}" height="{H - T - B}" data-t="{_e(dica)}"/>')
            return "".join(s) + "</svg>"
        s = [desenha(350, 210, "cel", 4), desenha(780, 250, "tela", 8)]
        leg = "".join(f'<span><b style="background:{"var(--serie)" if p == "real" else "var(--apoio)"}"></b>{_e(nm)}</span>' for nm, _, p in series) if len(series) > 1 else ""
        self.h.append(f'<div class="bloco"><div class="sub" style="margin:0 0 6px">{_e(titulo)}</div><div class="legenda">{leg}</div>{"".join(s)}</div>')
        ult = " · ".join(f"{nm}: {formato([v for v in vs if v is not None][-1])}" for nm, vs, _ in series if any(v is not None for v in vs))
        self.m.append(f"_{titulo}. Último ponto: {ult}._\n")

    def ponte(self, titulo, itens, formato):
        """itens: (nome, valor, 'total' ou 'passo'). Barras deitadas para caber no celular."""
        acum, faixas = 0.0, []
        for nome, v, tipo in itens:
            if tipo == "total":
                faixas.append((0.0, v))
                acum = v
            else:
                faixas.append((acum, acum + v))
                acum += v
        lo = min(0, min(min(a, b) for a, b in faixas))
        hi = max(max(a, b) for a, b in faixas)
        so_passos = [min(a, b) for (a, b), it in zip(faixas, itens) if it[2] != "total"]
        base = lo
        if lo >= 0 and so_passos and min(so_passos) > 0.55 * hi:     # aproxima para o passo aparecer; o corte é avisado
            base = min(so_passos + [v for _, v, t in itens if t == "total"]) * 0.90

        def desenha(W, L, R, classe):
            alt = 30
            H = alt * len(itens) + 6
            X = lambda v: L + (W - L - R) * ((max(v, base) - base) / ((hi - base) or 1))
            s = [f'<svg class="{classe}" viewBox="0 0 {W} {H}" role="img" aria-label="{_e(titulo)}">']
            for i, ((nome, v, tipo), (a, b)) in enumerate(zip(itens, faixas)):
                y = i * alt + 5
                x0, x1 = sorted((X(a), X(b)))
                cor = "var(--total)" if tipo == "total" else "var(--mais)" if v >= 0 else "var(--menos)"
                s.append(f'<text x="0" y="{y + 14}" class="{"forte" if tipo == "total" else ""}">{_e(nome)}</text>')
                s.append(f'<rect x="{x0:.1f}" y="{y}" width="{max(x1 - x0, 1.5):.1f}" height="18" rx="3" fill="{cor}"/>')
                txt = formato(v) if tipo == "total" else formato(v, True)
                s.append(f'<text x="{x1 + 6:.1f}" y="{y + 14}" class="forte">{txt}</text>')
                s.append(f'<rect class="alvo" x="0" y="{y - 4}" width="{W}" height="{alt - 2}" data-t="{_e(nome)}: {txt}"/>')
            return "".join(s) + "</svg>"
        s = [desenha(350, 168, 52, "cel"), desenha(780, 220, 84, "tela")]
        aviso = " (eixo cortado para mostrar os passos)" if base > 0 else ""
        self.h.append(f'<div class="bloco"><div class="sub" style="margin:0 0 8px">{_e(titulo + aviso)}</div>{"".join(s)}</div>')
        self.m.append(f"_{titulo}_\n\n| Efeito | R$ mi |\n|---|---:|\n" + "\n".join(f"| {'**' + n + '**' if t == 'total' else n} | {formato(v) if t == 'total' else formato(v, True)} |" for n, v, t in itens) + "\n")

    # ---------- saída ----------
    def html(self, rodape=""):
        return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f"<title>{_e(self.titulo)}</title><style>{CSS}</style></head><body><main><h1>{_e(self.titulo)}</h1><p class='sub'>{_e(self.subtitulo)}</p>"
                f'<p class="selo">{_e(self.selo)}</p>{"".join(self.h)}<footer>{_e(rodape)}</footer></main><script>{JS}</script></body></html>')

    def md(self, rodape=""):
        return f"# {self.titulo}\n\n{self.subtitulo}\n\n> {self.selo}\n\n" + "\n".join(self.m) + (f"\n{rodape}\n" if rodape else "")
