import json
import unittest
import numpy as np
import pandas as pd
from .ajustar import ajustar
from .dados import RAIZ, tratar
from .modelo import auditar, bancos, causal, offline
from .rodar import resumo


class TestIC(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads((RAIZ/"ic_hess/config.json").read_text())
        self.bs = bancos(self.cfg, .5, 1)
        self.p = np.array([-1200., 100., -80., 1400., 0.])

    def test_media_produtos(self):
        d = pd.DataFrame(dict(Time=pd.to_datetime(["2026-01-01 00:00:00"]*2+
                                                   ["2026-01-01 00:00:02"]),
                              fa00_altoutvolts=[1000,2000,1000], fa08_m2amps=[1,0,1]))
        p,n = tratar(d)
        np.testing.assert_allclose(p,[.5,.75,1])
        self.assertEqual(n,1)
        d.loc[2,"Time"] += pd.Timedelta(seconds=1)
        with self.assertRaises(ValueError):
            tratar(d)

    def test_ideal_analitico(self):
        for c in self.cfg["celulas"]:
            c["r_mohm"] = 0
        bs = bancos(self.cfg,.5,0)
        p = np.array([-100.,25.,80.])
        self.assertAlmostEqual(resumo(p,bs,offline(p,bs))["tracao_kwh"],100/3600)

    def test_otimo_domina(self):
        opt = resumo(self.p,self.bs,offline(self.p,self.bs))
        for regra in ["LPF","PROP","MIN","MIN_BAT"]:
            r = resumo(self.p,self.bs,causal(self.p,self.bs,regra,.014))
            self.assertLessEqual(r["tracao_kwh"],opt["tracao_kwh"]+1e-8)
            self.assertAlmostEqual(r["residuo_kwh"],0)

    def test_so_tracao_ou_so_freio(self):
        for p in (np.ones(10),-np.ones(10)*1000,np.zeros(10)):
            self.assertAlmostEqual(resumo(p,self.bs,offline(p,self.bs))["tracao_kwh"],0)

    def test_rejeita_circulacao(self):
        with self.assertRaises(ValueError):
            auditar(np.array([1.]),self.bs,np.array([[.3,-.3]]),np.zeros(2))

    def test_sem_conversao(self):
        bs = bancos(self.cfg,.5,0)
        x = [causal(self.p,bs,r,.014)["x"] for r in ["MIN","MIN_BAT"]]
        np.testing.assert_allclose(*x)

    def test_janela_ativa(self):
        self.cfg["janela"] = .00001
        bs = bancos(self.cfg,.5,1)
        p = np.array([-2000.,2000.])
        r = offline(p,bs)
        self.assertLessEqual(r["x"][1].sum(),sum(b.cap for b in bs))
        self.assertGreater(r["x"][1].sum(),0)

    def test_ajuste(self):
        x = np.tile([0.,.1,.5,1.],2)
        d = pd.DataFrame(dict(banco=["LFP"]*4+["LTO"]*4,p_pu=x,perda_pu=.01*x+.02*x**2))
        ajustar(d,self.cfg)
        self.assertAlmostEqual(self.cfg["celulas"][0]["c"],.02)
        d.loc[0,"perda_pu"]=.01
        with self.assertRaises(ValueError):
            ajustar(d,self.cfg)

    def test_volume(self):
        self.assertLessEqual(sum(b.litros for b in self.bs),self.cfg["volume_l"])

    def test_teto_so_na_descarga(self):
        p = np.array([-500.,1000.,1000.,1000.])
        r = causal(p,self.bs,"MIN",.014,.25)
        self.assertAlmostEqual(r["x"][0].sum(),-500)
        self.assertLessEqual(r["x"].sum(axis=1).max(),.25*sum(b.lim for b in self.bs)+1e-7)
        with self.assertRaises(ValueError):
            causal(p,self.bs,"MIN",.014,0)

    def test_fronteira_corrente(self):
        from .corrente import fronteira
        tab = fronteira(self.p,self.bs,[1., .8, .5, 0.])
        self.assertAlmostEqual(tab[0]["servico_pct"],100)
        self.assertAlmostEqual(tab[-1]["pico_carga1_a"],0)
        for r in tab:
            self.assertLessEqual(r["pico_carga1_a"],150*r["teto_lfp"]+1e-6)
        self.assertTrue((np.diff([r["tracao_kwh"] for r in tab]) <= 1e-7).all())

    def test_subida(self):
        from .subida import comparar, medir, trechos
        p = np.full(100,800.)
        self.assertEqual(trechos(p),[(0,100)])
        a,b,c = [medir(p,self.bs,x) for x in comparar(p,self.bs,.6).values()]
        self.assertAlmostEqual(a["entrega_kwh"],b["entrega_kwh"])
        self.assertGreater(c["entrega_kwh"],a["entrega_kwh"])
        for banco in ["b1","b2"]:
            self.assertGreater(a[banco+"_rms_c"],b[banco+"_rms_c"])
            self.assertAlmostEqual(a[banco+"_soc_final"],c[banco+"_soc_final"])
