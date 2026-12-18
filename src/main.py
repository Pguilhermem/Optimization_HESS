import numpy as np
import matplotlib.pyplot as plt
import os
import pandas as pd
from pathlib import Path

from pymoo.core.problem import ElementwiseProblem
from pymoo.util.display.output import Output
from pymoo.config import Config
Config.warnings['not_compiled'] = False

from pymoo.algorithms.soo.nonconvex.ga import GA
from pymoo.optimize import minimize

from pymoo.operators.sampling.rnd import IntegerRandomSampling
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.mutation.pm import PM
from pymoo.termination import get_termination
import pickle

if __package__:
    from .simulation import Simulation
else:
    from simulation import Simulation

RESULTADOS_PATH = Path(__file__).with_name("resultados.pkl")

modelos_bateria = {
    0: {
        "nome": "LFP_40Ah",
        "quimica": "LFP",
        "capacidade_Ah": 40,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "tensao_minima_V": 2.0,
        "c_rate_carga": 6,
        "c_rate_descarga": 6,
        "preco_usd": 36.62,
        "volume_m3": 0.596e-3,    # Volume da célula, em m³
        "peso_kg": 1.085,       #kg
        "vida_ciclos": 4000,
        "SOC_inicial": 20,
        "R_cell": 0.7e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_LFP_40Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_LFP40.csv"
    },
    1: {
        "nome": "LFP_60Ah",                 #Genérico para teste
        "quimica": "LFP",
        "capacidade_Ah": 60,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "tensao_minima_V": 2.0,
        "c_rate_carga": 4,
        "c_rate_descarga":4,
        "preco_usd": 28.5,
        "volume_m3": 0.754e-3,    # m³
        "peso_kg": 1.5,       #kg
        "vida_ciclos": 2000,  
        "SOC_inicial": 20,
        "R_cell": 1e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_LFP_60Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_LFP60.csv"
    },
    2: {
        "nome": "Na_50Ah",                 #Genérico para teste
        "quimica": "Na",
        "capacidade_Ah": 50,
        "tensao_nominal_V": 2.85,
        "tensao_maxima_V": 3.5,
        "tensao_minima_V": 1.5,
        "c_rate_carga": 0.5,
        "c_rate_descarga": 0.5,
        "preco_usd": 27.5,
        "volume_m3": 0.955e-3,    # m³
        "peso_kg": 1.65,       #kg
        "vida_ciclos": 8000,  
        "SOC_inicial": 20,
        "R_cell": 0.5e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_Na_50Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_Na50_DOD90.csv"
    },
    3: {
        "nome": "LTO_Yinlong_23Ah",                 #Genérico para teste
        "quimica": "LTO",
        "capacidade_Ah": 45,
        "tensao_nominal_V": 2.3,
        "tensao_maxima_V": 2.8,
        "tensao_minima_V": 1.5,
        "c_rate_carga": 10,
        "c_rate_descarga": 10,
        "preco_usd": 60.00, 
        "volume_m3": 2.19e-3,    # m³
        "peso_kg": 1.25,       #kg
        "vida_ciclos": 25000,  
        "SOC_inicial": 20,
        "R_cell": 0.29e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_LTO_Yinlong_23Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_Yinlong_LTO_25_TESTE.csv"
    },
    4: {
        "nome": "Plannano_LTO_40",                 #Genérico para teste
        "quimica": "LTO",
        "capacidade_Ah": 40,
        "tensao_nominal_V": 2.4,
        "tensao_maxima_V": 2.9,
        "tensao_minima_V": 1.5,
        "c_rate_carga": 6, #Valor no site, não está no datasheet.
        "c_rate_descarga": 8,
        "preco_usd": 49.5, #Preço não oficial
        "volume_m3": 2.22e-3,    # m³
        "peso_kg": 1.05,       #kg
        "vida_ciclos": 25000,  
        "SOC_inicial": 20,
        "R_cell": 0.3e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_Plannano_LTO_40.csv",
        "LUT_saude": "data\\LUT_saude_sint_Plannano_LTO.csv"
    },
    5: {
        "nome": "LFP_Neopwr_102Ah",
        "quimica": "LFP",
        "capacidade_Ah": 102,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "tensao_minima_V": 2.5,
        "c_rate_carga": 1,
        "c_rate_descarga": 1,
        "preco_usd": 68.83,
        "volume_m3": 0.928e-3,    # Volume da célula, em m³
        "peso_kg": 1.99,       #kg
        "vida_ciclos": 3000, #80% DOD
        "SOC_inicial": 20,
        "R_cell": 0.266e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_LFP_Neopwr_102Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_Neopwr_102_3_TESTE.csv"
    },
    6: {
        "nome": "Na_HINA_200Ah",                 #Genérico para teste
        "quimica": "Na",
        "capacidade_Ah": 200,
        "tensao_nominal_V": 3.0,
        "tensao_maxima_V": 3.95,
        "tensao_minima_V": 2.0,
        "c_rate_carga": 1,
        "c_rate_descarga": 1,
        "preco_usd": 21.0,
        "volume_m3": 2.56e-3,    # m³
        "peso_kg": 5.0,       #kg
        "vida_ciclos": 2000,  # 70 % da capacidade, C-rate de 0.5C
        "SOC_inicial": 20,
        "R_cell": 0.25, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_Na_HINA_200Ah.csv",
        "LUT_saude": "data\\LUT_saude_sint_HINA_2_TESTE.csv"
    }
}

