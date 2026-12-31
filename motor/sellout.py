"""Venda do varejo ao consumidor (estimada) e estoque no canal, por semana."""
import numpy as np
import pandas as pd

CANAIS = ["Varejo nacional", "Varejo regional", "Marketplace"]
META_SEMANAS = 7.0


def calcular(cad, cal, dem, v, i_ini, i_fim):
    N = i_fim + 1
    semente = cad.p["motor"]["semente"]
    canal = cad.clientes["canal"].to_numpy()[v["k"].to_numpy()]
    marca = cad.produtos["marca"].to_numpy()[v["s"].to_numpy()]
    dow = cal["dia_semana"].to_numpy()[:N]
    fer = (cal["feriado"].to_numpy()[:N] != "")
    peso = np.array([0.88, 0.90, 0.92, 0.95, 1.10, 1.45, 0.80])[dow] * np.where(fer, 0.7, 1.0)
    linhas = []
    for c, nome in enumerate(cad.nomes_cat):
        for mi, m in enumerate(("Brastemp", "Consul")):
            for ci, cn in enumerate(CANAIS):
                f = (v["c"].to_numpy() == c) & (marca == m) & (canal == cn)
                if not f.any():
                    continue
                entra = np.bincount(v["i_dia"].to_numpy()[f], v["quantidade"].to_numpy()[f], minlength=N).astype(float)
                curva = (dem.consumo_digital if cn == "Marketplace" else dem.consumo_loja)[:N, c] * peso
                rng = np.random.default_rng([semente, 31, c, mi, ci])
                ruido = np.exp(rng.normal(0, 0.05, 6000))[:N]                 # sorteio fixo por dia corrido
                ac_e, ac_c = np.cumsum(entra), np.cumsum(curva)
                sai, est = np.zeros(N), np.zeros(N)
                saldo = entra[:120].mean() * 7 * META_SEMANAS
                for d in range(N):
                    a = max(0, d - 365)
                    if d < 120:
                        nivel = entra[:120].mean() / curva[:120].mean()
                    else:
                        nivel = (ac_e[d] - (ac_e[a] if a else 0)) / (ac_c[d] - (ac_c[a] if a else 0))
                    ritmo = max(nivel * curva[max(0, d - 27): d + 1].mean(), 1e-9)
                    cobertura = saldo / (ritmo * 7)
                    # pouco estoque na loja: falta modelo e cor, a venda cai antes de zerar. Muito estoque: a rede faz oferta
                    freio = np.clip((cobertura / META_SEMANAS) ** 0.55, 0.10, 1.30)
                    sai[d] = min(nivel * curva[d] * ruido[d] * freio, 0.5 * (saldo + entra[d]))
                    saldo += entra[d] - sai[d]
                    est[d] = saldo
                t = pd.DataFrame({"i_dia": np.arange(N), "entrada": entra, "saida": sai, "estoque": est})
                t["semana_iso"] = cal["semana_iso"].to_numpy()[:N]
                t["data"] = cal["data"].to_numpy()[:N]
                t = t[t["i_dia"] >= i_ini]
                g = t.groupby("semana_iso", sort=False).agg(semana_inicio=("data", "min"), dias=("data", "size"),
                                                            venda_ao_varejo_un=("entrada", "sum"),
                                                            venda_ao_consumidor_un=("saida", "sum"),
                                                            estoque_no_canal_un=("estoque", "last")).reset_index()
                media4 = g["venda_ao_consumidor_un"].rolling(4, min_periods=1).mean()
                g["semanas_de_estoque"] = (g["estoque_no_canal_un"] / media4.clip(lower=1)).round(1)
                g.insert(2, "categoria", nome)
                g.insert(3, "marca", m)
                g.insert(4, "canal", cn)
                linhas.append(g)
    s = pd.concat(linhas, ignore_index=True)
    for col in ("venda_ao_varejo_un", "venda_ao_consumidor_un", "estoque_no_canal_un"):
        s[col] = s[col].round().astype(int)
    s["semana_completa"] = (s["dias"] == 7).astype(int)
    return s.drop(columns="dias").sort_values(["semana_inicio", "categoria", "marca", "canal"]).reset_index(drop=True)
