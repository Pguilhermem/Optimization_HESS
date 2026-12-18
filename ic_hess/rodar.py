"""Experimento reprodutível de despacho de dois bancos fixos a 1 Hz."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
from .dados import ARQUIVOS, RAIZ, tratar
from .modelo import bancos, causal, offline


def resumo(p, bs, r):
    x = r["x"]
    cap = np.array([b.cap for b in bs])
    entrada = -np.minimum(x, 0).sum()/3600
    saida = np.maximum(x, 0).sum()/3600
    freio = -np.minimum(p, 0).sum()/3600
    bat, conv = (r[k].sum()/3600 for k in ("bat", "conv"))
    linha = dict(freio_kwh=freio, captada_kwh=entrada, rejeitada_kwh=freio-entrada,
                 tracao_kwh=saida, perda_bat_kwh=bat, perda_conv_kwh=conv,
                 residuo_kwh=entrada-saida-bat-conv,
                 retorno_pct=100*saida/freio if freio else np.nan)
    for i, b in enumerate(bs):
        linha.update({f"n{i+1}": b.n, f"litros{i+1}": b.litros,
                      f"irms_cel{i+1}_a": np.sqrt(np.mean(x[:, i]**2))*b.amp_kw,
                      f"ativo{i+1}_s": int((abs(x[:, i])>1e-6).sum()),
                      f"uso_janela{i+1}_pct": 100*np.ptp(r["e"][:, i])/cap[i],
                      f"deriva{i+1}_kwh": (r["e"][-1,i]-r["e"][0,i])/3600})
    return linha


def figura(df, pasta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = df[df.escala == df.escala.max()]
    fig, axs = plt.subplots(1, d.perfil.nunique(), squeeze=False, figsize=(10, 4),
                            sharey=True, layout="constrained")
    for ax, (nome, g) in zip(axs[0], d.groupby("perfil")):
        tab = g.pivot(index="f_lto", columns="ems", values="gap_pct")
        tab[["LPF","PROP","MIN_BAT","MIN"]].plot.bar(
            ax=ax, rot=0, color=["#993f25","#d59833","#486482","#00756b"], legend=False)
        ax.set(title=nome, xlabel="Fração de volume reservada à LTO")
        ax.grid(axis="y", alpha=.25)
        ax.set_axisbelow(True)
    axs[0,0].set_ylabel("Déficit de energia ante OPT (%)")
    axs[0,-1].legend(fontsize=8, ncol=2)
    fig.suptitle(f"Despacho no ciclo periódico • conversão paramétrica ×{d.escala.max():g}")
    fig.savefig(pasta/"comparacao.png", dpi=180)
    plt.close(fig)


def executar(config, dados, perfis, saida):
    pasta = saida
    cfg = json.loads(config.read_text(encoding="utf8"))
    pasta.mkdir(parents=True, exist_ok=False)
    meta = dict(config=cfg, python=platform.python_version(), scipy=scipy.__version__,
                numpy=np.__version__, pandas=pd.__version__, perfis={}, codigo={})
    for arq in Path(__file__).parent.glob("*.py"):
        meta["codigo"][arq.name] = hashlib.sha256(arq.read_bytes()).hexdigest()
    linhas = []
    for nome in perfis:
        arq = dados/ARQUIVOS[nome]
        bruto, n = tratar(pd.read_excel(arq, sheet_name="Log"))
        limite = cfg["barramento_kw"]
        if limite <= 0:
            raise ValueError("Limite do barramento deve ser positivo")
        p = np.clip(bruto, -limite, limite)
        meta["perfis"][nome] = dict(sha256=hashlib.sha256(arq.read_bytes()).hexdigest(),
                                    segundos=len(p), interpolados=n,
                                    freio_antes_limite_kwh=-np.minimum(bruto,0).sum()/3600)
        for f in cfg["fracao_lto"]:
            for escala in cfg["escalas_conversao"]:
                bs = bancos(cfg, f, escala)
                otimo = offline(p, bs)
                ref = resumo(p, bs, otimo)["tracao_kwh"]
                for regra in ["OPT","LPF","PROP","MIN_BAT","MIN"]:
                    r = otimo if regra == "OPT" else causal(p, bs, regra, cfg["fc_hz"])
                    valores = resumo(p, bs, r)
                    if valores["tracao_kwh"] > ref+1e-6:
                        raise ArithmeticError("Referência inferior à estratégia causal")
                    gap = 100*(1-valores["tracao_kwh"]/ref) if ref > 1e-9 else np.nan
                    linhas.append(dict(perfil=nome, f_lto=f, escala=escala, ems=regra,
                                       gap_pct=gap, **valores))
                    serie = dict(t_s=np.arange(len(p)), pedido_kw=p)
                    for i,b in enumerate(bs):
                        serie.update({f"p{i+1}_kw":r["x"][:,i], f"e{i+1}_kwh":r["e"][:-1,i]/3600,
                                      f"bat{i+1}_kw":r["bat"][:,i], f"conv{i+1}_kw":r["conv"][:,i]})
                    pd.DataFrame(serie).to_csv(pasta/f"{nome}_{f}_{escala}_{regra}.csv",
                                                index=False, float_format="%.10g")
    df = pd.DataFrame(linhas)
    df.to_csv(pasta/"resumo.csv", index=False)
    (pasta/"execucao.json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    figura(df, pasta)
    print(df.groupby(["perfil","escala","ems"]).gap_pct.mean().round(4))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    cli.add_argument("--dados", type=Path, default=RAIZ/"data")
    cli.add_argument("--perfis", nargs="+", choices=list(ARQUIVOS), default=list(ARQUIVOS))
    cli.add_argument("--saida", type=Path, default=RAIZ/"resultados_ic"/"base")
    executar(**vars(cli.parse_args()))