"""
6: {
        "nome": "Na_SIB_100Ah",                 #Genérico para teste
        "quimica": "Na",
        "capacidade_Ah": 100,
        "tensao_nominal_V": 3.0,
        "tensao_maxima_V": 4.0,
        "c_rate_carga": 1,
        "c_rate_descarga": 1,
        "preco_usd": 21.0,
        "volume_m3": 1.41e-3,    # m³
        "peso_kg": 2.7,       #kg
        "vida_ciclos": 3000,  
        "SOC_inicial": 20,
        "R_cell": , # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
"""


DEBUG = 0

plt.rcParams.update({
    "text.usetex": True,
    "font.family": "serif",
    "font.serif": ["Computer Modern Roman"], # Or other serif font
    "axes.labelsize": 18,
    "axes.labelweight": "bold",
    "font.size": 18,
    "legend.fontsize": 16,
    "xtick.labelsize": 16,
    "ytick.labelsize": 16,
})



# Parâmetros financeiros e operacionais
preco_diesel = 5.78  # R$/litro
rendimento_diesel = 3.6  # kWh/litro

# Estimativa do preço da eletronica de potencia
total_elepot = 2000                                                                                             # Potencia total que se deseja gerenciar
# preco_elepot_referencia = 52700                                                                                 # Preço elepot USD/MW (ref DOI 10.1109/ECCE.2013.6646971)
# dolar_2013 = 2.15                                                                                               # Cotação do dolar na epoca (google)
# inflacao_acumulada = 2.0041                                                                                     # Inflacao acumulada entre a epoca e agora (fonte: ibge)
# ppi_2013 = 59.5                                                                                                 # ppi da epoca
# ppi_2026 = 61.058                                                                                               # ppi da epoca
# ppi = ppi_2026 / ppi_2013                                                                                       # razao do ppi
# preco_razao_elepot = (preco_elepot_referencia/1e3) *   dolar_2013 * inflacao_acumulada * ppi                    # Razao R$/kW

preco_razao_elepot = 10                                                                                         # Razao USD/kW sugerida pelo Guilherme          


taxa_disponibilidade = 0.8  # 80% de disponibilidade diária

dias_por_mes = 30  # Considerando 30 dias por mês


# Parâmetros financeiros para VPL
horizonte_analise_meses = 60  # 5 anos

# Taxa de desconto mensal (ex: 10% ao ano -> 0.10/12)
taxa_desconto_anual = 0.10                                          # Taxa minima de atratividade anual 

taxa_desconto_mensal = (1 + taxa_desconto_anual) ** (1/12) - 1      # TMA mensal calculada a partir da TMA anual

# Definições relativas a otmização
step_pth = 25                                                                                   # Step entre as potências de limiares simuladas
potencia_de_limiar_max = 2000                                                                   # Potência de limiar máxima
potencia_de_limiar_min = 1000                                                                   # Potência de limiar mínima
min_pth = round(potencia_de_limiar_min / step_pth)                                              # Número discreto mínimo de passos para a potência de limiar
max_pth = round((potencia_de_limiar_max - potencia_de_limiar_min) / step_pth) + min_pth        # Número discreto máximo de passos para a potência de limiar


Ns_b = 16                                                           # Número de baterias em serie
Ns_aux = 16                                                          # Número de células em série da bateria auxiliar

min_Nm_aux = 11                                                      # Número mínimo de módulos da bateria auxiliar
max_Nm_aux = 31                                                      # Número máximo de módulos da bateria auxiliar (Não extrapolar 1500 V)
min_Np_aux = 0                                                       # Número mínimo de ramos em paralelo da bateria auxiliar
max_Np_aux = 7                                                       # Número máximo de ramos em paralelo da bateria auxiliar

min_Nm_b = 15                                                       # Número minimo de modulos de bateria em serie                                                  
max_Nm_b = 28                                                       # Número maximo de modulos de bateria em serie (Não extrapolar 1500 V)
min_Np_b = 0                                                        # Número mínimo de ramos
max_Np_b = 8                                                       # Número máximo de ramos

#Frequência de Corte
max_fc = 30 #mHz
min_fc = 1 #mHz

i_SoC_Bat = 20
i_SoC_aux = 3

# Definição dos parametros do problema
cot_dolar = 5.30                                                    # Valor sugerido pelo Guilherme
volume_maximo = (np.pi * (26/2)**2 * 65 * 1e-9) * 41000             # m³; dimensões em mm e fator 1e-9 de mm³ para m³


