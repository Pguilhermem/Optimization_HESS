import sys
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.simulation_sem_filtro import Simulation
import matplotlib.pyplot as plt
from src.batt import Batt
import pandas as pd
import os
import numpy as np

modelos_bateria = {
    0: {
        "nome": "LFP_40Ah",
        "quimica": "LFP",
        "capacidade_Ah": 40,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "c_rate_carga": 6,
        "c_rate_descarga": 6,
        "preco_usd": 36.62,
        "volume_m3": 0.596e-3,    #L, Volume da célula?
        "peso_kg": 1.085,       #kg
        "vida_ciclos": 4000,
        "SOC_inicial": 20,
        "R_cell": 0.7e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
    1: {
        "nome": "LFP_60Ah",                 #Genérico para teste
        "quimica": "LFP",
        "capacidade_Ah": 60,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "c_rate_carga": 4,
        "c_rate_descarga":4,
        "preco_usd": 28.5,
        "volume_m3": 0.754e-3,    #L
        "peso_kg": 1.5,       #kg
        "vida_ciclos": 2000,  
        "SOC_inicial": 20,
        "R_cell": 1e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
    2: {
        "nome": "Na_50Ah",                 #Genérico para teste
        "quimica": "Na",
        "capacidade_Ah": 50,
        "tensao_nominal_V": 2.85,
        "tensao_maxima_V": 3.5,
        "c_rate_carga": 0.5,
        "c_rate_descarga": 0.5,
        "preco_usd": 27.5,
        "volume_m3": 0.955e-3,    #L
        "peso_kg": 1.65,       #kg
        "vida_ciclos": 8000,  
        "SOC_inicial": 20,
        "R_cell": 0.5e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
    3: {
        "nome": "LTO_Yinlong_23Ah",                 #Genérico para teste
        "quimica": "LTO",
        "capacidade_Ah": 45,
        "tensao_nominal_V": 2.3,
        "tensao_maxima_V": 2.8,
        "c_rate_carga": 10,
        "c_rate_descarga": 10,
        "preco_usd": 75.89, #Preço não oficial
        "volume_m3": 2.19e-3,    #L
        "peso_kg": 1.25,       #kg
        "vida_ciclos": 25000,  
        "SOC_inicial": 20,
        "R_cell": 0.29e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
    4: {
        "nome": "Plannano_LTO_40",                 #Genérico para teste
        "quimica": "LTO",
        "capacidade_Ah": 40,
        "tensao_nominal_V": 2.4,
        "tensao_maxima_V": 2.9,
        "c_rate_carga": 6, #Valor no site, não está no datasheet.
        "c_rate_descarga": 8,
        "preco_usd": 37.0, #Preço não oficial
        "volume_m3": 2.22e-3,    #L
        "peso_kg": 1.05,       #kg
        "vida_ciclos": 25000,  
        "SOC_inicial": 20,
        "R_cell": 0.3e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    },
    5: {
        "nome": "LFP_Neopwr_102Ah",
        "quimica": "LFP",
        "capacidade_Ah": 102,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "c_rate_carga": 1,
        "c_rate_descarga": 1,
        "preco_usd": 68.83,
        "volume_m3": 0.928e-3,    #L, Volume da célula?
        "peso_kg": 1.99,       #kg
        "vida_ciclos": 3000, #80% DOD
        "SOC_inicial": 20,
        "R_cell": 0.266e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv",
        "LUT_saude": "data\\LUT_saude_batt.csv"
    }
}


modelos_bateria_LUT = {
    # LFP40 - Diferentes LUTs de tensão
    0: {
        **modelos_bateria[0],
        "nome": "LFP40_3.2V",
        "LUT": "data\\LUT_constante_3.2.csv"
    },
    1: {
        **modelos_bateria[0],
        "nome": "LFP40_2.0V",
        "LUT": "data\\LUT_constante_2.0.csv"
    },
    2: {
        **modelos_bateria[0],
        "nome": "LFP40_2.5V",
        "LUT": "data\\LUT_constante_2.5.csv"
    },
    3: {
        **modelos_bateria[0],
        "nome": "LFP40_3.65V",
        "LUT": "data\\LUT_constante_3.65.csv"
    },
    20: {
        **modelos_bateria[0],
        "nome": "LFP40_Sintetica",
        "LUT": "data\\LUT_LFP_40Ah.csv"
    },

    # LFP60 - Diferentes LUTs de tensão
    4: {
        **modelos_bateria[1],
        "nome": "LFP60_3.2V",
        "LUT": "data\\LUT_constante_3.2.csv"
    },
    5: {
        **modelos_bateria[1],
        "nome": "LFP60_2.0V",
        "LUT": "data\\LUT_constante_2.0.csv"
    },
    6: {
        **modelos_bateria[1],
        "nome": "LFP60_2.5V",
        "LUT": "data\\LUT_constante_2.5.csv"
    },
    7: {
        **modelos_bateria[1],
        "nome": "LFP60_3.65V",
        "LUT": "data\\LUT_constante_3.65.csv"
    },
    21: {
        **modelos_bateria[1],
        "nome": "LFP60_Sintetica",
        "LUT": "data\\LUT_LFP_60Ah.csv"
    },

    # Na50 - Diferentes LUTs de tensão
    8: {
        **modelos_bateria[2],
        "nome": "Na50_3.5V",
        "LUT": "data\\LUT_constante_3.5.csv"
    },
    9: {
        **modelos_bateria[2],
        "nome": "Na50_2.85V",
        "LUT": "data\\LUT_constante_2.85.csv"
    },
    10: {
        **modelos_bateria[2],
        "nome": "Na50_1.5V",
        "LUT": "data\\LUT_constante_1.5.csv"
    },
    22: {
        **modelos_bateria[2],
        "nome": "Na50_Sintetica",
        "LUT": "data\\LUT_Na_50Ah.csv"
    },

    # Yinlong LTO
    11: {
        **modelos_bateria[3],
        "nome": "Yinlong_LTO_2.3V",
        "LUT": "data\\LUT_constante_2.3.csv"
    },
    12: {
        **modelos_bateria[3],
        "nome": "Yinlong_LTO_2.8V",
        "LUT": "data\\LUT_constante_2.8.csv"
    },
    13: {
        **modelos_bateria[3],
        "nome": "Yinlong_LTO_1.5V",
        "LUT": "data\\LUT_constante_1.5.csv"
    },
    23: {
        **modelos_bateria[3],
        "nome": "Yinlong_LTO_Sintetica",
        "LUT": "data\\LUT_LTO_Yinlong_23Ah.csv"
    },

    # Plannano LTO

    14: {
        **modelos_bateria[4],
        "nome": "Plannano_LTO_2.4V",
        "LUT": "data\\LUT_constante_2.4.csv"
    },
    15: {
        **modelos_bateria[4],
        "nome": "Plannano_LTO_2.9V",
        "LUT": "data\\LUT_constante_2.9.csv"
    },
    16: {
        **modelos_bateria[4],
        "nome": "Plannano_LTO_1.5V",
        "LUT": "data\\LUT_constante_1.5.csv"
    },
    24: {
        **modelos_bateria[4],
        "nome": "Plannano_LTO_Sintetica",
        "LUT": "data\\LUT_Plannano_LTO_40.csv"
    },

    #Neopwr LFP
    17: {
        **modelos_bateria[5],
        "nome": "Neopwr_LFP_3.2V",
        "LUT": "data\\LUT_constante_3.2.csv"
    },

    18: {
        **modelos_bateria[5],
        "nome": "Neopwr_LFP_3.65V",
        "LUT": "data\\LUT_constante_3.65.csv"
    },

    19: {
        **modelos_bateria[5],
        "nome": "Neopwr_LFP_2.5V",
        "LUT": "data\\LUT_constante_2.5.csv"
    },
    25: {
        **modelos_bateria[5],
        "nome": "Neopwr_LFP_Sintetica",
        "LUT": "data\\LUT_LFP_Neopwr_102Ah.csv"
    }
}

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

i_SoC_Bat = 20
i_SoC_aux = 3

# Definição dos parametros do problema
cot_dolar = 5.30                                                    # Valor sugerido pelo Guilherme
volume_maximo = (np.pi * (26/2)**2 * 65 * 1e-9) * 41000             # Volume máximo hipotetico, em L. pi * r^2 * h <- volume da bateria de referencia, vezes o numero maximo de baterias de referencia


# Variáveis para otimização
SoC_aux_ref = 50
BH = 0.5
Taxa = 0.5
arquivo = "UMAX_18-10-24.xlsx"
arquivo2 = "CR-3112_28-09-24_AGGREGATED.xlsx"
arquivo1 = "AGREGADOR ANALYSIS.xlsx"
diretorio_figuras = "Figuras/" + arquivo.split(".")[0]
data = "data/" + arquivo
sheet = "Log"

#Variáveis teste 
Nm_b = 21
Np_b = 4

Nm_aux = 1
Np_aux = 0

fc_mHz = 10000



class Processo():
    def __init__(self):
        self.simulation_cache = {}

        # Parâmetros econômicos
        self._preco_diesel = preco_diesel
        self._cot_dolar = cot_dolar
        self._preco_razao_elepot = preco_razao_elepot

    def setData(self, data: str, sheet: str):
            self._data = data
            self._sheet = sheet
            df = pd.read_excel(data, sheet_name=sheet)
            self._duracao_ciclo_operacao_hora = len(df) * 1 /3600 

    def configHist_BattAux(self, SoC_aux_ref = 50.0 , BH = 2.0) -> None:
            """
            Configura a histerese do sistema.\n
            :param float SoC_uc_ref: Setpoint para o estado de carga da bateria auxiliar. \\n
            :param float BH: Banda de histerese, em SoC, para a bateria auxiliar.  \n
            :param int Taxa: Taxa (1~8C) na qual o SC descarrega na bateria. \n
            """
            self._SoC_aux_ref = SoC_aux_ref
            self._BH = BH

    def _evaluate(self, Nm_b, Np_b, Nm_aux, Np_aux, f_corte, modelo_b, modelo_b_aux):                              # Ramos da bateria auxiliar em paralelo
           

            modelo = modelos_bateria_LUT[modelo_b]                # modelo selecionado da bateria
            modelo_aux = modelos_bateria[modelo_b_aux]
            # Cálculo do número total de componentes
            total_baterias = Np_b * Nm_b * Ns_b
            total_bat_aux = Np_aux * Nm_aux * Ns_aux
            f_corte_Hz = f_corte/1000

            # Calcula o volume total dos elementos armazenadores
            g1 = (modelo['volume_m3'] * total_baterias) + (modelo_aux['volume_m3'] * total_bat_aux)
            G =  g1 - volume_maximo


            # Cálculo do custo inicial (investimento)
            custo_inicial = (total_baterias * modelo['preco_usd'] * self._cot_dolar) + (total_bat_aux * modelo_aux['preco_usd'] * self._cot_dolar) + (total_elepot * self._preco_razao_elepot * self._cot_dolar)

            # Simulação para calcular energia rejeitada
            cache_key = (Nm_b, Np_b, Nm_aux, Np_aux, int(f_corte_Hz), modelo_b, modelo_b_aux)
            if cache_key not in self.simulation_cache:
                sim = Simulation()
                sim.setParam_Batt(C=modelo['capacidade_Ah'], Rcell=modelo['R_cell'], Ns=Ns_b, Np=Np_b, Nm=Nm_b, Vnom=modelo['tensao_nominal_V'], SoC=modelo['SOC_inicial'], C_rate_carga = modelo['c_rate_carga'], C_rate_descarga = modelo['c_rate_descarga'], LUT_path=modelo['LUT'])
                sim.set_Param_Batt_Aux(C=modelo_aux['capacidade_Ah'], Rcell=modelo_aux['R_cell'], Ns=Ns_aux, Np=Np_aux, Nm=Nm_aux, Vnom=modelo_aux['tensao_nominal_V'], SoC=modelo_aux['SOC_inicial'], C_rate_carga = modelo_aux['c_rate_carga'], C_rate_descarga = modelo_aux['c_rate_descarga'], LUT_path = modelo_aux['LUT'])
                sim.configHist_BattAux(self._SoC_aux_ref, self._BH)
                sim.simulate(self._data, self._sheet, f_corte_Hz)
                energia_rejeitada_carga = (
                    sum(sim._p_reject_charge) * 1000 * sim._dt / 3600
                )
                energia_descarga_nao_atendida = (
                    sum(sim._p_reject_discharge) * 1000 * sim._dt / 3600
                )
                energia_rejeitada = (
                    energia_rejeitada_carga + energia_descarga_nao_atendida
                )
                # Energia absorvida é a soma das potências negativas (absorvidas) pelos sistemas
                p_batt_arr = np.array(sim._p_batt)
                p_aux_arr = np.array(sim._p_aux)
                uf_diff = np.array(sim._batt_aux_diff) #?
                energia_absorvida = (
                    np.abs(np.sum(p_batt_arr[p_batt_arr < 0])) +
                    np.abs(np.sum(p_aux_arr[p_aux_arr < 0])) - 
                    np.abs(np.sum(uf_diff))
                ) / 3600  # Wh
                self.simulation_cache[cache_key] = (
                    energia_rejeitada,
                    energia_rejeitada_carga,
                    energia_descarga_nao_atendida,
                    energia_absorvida,
                    sim._SoC,
                    sim._SoC_aux
                )
            else:
                sim = Simulation()
                sim.setParam_Batt(C=modelo['capacidade_Ah'], Rcell=modelo['R_cell'], Ns=Ns_b, Np=Np_b, Nm=Nm_b, Vnom=modelo['tensao_nominal_V'], SoC=modelo['SOC_inicial'], C_rate_carga = modelo['c_rate_carga'], C_rate_descarga = modelo['c_rate_descarga'], LUT_path=modelo['LUT'])
                sim.set_Param_Batt_Aux(C=modelo_aux['capacidade_Ah'], Rcell=modelo_aux['R_cell'], Ns=Ns_aux, Np=Np_aux, Nm=Nm_aux, Vnom=modelo_aux['tensao_nominal_V'], SoC=modelo_aux['SOC_inicial'], C_rate_carga = modelo_aux['c_rate_carga'], C_rate_descarga = modelo_aux['c_rate_descarga'], LUT_path= modelo_aux['LUT'])
                (
                    energia_rejeitada,
                    energia_rejeitada_carga,
                    energia_descarga_nao_atendida,
                    energia_absorvida,
                    sim._SoC,
                    sim._SoC_aux
                ) = self.simulation_cache[cache_key]

            # Energia absorvida por ciclo (Wh)
            energia_absorvida_ciclo = energia_absorvida
            print(f"Energia absorvida por ciclo (Nm_b: {Nm_b}, Np_b: {Np_b}, Nm_aux: {Nm_aux} Np_aux: {Np_aux}, f_corte:{f_corte_Hz} Modelo da Bateria Principal: {modelo['nome']}, Modelo da Bateria Auxiliar: {modelo_aux['nome']}): {energia_absorvida_ciclo} Wh")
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
            ciclos_bat = []                      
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
                    ciclos_bat.append(0)

                else:
                    balanco_mes += economia_mensal

                    # Verifica substituição da bateria
                    numero_ciclos_batt_total +=  round(((max(sim._SoC) - min(sim._SoC)) / 100) * self.ciclos_por_mes) # Calcula o numero de Full Equivalent Cycles (FEC) já realizados.
                    ciclos_bat.append(numero_ciclos_batt_total)   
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

            print(f"VPL (Nm_b: {Nm_b}, Np_b: {Np_b}, Nm_aux: {Nm_aux} Np_aux: {Np_aux}, f_corte:{f_corte_Hz}, Modelo Principal: {modelo['nome']}, Modelo Auxiliar: {modelo_aux['nome']}): {vpl}")
            print(f'Volume Total: {g1}')
            print(f'---------------------------------------------------------')

            
            # Armazenar o fluxo de caixa se for a melhor solução até agora
            if not hasattr(self, 'melhor_vpl') or (vpl > self.melhor_vpl and G < 0):
                self.Nm_b = Nm_b
                self.Np_b = Np_b
                self.Nm_aux = Nm_aux
                self.Np_aux = Np_aux
                self.f_corte = f_corte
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

            return (
                energia_absorvida,
                energia_rejeitada,
                energia_rejeitada_carga,
                energia_descarga_nao_atendida,
                saude_bat,
                ciclos_bat
            )


if __name__ == "__main__":
    pro = Processo()
    bat = Batt()
    pro.configHist_BattAux(SoC_aux_ref, BH)
    os.makedirs(diretorio_figuras, exist_ok=True)
    pro.setData(data, sheet)

    # Armazenamento dos resultados de energia
    resultados_energia = []

    # Índice do modelo auxiliar (Np_aux = 0, portanto não participa da simulação)
    modelo_b_aux = 0

    # Executa a simulação para cada configuração de bateria
    for indice, modelo in modelos_bateria_LUT.items():

        (
            energia_absorvida,
            energia_rejeitada,
            energia_rejeitada_carga,
            energia_descarga_nao_atendida,
            _,
            _
        ) = pro._evaluate(
            Nm_b,
            Np_b,
            Nm_aux,
            Np_aux,
            fc_mHz,
            indice,
            modelo_b_aux
        )

        resultados_energia.append({
            "Modelo": modelo["nome"],
            "Energia absorvida (Wh)": energia_absorvida,
            "Energia rejeitada (Wh)": energia_rejeitada,
            "Energia de carga não absorvida (Wh)": energia_rejeitada_carga,
            "Energia não atendida na descarga (Wh)": energia_descarga_nao_atendida
        })

        print(f"\nModelo: {modelo['nome']}")
        print(f"Energia absorvida: {energia_absorvida:.2f} Wh")
        print(f"Energia rejeitada total: {energia_rejeitada:.2f} Wh")
        print(f"Energia rejeitada na carga: {energia_rejeitada_carga:.2f} Wh")
        print(f"Descarga não atendida: {energia_descarga_nao_atendida:.2f} Wh")

    # Organiza os resultados em DataFrame
    df_resultados = pd.DataFrame(resultados_energia)

    print("\n=== COMPARAÇÃO DAS ENERGIAS ===")
    print(df_resultados.to_string(index=False))

    # Preparação dos dados para os gráficos
    modelos = df_resultados["Modelo"]
    energia_absorvida = df_resultados["Energia absorvida (Wh)"]
    energia_rejeitada = df_resultados["Energia rejeitada (Wh)"]

    # Gráficos
    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True)

    # Energia absorvida
    axes[0].bar(modelos, energia_absorvida)
    axes[0].set_ylabel("Energia absorvida (Wh)")
    axes[0].set_title("Energia absorvida pelas baterias")
    axes[0].grid(axis="y", alpha=0.3)

    # Energia rejeitada total
    axes[1].bar(modelos, energia_rejeitada)
    axes[1].set_ylabel("Energia rejeitada (Wh)")
    axes[1].set_xlabel("Configuração da bateria")
    axes[1].set_title("Energia rejeitada pelo sistema")
    axes[1].grid(axis="y", alpha=0.3)

    plt.xticks(rotation=35, ha="right")
    plt.tight_layout()

    plt.savefig(
        diretorio_figuras + "/Comparacao_Energias_LUTs.png",
        dpi=300,
        bbox_inches="tight"
    )

    energia_carga_nao_absorvida = df_resultados[
        "Energia de carga não absorvida (Wh)"
    ]
    energia_descarga_nao_atendida = df_resultados[
        "Energia não atendida na descarga (Wh)"
    ]
    x_configuracoes = np.arange(len(modelos))
    largura_barra = 0.4
    fig_rejeicao, ax_rejeicao = plt.subplots(figsize=(16, 8))
    ax_rejeicao.bar(
        x_configuracoes - largura_barra / 2,
        energia_carga_nao_absorvida,
        largura_barra,
        label="Energia de carga não absorvida"
    )
    ax_rejeicao.bar(
        x_configuracoes + largura_barra / 2,
        energia_descarga_nao_atendida,
        largura_barra,
        label="Energia não atendida na descarga"
    )
    ax_rejeicao.set_ylabel("Energia (Wh)")
    ax_rejeicao.set_xlabel("Configuração da bateria")
    ax_rejeicao.set_title(
        "Energia de carga não absorvida e demanda não atendida na descarga"
    )
    ax_rejeicao.set_xticks(x_configuracoes)
    ax_rejeicao.set_xticklabels(modelos, rotation=35, ha="right")
    ax_rejeicao.grid(axis="y", alpha=0.3)
    ax_rejeicao.legend()
    fig_rejeicao.tight_layout()
    fig_rejeicao.savefig(
        diretorio_figuras + "/Comparacao_Energia_Carga_Nao_Absorvida_vs_Descarga_Nao_Atendida.png",
        dpi=300,
        bbox_inches="tight"
    )

    comparacoes_lut = [
        ("LFP40", "LFP40_3.2V", "LFP40_Sintetica"),
        ("LFP60", "LFP60_3.2V", "LFP60_Sintetica"),
        ("Na50", "Na50_2.85V", "Na50_Sintetica"),
        ("Yinlong LTO", "Yinlong_LTO_2.3V", "Yinlong_LTO_Sintetica"),
        ("Plannano LTO", "Plannano_LTO_2.4V", "Plannano_LTO_Sintetica"),
        ("Neopwr LFP", "Neopwr_LFP_3.2V", "Neopwr_LFP_Sintetica"),
    ]
    resultados_por_modelo = df_resultados.set_index("Modelo")
    baterias = [comparacao[0] for comparacao in comparacoes_lut]
    energia_absorvida_nominal = [
        resultados_por_modelo.loc[nome_nominal, "Energia absorvida (Wh)"]
        for _, nome_nominal, _ in comparacoes_lut
    ]
    energia_absorvida_sintetica = [
        resultados_por_modelo.loc[nome_sintetica, "Energia absorvida (Wh)"]
        for _, _, nome_sintetica in comparacoes_lut
    ]
    energia_rejeitada_nominal = [
        resultados_por_modelo.loc[nome_nominal, "Energia rejeitada (Wh)"]
        for _, nome_nominal, _ in comparacoes_lut
    ]
    energia_rejeitada_sintetica = [
        resultados_por_modelo.loc[nome_sintetica, "Energia rejeitada (Wh)"]
        for _, _, nome_sintetica in comparacoes_lut
    ]

    x = np.arange(len(baterias))
    largura_barra = 0.4
    fig_comparacao, axes_comparacao = plt.subplots(
        2, 1, figsize=(14, 9), sharex=True
    )

    axes_comparacao[0].bar(
        x - largura_barra / 2,
        energia_absorvida_nominal,
        largura_barra,
        label="LUT constante nominal"
    )
    axes_comparacao[0].bar(
        x + largura_barra / 2,
        energia_absorvida_sintetica,
        largura_barra,
        label="LUT sintética"
    )
    axes_comparacao[0].set_ylabel("Energia absorvida (Wh)")
    axes_comparacao[0].set_title("Energia absorvida")
    axes_comparacao[0].grid(axis="y", alpha=0.3)
    axes_comparacao[0].legend()

    axes_comparacao[1].bar(
        x - largura_barra / 2,
        energia_rejeitada_nominal,
        largura_barra,
        label="LUT constante nominal"
    )
    axes_comparacao[1].bar(
        x + largura_barra / 2,
        energia_rejeitada_sintetica,
        largura_barra,
        label="LUT sintética"
    )
    axes_comparacao[1].set_ylabel("Energia rejeitada (Wh)")
    axes_comparacao[1].set_xlabel("Bateria")
    axes_comparacao[1].set_title("Energia rejeitada total")
    axes_comparacao[1].set_xticks(x)
    axes_comparacao[1].set_xticklabels(baterias)
    axes_comparacao[1].grid(axis="y", alpha=0.3)
    axes_comparacao[1].legend()

    fig_comparacao.suptitle("LUT constante nominal vs. LUT sintética")
    fig_comparacao.tight_layout()
    fig_comparacao.savefig(
        diretorio_figuras + "/Comparacao_Energias_LUT_Nominal_vs_Sintetica.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()