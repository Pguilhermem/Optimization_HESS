"""Contrafactuais de descarga em trechos de tração. Sem inferir rampa por potência."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from .dados import RAIZ, ARQUIVOS, tratar
from .modelo import bancos


def trechos(p, limiar=50, minimo=50):
    bordas = np.flatnonzero(np.diff(np.r_[False,p>limiar,False])).reshape(-1,2)
    return [(i,j) for i,j in bordas if j-i >= minimo]


def retirar(b,q):
    return np.interp(q,b.q,b.descarga)


def comparar(p,bs,fracao):
    if not 0 < fracao <= 1 or len(p)==0 or np.min(p)<=0:
        raise ValueError("Informe tração positiva e fração em (0,1]")
    lim = np.array([b.lim for b in bs])
    disponivel = np.minimum(p,lim.sum())[:,None]*lim/lim.sum()
    rapido = np.zeros_like(disponivel)
    suave = rapido.copy()
    mesmo_estado = rapido.copy()
    for i,b in enumerate(bs):
        q = disponivel[:,i]
        # Reserva no início igual a meia janela útil, sem recarga no trecho.
        alvo = fracao*min(q.sum(), .5*b.cap/(1+b.marg.max()))
        antes = np.r_[0.,np.cumsum(q[:-1])]
        rapido[:,i] = np.minimum(q,np.maximum(alvo-antes,0))
        def resolver(funcao,meta):
            if meta >= funcao(q).sum()-1e-8:
                return q
            teto = brentq(lambda u: funcao(np.minimum(q,u)).sum()-meta,0.,q.max())
            return np.minimum(q,teto)
        suave[:,i] = resolver(lambda x:x,alvo)
        mesmo_estado[:,i] = resolver(lambda x:retirar(b,x),retirar(b,rapido[:,i]).sum())
    np.testing.assert_allclose(rapido.sum(axis=0),suave.sum(axis=0),atol=1e-6)
    for i,b in enumerate(bs):
        np.testing.assert_allclose(retirar(b,rapido[:,i]).sum(),
                                   retirar(b,mesmo_estado[:,i]).sum(),atol=1e-6)
    return {"imediata":rapido,"mesma_entrega":suave,"mesmo_estado":mesmo_estado}


def medir(p,bs,x):
    if (x.sum(axis=1)>p+1e-6).any() or x.min() < -1e-6:
        raise ArithmeticError("Demanda excedida")
    r = dict(entrega_kwh=x.sum()/3600, duracao_s=len(p))
    for i,b in enumerate(bs):
        q = x[:,i]
        if q.max()>b.lim+1e-6:
            raise ArithmeticError("Potência excedida")
        bat = np.interp(q,b.q,b.bat)
        conv = np.interp(q,b.q,b.conv)
        gasto = q+bat+conv
        if gasto.sum() > b.cap/2+1e-6:
            raise ArithmeticError("Janela insuficiente")
        # Corrente equivalente no modelo nominal do barramento.
        taxa = q/b.kwh
        soc = .5-np.r_[0,np.cumsum(gasto)]/(3600*b.kwh)
        for nome,valor in dict(bat_kwh=bat.sum()/3600,conv_kwh=conv.sum()/3600,
                               pico_c=taxa.max(),rms_c=np.sqrt(np.mean(taxa**2)),
                               integral_c2_s=np.sum(taxa**2),acima_2c_s=int((taxa>2).sum()),
                               soc_final=soc[-1],soc_medio=soc[:-1].mean(),
                               dod=soc[0]-soc[-1]).items():
            r[f"b{i+1}_{nome}"]=valor
    return r


def executar(config,dados,saida):
    cfg = json.loads(config.read_text())
    linhas = []
    for nome,arq in ARQUIVOS.items():
        p,_ = tratar(pd.read_excel(dados/arq,sheet_name="Log"))
        for i,j in trechos(p):
            d = np.minimum(p[i:j],cfg["barramento_kw"])
            for f in cfg["fracao_lto"]:
                bs = bancos(cfg,f,1)
                for frac in (.3,.6,.9):
                    for lei,x in comparar(d,bs,frac).items():
                        linhas.append(dict(perfil=nome,inicio_s=i,fim_exclusivo_s=j,
                                            f_lto=f,fracao=frac,politica=lei,**medir(d,bs,x)))
    df = pd.DataFrame(linhas)
    saida.parent.mkdir(parents=True,exist_ok=True)
    df.to_csv(saida,index=False,mode="x")
    print(len(df),"linhas. Banco 1 LFP, banco 2 LTO. Conversão paramétrica ×1.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--config",type=Path,default=Path(__file__).with_name("config.json"))
    cli.add_argument("--dados",type=Path,default=RAIZ/"data")
    cli.add_argument("--saida",type=Path,default=RAIZ/"resultados_ic/subida.csv")
    executar(**vars(cli.parse_args()))