# Variáveis para otimização
SoC_aux_ref = 50
BH = 0.5
Taxa = 0.5
arquivo1 = "UMAX_18-10-24.xlsx"
arquivo2 = "CR-3112_28-09-24_AGGREGATED.xlsx"
arquivo = "AGREGADOR ANALYSIS.xlsx"
diretorio_figuras = "Figuras/" + arquivo.split(".")[0]
data = "data/" + arquivo
sheet = "Log"


# Definição do problema de otimização
# A princípio, Np_b (baterias principais em paralelo) e Np_uc (ramos da bateria auxiliar em paralelo) são variáveis de decisão
# A principio, o problema é definido como um problema de otimização multiobjetivo, em que o objetivo é minimizar o custo total, o volume total e o peso total do sistema de armazenamento de energia
# Posteriormente, irá entrar como variavel de decisão o threshold de potência, que influenciará na energia rejeitada.
# A variação de DoD também entrará como valores de saída do problema de otimização

# Entradas do problema:
#   Np_b: número de baterias em paralelo
#   Np_uc: número de ramos da bateria auxiliar em paralelo
#   Pth: threshold de potência (em W) - valor de decisão

# Saídas do problema:
#   Custo_total: custo total do sistema de armazenamento de energia (em dolares)
#   Volume_total: volume total do sistema de armazenamento de energia (em L)
#   Peso_total: peso total do sistema de armazenamento de energia (em kg)
#   I_bmax: corrente máxima da bateria (em A)
#   I_ucmax: corrente máxima da bateria auxiliar (em A)
#   E_rej: energia rejeitada pelo sistema de armazenamento de energia (em kWh)
#   DoD_bat: Variação do Depth of Discharge da bateria
#   DoD_uc: variação do Depth of Discharge da bateria auxiliar

# Equações do problema:
#   min Pt = (Np_b * Nm_b * Ns_b) * Pb + (Np_uc * Nm_uc * Ns_uc) * Puc
#   min Vt = (Np_b * Nm_b * Ns_b) * Vb + (Np_uc * Nm_uc * Ns_uc) * Vuc
#   min Wt = (Np_b * Nm_b * Ns_b) * Wb + (Np_uc * Nm_uc * Ns_uc) * Wuc
#   max It = (Np_b * Cap_b * T_xb) + (Np_uc * Cap_uc * T_xuc)
#   s.a

        
#   E_rej = (Np_b * Nm_b * Ns_b) * Pb * (1 - DoD_bat) + (Np_uc * Nm_uc * Ns_uc) * Puc * (1 - DoD_uc)
#   DoD_bat = (Np_b * Nm_b * Ns_b) * Pb / ((Np_b * Nm_b * Ns_b) * Pb + (Np_uc * Nm_uc * Ns_uc) * Puc)

class MyOutput(Output):

    def __init__(self, optimization_output):
        super().__init__()
        self.data = []  
        self.optimization_output = optimization_output

    def update(self, algorithm):
        super().update(algorithm)


        # Se o sistema é mono objetivo, F só tem uma coluna e não há necessidade de acompanhar soluções não dominadas.

        # restrições
        CV = algorithm.opt.get("CV")  # CV se refere as violações de restrições
        cv_min = float(CV.min()) if CV is not None else None # Valor Mínimo
        cv_avg = float(CV.mean()) if CV is not None else None # Valor Médio

        # monta o dicionário completo
        row = {
            "n_gen": algorithm.n_gen,
            "n_evals": algorithm.evaluator.n_eval,
            "cv_min": cv_min,
            "cv_avg": cv_avg,
        }

        # salva no histórico
        self.data.append(row)

        # envia para o terminal
        self.notify(row)

    def finalize(self):
        print(f"Simulação: {self.data}")
        df = pd.DataFrame(self.data) # Transforma em tabela
        df.to_csv(self.optimization_output, index=False, sep=";") # Salva em arquivo .csv


class MyProblem(ElementwiseProblem):

    def __init__(self):
        super().__init__(n_var=7,                                                               # Nm_b, Np_b, Nm_uc, Np_uc e f_corte
                         n_obj=1,                                                               # VPL
                         n_ieq_constr=1,                                                        # Restrição de volume para os elementos armazenadores
                         xl=np.array([min_Nm_b, min_Np_b, min_Nm_aux, min_Np_aux,min_fc, 0, 0]),      # Mínimo de 1 para cada elemento armazenador e 0 para potencia (0 kW)
                         xu=np.array([max_Nm_b, max_Np_b, max_Nm_aux, max_Np_aux,max_fc, len(modelos_bateria)-1, len(modelos_bateria)-1]),      # Máximo de 10 para elementos armazenados e 80 para potência (2000 kW)
                         type_var=np.int64)                                                     # Especificando que as variáveis são inteiros
        self.simulation_cache = {}
        self._preco_diesel = preco_diesel
        self._cot_dolar = cot_dolar
        self._preco_razao_elepot = preco_razao_elepot

    def setData(self, data: str, sheet: str):
        self._data = data
        self._sheet = sheet
        df = pd.read_excel(data, sheet_name=sheet)
        self._duracao_ciclo_operacao_hora = len(df) * 1 /3600 

    def setParams(self, dict : dict) -> None:
        """
        Método para setar os parametros de simulacao. Util para a análise de sensibilidade        
        :param self: Description
        :param dict: Description
        :type dict: dict
        """
        self._preco_diesel = dict["Preco Diesel"]
        self._cot_dolar = dict["Cotacao Dolar"]
        self._preco_razao_elepot = dict["Preco Razao Elepot"]
        print(f"""CONFERENCIA: Preço Diesel         : {self._preco_diesel};
                               Cotação Dolar        : {self._cot_dolar};
                               Preço Elepot:        : {self._preco_razao_elepot};   Corrigido Dolar: {self._preco_razao_elepot * self._cot_dolar}
                               """)
        """
        Retirados
        1. Preço da bateria, pois o preço da bateria é definido pelo modelo de bateria selecionado: Preço bateria        : {self._Pb};                   Corrigido Dolar: {self._Pb * self._cot_dolar};   
        2. C-rate da bateria, pois o c-rate da bateria é definido pelo modelo de bateria selecionado: C-Rate Bateria       : {self._T_xb}
        3. Preço da bateria auxiliar
        """
        # sleep(10)

    def configHist_BattAux(self, SoC_aux_ref = 50.0 , BH = 2.0) -> None:
        """
        Configura a histerese do sistema.\n
        :param float SoC_uc_ref: Setpoint para o estado de carga da bateria auxiliar. \\n
        :param float BH: Banda de histerese, em SoC, para a bateria auxiliar.  \n
        :param int Taxa: Taxa (1~8C) na qual o SC descarrega na bateria. \n
        """
        self._SoC_aux_ref = SoC_aux_ref
        self._BH = BH

    def _evaluate(self, x, out, *args, **kwargs):
        Nm_b = int(round(x[0]))                                 # Numero de modulos de baterias
        Np_b = int(round(x[1]))                                 # Número de baterias em paralelo
        Nm_aux = int(round(x[2]))                                # Número de módulos da bateria auxiliar
        Np_aux = int(round(x[3]))                                # Número de ramos da bateria auxiliar em paralelo

        modelo_b = int(round(x[5]))                       # Índice do modelo de bateria selecionado
        modelo_b_aux = int(round(x[6]))

        f_corte_mHz = int(round(x[4]))
        f_corte = f_corte_mHz/1000
        modelo = modelos_bateria[modelo_b]                # modelo selecionado da bateria
        modelo_aux = modelos_bateria[modelo_b_aux]
        # Cálculo do número total de componentes
        total_baterias = Np_b * Nm_b * Ns_b
        total_bat_aux = Np_aux * Nm_aux * Ns_aux

        # Calcula o volume total dos elementos armazenadores
        g1 = (modelo['volume_m3'] * total_baterias) + (modelo_aux['volume_m3'] * total_bat_aux)
        G =  g1 - volume_maximo


        # Cálculo do custo inicial (investimento)
        custo_inicial = (total_baterias * modelo['preco_usd'] * self._cot_dolar) + (total_bat_aux * modelo_aux['preco_usd'] * self._cot_dolar) + (total_elepot * self._preco_razao_elepot * self._cot_dolar)

        # Simulação para calcular energia rejeitada
        cache_key = (Nm_b, Np_b, Nm_aux, Np_aux, f_corte, modelo_b, modelo_b_aux)
        if cache_key not in self.simulation_cache:
            sim = Simulation()
            sim.setParam_Batt(C=modelo['capacidade_Ah'], Rcell=modelo['R_cell'], Ns=Ns_b, Np=Np_b, Nm=Nm_b, Vnom=modelo['tensao_nominal_V'], SoC=modelo['SOC_inicial'], C_rate_carga = modelo['c_rate_carga'], C_rate_descarga = modelo['c_rate_descarga'], LUT_path=modelo['LUT'])
            sim.set_Param_Batt_Aux(C=modelo_aux['capacidade_Ah'], Rcell=modelo_aux['R_cell'], Ns=Ns_aux, Np=Np_aux, Nm=Nm_aux, Vnom=modelo_aux['tensao_nominal_V'], SoC=modelo_aux['SOC_inicial'], C_rate_carga = modelo_aux['c_rate_carga'], C_rate_descarga = modelo_aux['c_rate_descarga'], LUT_path = modelo_aux['LUT'])
            sim.configHist_BattAux(self._SoC_aux_ref, self._BH)
            sim.simulate(self._data, self._sheet, f_corte)
            energia_rejeitada = (
                sum(sim._p_reject_charge) + sum(sim._p_reject_discharge)
            ) * 1000 * sim._dt / 3600  # Wh
            # Energia absorvida é a soma das potências negativas (absorvidas) pelos sistemas
            p_batt_arr = np.array(sim._p_batt)
            p_aux_arr = np.array(sim._p_aux)
            uf_diff = np.array(sim._batt_aux_diff) #?
            energia_absorvida = (
                np.abs(np.sum(p_batt_arr[p_batt_arr < 0])) +
                np.abs(np.sum(p_aux_arr[p_aux_arr < 0])) - 
                np.abs(np.sum(uf_diff))
            ) / 3600  # Wh
            self.simulation_cache[cache_key] = (energia_rejeitada, energia_absorvida, sim._SoC, sim._SoC_aux)
        else:
            sim = Simulation()
            sim.setParam_Batt(C=modelo['capacidade_Ah'], Rcell=modelo['R_cell'], Ns=Ns_b, Np=Np_b, Nm=Nm_b, Vnom=modelo['tensao_nominal_V'], SoC=modelo['SOC_inicial'], C_rate_carga = modelo['c_rate_carga'], C_rate_descarga = modelo['c_rate_descarga'], LUT_path=modelo['LUT'])
            sim.set_Param_Batt_Aux(C=modelo_aux['capacidade_Ah'], Rcell=modelo_aux['R_cell'], Ns=Ns_aux, Np=Np_aux, Nm=Nm_aux, Vnom=modelo_aux['tensao_nominal_V'], SoC=modelo_aux['SOC_inicial'], C_rate_carga = modelo_aux['c_rate_carga'], C_rate_descarga = modelo_aux['c_rate_descarga'], LUT_path= modelo_aux['LUT'])
            energia_rejeitada, energia_absorvida, sim._SoC, sim._SoC_aux = self.simulation_cache[cache_key]

        # Energia absorvida por ciclo (Wh)
        energia_absorvida_ciclo = energia_absorvida
        print(f"Energia absorvida por ciclo (Nm_b: {Nm_b}, Np_b: {Np_b}, Nm_aux: {Nm_aux} Np_aux: {Np_aux}, f_corte:{f_corte} Hz, Modelo da Bateria Principal: {modelo['nome']}, Modelo da Bateria Auxiliar: {modelo_aux['nome']}): {energia_absorvida_ciclo} Wh")
        # Número de ciclos por dia e por mês
        horas_operacao_dia = 24 * taxa_disponibilidade
        ciclos_por_dia = horas_operacao_dia / self._duracao_ciclo_operacao_hora
        self.ciclos_por_mes = ciclos_por_dia * dias_por_mes

        # Energia absorvida por mês (Wh -> kWh)
        energia_absorvida_mes_kWh = (energia_absorvida_ciclo * self.ciclos_por_mes) / 1000

        # Economia mensal de diesel
        litros_diesel_economizados = energia_absorvida_mes_kWh / rendimento_diesel
        economia_mensal = litros_diesel_economizados * self._preco_diesel

        # Fluxo de caixa mensal e variaveis
        fluxo_caixa = []
        saude_bat = []                     
        troca_bat = []                     
        saude_aux = []                      
        troca_aux = []                      
        mes = 0
        numero_ciclos_batt_total = 0
        numero_ciclos_batt_total_aux = 0
        custo_bateria = total_baterias * modelo['preco_usd'] * self._cot_dolar
        custo_aux = total_bat_aux * modelo_aux['preco_usd'] * self._cot_dolar

        # Analise financeira mensal
        while mes < horizonte_analise_meses:
            balanco_mes = 0
            if mes == 0:
                fluxo_caixa.append(-custo_inicial)      # Investimento inicial
                saude_bat.append(100)                 # Saude da bateria em 100% no mes 0
                troca_bat.append(0)                     # Nao a troca da bateria no mes 0 (saida ja realizada no custo inicial)
                saude_aux.append(100)                      # Saude do UC em 100% no mes 0
                troca_aux.append(0)                      # Nao ha troca de UC no mes 0 (saida ja realizada no custo inicial)

            else:
                balanco_mes += economia_mensal

                # Verifica substituição da bateria
                numero_ciclos_batt_total +=  round(((max(sim._SoC) - min(sim._SoC)) / 100) * self.ciclos_por_mes)   # Calcula o numero de Full Equivalent Cycles (FEC) já realizados.
                if (numero_ciclos_batt_total / modelo['vida_ciclos']) - 1 > sum(troca_bat):                           # Necessário realizar a troca da bateria
                    saude_bat_mensal = sim._batt.batteryHealth(numero_ciclos_batt_total % modelo['vida_ciclos'], modelo['vida_ciclos'], modelo['LUT_saude'])
                    saude_bat.append(saude_bat_mensal)
                    troca_bat.append(1)
                    balanco_mes += -custo_bateria
                    # Se a bateria ultrapassou a contagem de ciclos da vida útil deve ser trocada
                else:
                    saude_bat_mensal = sim._batt.batteryHealth(numero_ciclos_batt_total % modelo['vida_ciclos'], modelo['vida_ciclos'], modelo['LUT_saude'])
                    saude_bat.append(saude_bat_mensal)
                    troca_bat.append(0)

                # Verifica substituição da segunda bateria
                numero_ciclos_batt_total_aux +=  round(((max(sim._SoC_aux) - min(sim._SoC_aux)) / 100) * self.ciclos_por_mes)
                if (numero_ciclos_batt_total_aux / modelo_aux['vida_ciclos']) - 1 > sum(troca_aux):  
                    saude_aux_mensal = sim._batt_aux.batteryHealth(numero_ciclos_batt_total_aux % modelo_aux['vida_ciclos'], modelo_aux['vida_ciclos'], modelo_aux['LUT_saude'])
                    saude_aux.append(saude_aux_mensal)
                    troca_aux.append(1)
                    balanco_mes += -custo_aux
                    # Se a saúde da bateria auxiliar ficar abaixo de 80%, ela é substituída.
                else:
                    saude_aux_mensal = sim._batt_aux.batteryHealth(numero_ciclos_batt_total_aux % modelo_aux['vida_ciclos'], modelo_aux['vida_ciclos'], modelo_aux['LUT_saude'])
                    saude_aux.append(saude_aux_mensal)
                    troca_aux.append(0)

        
                fluxo_caixa.append(balanco_mes)
            mes += 1

        # Cálculo do VPL
        vpl = 0
        for i, fc in enumerate(fluxo_caixa):
            vpl += fc / ((1 + taxa_desconto_mensal) ** i)

        print(f"VPL (Nm_b: {Nm_b}, Np_b: {Np_b}, Nm_aux: {Nm_aux} Np_aux: {Np_aux}, f_corte: {f_corte} Hz, Modelo Principal: {modelo['nome']}, Modelo Auxiliar: {modelo_aux['nome']}): {vpl}")
        print(f'Volume Total: {g1 * 1000:,.2f} L')
        print(f'---------------------------------------------------------')

        # Como a otimização é de minimização, usamos o valor negativo do VPL
        out["F"] = [-vpl]
        out["G"] = [G] # Volume restante
        
        # Armazenar o fluxo de caixa se for a melhor solução até agora
        if not hasattr(self, 'melhor_vpl') or (vpl > self.melhor_vpl and G < 0):
            self.Nm_b = Nm_b
            self.Np_b = Np_b
            self.Nm_aux = Nm_aux
            self.Np_aux = Np_aux
            self.melhor_vpl = vpl
            self.volume_total = g1
            self.saude_bat = saude_bat
            self.troca_bat = troca_bat
            self.saude_aux = saude_aux
            self.troca_aux = troca_aux
            self.melhor_fluxo_caixa = fluxo_caixa.copy()
            self.modelo_b = modelo_b
            self.nome_modelo_b = modelo['nome']
            self.nome_modelo_aux = modelo_aux['nome']
            self.f_corte = f_corte


class Resultados:
    def __init__(self):
        self.X = None
        self.F = None
        self.G = None
        self.problem = None

    def set_results(self, X, F, G, problem):
        self.X = X
        self.F = F
        self.G = G
        self.problem = problem

    def retorna_resultados(self):
        return {
            "X": self.X,
            "F": self.F,
            "G": self.G,
            "melhor_vpl": self.problem.melhor_vpl,
            "volume_total": self.problem.volume_total,
            "saude_bat": self.problem.saude_bat,
            "saude_aux": self.problem.saude_aux,
            "troca_bat": self.problem.troca_bat,
            "xl": self.problem.xl,
            "xu": self.problem.xu,
            "melhor_fluxo_caixa": self.problem.melhor_fluxo_caixa,     # Variáveis de problem necessárias para Plot, caso necessário, adicionar mais
        }



# ----------------------------------------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------- Otimização ------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    problem = MyProblem()
    problem.configHist_BattAux(SoC_aux_ref, BH)
    os.makedirs(diretorio_figuras, exist_ok=True)
    problem.setData(data, sheet)



    algorithm = GA(
        pop_size=20,
        n_offsprings=20,
        sampling=IntegerRandomSampling(),
        crossover=SBX(prob=0.8, eta=10),
        mutation=PM(eta=10, prob=0.4),
        eliminate_duplicates=True
    )



    termination = get_termination("n_gen", 1) # Uma geração é para teste?


    if DEBUG == 1:
        X = np.array([[1.67568827 , 2.00387028 , 2.42676082],
                    [2.45828371 , 2.16749542 , 2.29327055],
                    [2.48089061 , 2.00954174 , 2.29311394],
                    [1.68066717 , 2.00387028 , 2.42676082],
                    [2.3824625  , 1.72352808 , 2.00388331],
                    [2.46946474 , 2.01153336 , 2.3417322 ],
                    [1.80650082 , 2.16749542 , 2.28653366],
                    [2.42323793 , 1.71690139 , 1.68014845],
                    [2.46766855 , 2.01030525 , 2.2843379 ],
                    [2.48441901 , 1.71674928 , 1.67953821],
                    [1.66524314 , 2.15307047 , 2.28653366],
                    [2.41622185 , 2.03898575 , 2.27603183],
                    [2.46373699 , 2.00926662 , 2.29311394],
                    [2.42026014 , 2.27297904 , 2.29195702],
                    [1.72671404 , 2.07843162 , 2.27633423],
                    [2.4163137  , 2.01700668 , 2.29311394],
                    [2.36949422 , 2.07832437 , 2.2792785 ],
                    [2.47444365 , 2.01153336 , 2.3423704 ],
                    [2.41139047 , 1.73282528 , 1.68065134],
                    [1.6689999  , 2.16749542 , 2.42979231],
                    [2.4697575  , 1.73621974 , 2.34483868],
                    [2.46946455 , 2.01062817 , 2.28950294],
                    [1.66916977 , 2.16749542 , 2.28717186],
                    [2.46713047 , 2.01001253 , 2.29311394],
                    [2.46946439 , 2.0297654  , 2.43276159],
                    [2.46713047 , 2.01008903 , 2.29311394],
                    [2.46948572 , 2.07401983 , 2.29519769],
                    [1.68789503 , 2.15607932 , 1.67230267],
                    [2.41622185 , 2.03923487 , 1.6801506 ],
                    [2.48134673 , 2.01033768 , 2.28198642],
                    [2.48198928 , 1.73621974 , 2.29436782],
                    [1.65552358 , 2.28751669 , 2.29436782],
                    [2.41451112 , 2.07752873 , 2.29439125],
                    [2.48169737 , 2.01153336 , 2.29372633],
                    [2.46881361 , 2.00976048 , 2.34335867],
                    [2.49832873 , 2.07843162 , 2.27633423],
                    [1.65569346 , 2.28751669 , 2.29436782],
                    [1.70103911 , 2.31993647 , 1.66291752],
                    [2.46883301 , 2.00967934 , 2.29349918],
                    [2.48441901 , 1.71674928 , 1.6801506 ],
                    [1.63209465 , 1.74098441 , 2.28551734],
                    [2.46713047 , 2.01033815 , 1.69723271],
                    [1.6689999  , 2.16749542 , 2.28653366],
                    [2.46975665 , 1.73621974 , 2.2944346 ],
                    [1.66524314 , 2.16749542 , 2.29327055],
                    [2.46881427 , 2.02905398 , 2.34555423],
                    [2.46946474 , 2.01153336 , 2.3423704 ],
                    [1.6689999  , 2.16749542 , 2.28717186],
                    [2.47644084 , 2.29618761 , 2.29436782],
                    [2.46832116 , 1.83287873 , 2.28198642]])
        F = np.array([[-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403],
                    [-1035859.12159403]])
        problem.saude_bat = [1, 0.9565283018867925,
                            0.913056603773585,
                            0.8695849056603775,
                            0.82611320754717,
                            1,
                            0.9565283018867925,
                            0.913056603773585,
                            0.8695849056603775,
                            0.82611320754717,
                            1,
                            0.9565283018867925]
        problem.saude_aux = [1,
                            0.9998848,
                            0.9997696,
                            0.9996544,
                            0.9995392000000001,
                            0.9994240000000001,
                            0.9993088000000001,
                            0.9991936000000001,
                            0.9990784000000001,
                            0.9989632000000002,
                            0.9988480000000002,
                            0.9987328000000002]
        problem.melhor_fluxo_caixa = [-2431162.56,
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(100808.06971927418),
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(340362.6297192742),
                                    np.float64(100808.06971927418),
                                    np.float64(340362.6297192742)]

    else:
        outputDisplay = MyOutput(diretorio_figuras + "/" + f"{arquivo.split(".")[0]}_optimization_table.csv")
        res = minimize(problem,
                algorithm,
                termination,
                seed=1,
                save_history=True,
                verbose=True,
                output=outputDisplay)

        # Após a otimização
        X = res.X
        F = res.F
        G = res.G


    print(f'X: {X}')
    print(f'F: {F}')
    print(f'G: {G}')
    outputDisplay.finalize()

    resultados = Resultados()
    resultados.set_results(X, F, G, problem)

    #Código de Verificação para garantir que os resultados foram salvos corretamente
    print("\n=== VERIFICAÇÃO (MAIN) ===")
    print("Shape de X:", X.shape if X is not None else None)
    print("Soma de F:", np.sum(F) if F is not None else None)
    print("Soma do Fluxo de Caixa:", np.sum(problem.melhor_fluxo_caixa))
    print("Primeiros 3 itens de saude_bat:", problem.saude_bat[:3])

    with open(RESULTADOS_PATH, 'wb') as archive:
        pickle.dump(resultados, archive)

    print("Resultados salvos com sucesso em 'resultados.pkl'!")

    X_solucoes = np.atleast_2d(np.asarray(X))
    F_solucoes = np.asarray(F).reshape(-1)
    G_solucoes = np.asarray(G).reshape(-1)
    quantidade_solucoes = min(
        len(X_solucoes),
        len(F_solucoes),
        len(G_solucoes),
    )
    indices_viaveis = np.flatnonzero(G_solucoes[:quantidade_solucoes] <= 0)
    indices_candidatos = (
        indices_viaveis
        if len(indices_viaveis)
        else np.arange(quantidade_solucoes)
    )
    indice_melhor = indices_candidatos[
        np.argmin(F_solucoes[indices_candidatos])
    ]
    solucao_escolhida = X_solucoes[indice_melhor]
    if solucao_escolhida.size >= 7:
        indice_modelo_principal = int(round(solucao_escolhida[5]))
        indice_modelo_auxiliar = int(round(solucao_escolhida[6]))
        descricao_solucao = (
            "melhor solução viável"
            if len(indices_viaveis)
            else "melhor candidata (nenhuma solução viável)"
        )
        print(f"\nBaterias escolhidas na {descricao_solucao}:")
        print(
            "Bateria principal: "
            f"{modelos_bateria[indice_modelo_principal]['nome']}"
        )
        print(
            "Bateria auxiliar: "
            f"{modelos_bateria[indice_modelo_auxiliar]['nome']}"
        )
    else:
        print(
            "\nOs índices dos modelos de bateria não estão presentes "
            "nesta saída."
        )

    # Imprimir resultados
    print("\nResultados da Otimização:")
    print("------------------------")
    for i in range(min(10, len(X))):  # Mostrar as 10 melhores soluções
        print(f"\nSolução {i+1}:")
        try:
            print(f"Número de modulos de baterias: {int(round(X[i,0]))}")
            print(f"Número de baterias em paralelo: {int(round(X[i,1]))}")
            print(f"Número de módulos da bateria auxiliar: {int(round(X[i,2]))}")
            print(f"Número de ramos da bateria auxiliar em paralelo: {int(round(X[i,3]))}")
            print(f"Valor de frequência de corte do fitro: {int(round(X[i,4]))/1000}")
            print(f'Volume ocupado: {(G[i,0] + volume_maximo) * 1000:,.2f} L')
            print(f"VPL (Valor Presente Líquido): R$ {(-F[i,0]):,.2f}")
            with open(diretorio_figuras + "/" + f"{arquivo.split(".")[0]}_outputValues.txt", "w") as text_file:
                text_file.write(f"Número de modulos de baterias: {int(round(X[i,0]))}\n")
                text_file.write(f"Número de baterias em paralelo: {int(round(X[i,1]))}\n")
                text_file.write(f"Número de módulos da bateria auxiliar: {int(round(X[i,2]))}\n")
                text_file.write(f"Número de ramos da bateria auxiliar em paralelo: {int(round(X[i,3]))}\n")
                text_file.write(f"Valor de frequência de corte do fitro: {int(round(X[i,4]))/1000} Hz \n")
                text_file.write(f"Volume Ocupado: {(G[i,0] + volume_maximo) * 1000:,.2f} L \n")
                text_file.write(f"VPL (Valor Presente Líquido): R$ {(-F[i,0]):,.2f}\n")
        except:
            print(f"Número de modulos de baterias: {int(round(X[0]))}")
            print(f"Número de baterias em paralelo: {int(round(X[1]))}")
            print(f"Número de módulos da bateria auxiliar: {int(round(X[2]))}")
            print(f"Número de ramos da bateria auxiliar em paralelo: {int(round(X[3]))}")
            print(f"Valor de frequência de corte do fitro: {int(round(X[4]))/1000}")
            print(f'Volume ocupado: {(G[0] + volume_maximo) * 1000:,.2f} L')
            print(f"VPL (Valor Presente Líquido): R$ {(-F[0]):,.2f}")
            with open(diretorio_figuras + "/" + f"{arquivo.split(".")[0]}_outputValues.txt", "w") as text_file:
                text_file.write(f"Número de modulos de baterias: {int(round(X[0]))}\n")
                text_file.write(f"Número de baterias em paralelo: {int(round(X[1]))}\n")
                text_file.write(f"Número de módulos da bateria auxiliar: {int(round(X[2]))}\n")
                text_file.write(f"Número de ramos da bateria auxiliar em paralelo: {int(round(X[3]))}\n")
                text_file.write(f"Valor de frequência de corte do fitro: {int(round(X[4]))/1000} Hz \n")
                text_file.write(f"Volume ocupado: {(G[0] + volume_maximo) * 1000:,.2f} L\n")
                text_file.write(f"VPL (Valor Presente Líquido): R$ {(-F[0]):,.2f}\n")


