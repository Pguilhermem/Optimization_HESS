import os
import sys
from pathlib import Path
from matplotlib.lines import Line2D
from matplotlib.legend_handler import HandlerTuple
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from testes.Uma_bateria import Ns_aux, Ns_b
from src.main import (
    cot_dolar,
    dias_por_mes,
    horizonte_analise_meses,
    modelos_bateria,
    preco_diesel,
    preco_razao_elepot,
    rendimento_diesel,
    taxa_disponibilidade,
    taxa_desconto_mensal,
    total_elepot,
    volume_maximo,
    volume_maximo as volume_maximo_m3,
)
from src.simulation import Simulation

SoC_aux_ref = 50
BH = 0.5
arquivo = "UMAX_18-10-24.xlsx"
arquivo2 = "CR-3112_28-09-24_AGGREGATED.xlsx"
arquivo3 = "AGREGADOR ANALYSIS.xlsx"
diretorio_figuras = "Figuras/" + arquivo.split(".")[0]
data = "data/" + arquivo
sheet = "Log"

Nm_b = 21
Np_b = 4
Nm_aux = 11
Np_aux = 2

# Frequências de corte em mHz; a lista pode ter qualquer quantidade de valores.
frequencias_mHz = [0.1, 0.5, 1, 2, 3, 5, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20, 30, 40, 50]

# Fração do volume máximo destinada à bateria principal.
d = 0.65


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
           

            modelo = modelos_bateria[modelo_b]                    # modelo selecionado da bateria
            modelo_aux = modelos_bateria[modelo_b_aux]
            # Cálculo do número total de componentes
            total_baterias = Np_b * Nm_b * Ns_b
            total_bat_aux = Np_aux * Nm_aux * Ns_aux
            f_corte_mHz = f_corte
            f_corte_Hz = f_corte_mHz/1000

            # Calcula o volume total dos elementos armazenadores
            g1 = (modelo['volume_m3'] * total_baterias) + (modelo_aux['volume_m3'] * total_bat_aux)
            G =  g1 - volume_maximo


            # Cálculo do custo inicial (investimento)
            custo_inicial = (total_baterias * modelo['preco_usd'] * self._cot_dolar) + (total_bat_aux * modelo_aux['preco_usd'] * self._cot_dolar) + (total_elepot * self._preco_razao_elepot * self._cot_dolar)

            # Simulação para calcular energia rejeitada
            cache_key = (Nm_b, Np_b, Nm_aux, Np_aux, f_corte_mHz, modelo_b, modelo_b_aux)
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
                plot_data = {
                    "time_s": np.arange(len(sim._i_bat)) * sim._dt,
                    "current_a": np.asarray(sim._i_bat).copy(),
                    "power_kw": np.asarray(sim._p_batt).copy() / 1000,
                    "power_aux_kw": np.asarray(sim._p_aux).copy() / 1000,
                    "rejected_power_kw": np.asarray(sim._p_bat_reject).copy(),
                    "rejected_power_aux_kw": np.asarray(sim._p_aux_reject).copy(),
                    "soc_percent": np.asarray(sim._SoC).copy(),
                    "soc_aux_percent": np.asarray(sim._SoC_aux).copy(),
                    "voltage_v": np.asarray(sim._v_banco_bat).copy(),
                    "absorbed_power_bat_kw": np.maximum(-p_batt_arr, 0) / 1000,
                    "absorbed_power_aux_kw": np.maximum(-p_aux_arr, 0) / 1000,
                    "terminal_power_bat_kw": np.asarray(
                        sim._p_batt_terminal
                    ).copy() / 1000,
                    "terminal_power_aux_kw": np.asarray(
                        sim._p_aux_terminal
                    ).copy() / 1000,
                }
                self.simulation_cache[cache_key] = (
                    energia_rejeitada,
                    energia_rejeitada_carga,
                    energia_descarga_nao_atendida,
                    energia_absorvida,
                    sim._SoC,
                    sim._SoC_aux,
                    plot_data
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
                    sim._SoC_aux,
                    plot_data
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
                saude_aux,
                ciclos_bat,
                plot_data
            )


def listar_configuracoes_banco(modelo, Ns, limite_volume_m3):
    volume_por_fator = Ns * modelo["volume_m3"]
    max_produto = int(np.floor((limite_volume_m3 + 1e-12) / volume_por_fator))
    configuracoes = []

    for Np_candidato in range(1, max_produto + 1):
        for Nm_candidato in range(1, max_produto // Np_candidato + 1):
            configuracoes.append({
                "Nm": Nm_candidato,
                "Np": Np_candidato,
                "volume_m3": Np_candidato * Nm_candidato * volume_por_fator,
            })

    return configuracoes


def buscar_configuracao_conjunta(
    modelo_b,
    modelo_aux,
    limite_volume_m3,
    fracao_principal,
    Nm_b_preferido,
    Np_b_preferido,
    Nm_aux_preferido,
    Np_aux_preferido,
):
    if not 0 <= fracao_principal <= 1:
        raise ValueError("A fração de volume da bateria principal deve estar entre 0 e 1.")

    configuracoes_b = listar_configuracoes_banco(modelo_b, Ns_b, limite_volume_m3)
    configuracoes_aux = listar_configuracoes_banco(modelo_aux, Ns_aux, limite_volume_m3)
    banco_ausente = {"Nm": 1, "Np": 0, "volume_m3": 0.0}
    if fracao_principal == 0:
        configuracoes_b = [banco_ausente]
    elif fracao_principal == 1:
        configuracoes_aux = [banco_ausente]

    volume_alvo_principal_m3 = fracao_principal * limite_volume_m3
    volume_alvo_auxiliar_m3 = (1 - fracao_principal) * limite_volume_m3
    menor_desvio_volume_m3 = float("inf")
    melhores_configuracoes = []

    for config_b in configuracoes_b:
        for config_aux in configuracoes_aux:
            volume_total_m3 = config_b["volume_m3"] + config_aux["volume_m3"]
            if volume_total_m3 > limite_volume_m3 + 1e-12:
                continue

            configuracao = {
                "principal": config_b,
                "auxiliar": config_aux,
                "volume_total_m3": volume_total_m3,
            }
            desvio_volume_m3 = (
                abs(config_b["volume_m3"] - volume_alvo_principal_m3)
                + abs(config_aux["volume_m3"] - volume_alvo_auxiliar_m3)
            )
            if desvio_volume_m3 < menor_desvio_volume_m3 - 1e-12:
                menor_desvio_volume_m3 = desvio_volume_m3
                melhores_configuracoes = [configuracao]
            elif abs(desvio_volume_m3 - menor_desvio_volume_m3) <= 1e-12:
                melhores_configuracoes.append(configuracao)

    if not melhores_configuracoes:
        raise ValueError("Não há configuração válida dentro do limite de volume.")

    selecionada = min(
        melhores_configuracoes,
        key=lambda item: (
            -item["volume_total_m3"],
            abs(item["principal"]["Np"] - Np_b_preferido),
            abs(item["principal"]["Nm"] - Nm_b_preferido),
            abs(item["auxiliar"]["Np"] - Np_aux_preferido),
            abs(item["auxiliar"]["Nm"] - Nm_aux_preferido),
        ),
    )
    return selecionada, len(melhores_configuracoes)


if __name__ == "__main__":
    os.makedirs(diretorio_figuras, exist_ok=True)
    indice_modelo_b = 5
    indice_modelo_aux = 2
    modelo_b = modelos_bateria[indice_modelo_b]
    modelo_aux = modelos_bateria[indice_modelo_aux]
    nome_perfil = os.path.basename(arquivo).upper()
    prefixos_perfil = (
        ("AGREGADOR", "A"),
        ("CR-", "C"),
        ("UMAX", "U"),
    )
    codigo_perfil = next(
        (
            codigo
            for prefixo, codigo in prefixos_perfil
            if nome_perfil.startswith(prefixo)
        ),
        None,
    )
    if codigo_perfil is None:
        raise ValueError(
            f"Não foi possível identificar o perfil a partir do arquivo: {arquivo}"
        )

    def marcar_perfil(ax):
        ax.text(
            0.02,
            0.96,
            codigo_perfil,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=11,
            fontweight="bold",
            bbox={
                "boxstyle": "round,pad=0.25",
                "facecolor": "white",
                "edgecolor": "black",
                "alpha": 0.9,
            },
        )

    configuracao, numero_equivalentes = buscar_configuracao_conjunta(
        modelo_b,
        modelo_aux,
        volume_maximo_m3,
        d,
        Nm_b,
        Np_b,
        Nm_aux,
        Np_aux,
    )
    Nm_b = configuracao["principal"]["Nm"]
    Np_b = configuracao["principal"]["Np"]
    Nm_aux = configuracao["auxiliar"]["Nm"]
    Np_aux = configuracao["auxiliar"]["Np"]
    volume_principal_L = configuracao["principal"]["volume_m3"] * 1000
    volume_auxiliar_L = configuracao["auxiliar"]["volume_m3"] * 1000
    volume_total_L = configuracao["volume_total_m3"] * 1000
    volume_maximo_L = volume_maximo_m3 * 1000

    print(f"Volume máximo: {volume_maximo_L:.2f} L")
    print(
        f"Principal ({modelo_b['nome']}): Nm={Nm_b}, Np={Np_b}, "
        f"volume={volume_principal_L:.2f} L"
    )
    print(
        f"Auxiliar ({modelo_aux['nome']}): Nm={Nm_aux}, Np={Np_aux}, "
        f"volume={volume_auxiliar_L:.2f} L"
    )
    print(
        f"Volume total={volume_total_L:.2f} L "
        f"({volume_total_L / volume_maximo_L:.2%} do máximo); "
        f"livre={max(0.0, volume_maximo_L - volume_total_L):.2f} L"
    )
    print(
        "Configurações empatadas na menor diferença para a divisão de volume: "
        f"{numero_equivalentes}"
    )

    if not frequencias_mHz:
        raise ValueError("Informe pelo menos uma frequência em frequencias_mHz.")
    if any(frequencia <= 0 for frequencia in frequencias_mHz):
        raise ValueError("Todas as frequências devem ser positivas.")

    processo = Processo()
    processo.configHist_BattAux(SoC_aux_ref, BH)
    processo.setData(data, sheet)
    resultados = []
    for frequencia_mHz in frequencias_mHz:
        (
            energia_absorvida,
            _,
            _,
            _,
            saude_principal,
            saude_auxiliar,
            _,
            plot_data,
        ) = processo._evaluate(
                Nm_b,
                Np_b,
                Nm_aux,
                Np_aux,
                frequencia_mHz,
                indice_modelo_b,
                indice_modelo_aux,
        )
        potencia_eletrica_principal = plot_data["terminal_power_bat_kw"]
        potencia_eletrica_auxiliar = plot_data["terminal_power_aux_kw"]
        potencia_absorvida_principal = plot_data["absorbed_power_bat_kw"]
        potencia_absorvida_auxiliar = plot_data["absorbed_power_aux_kw"]
        resultados.append({
            "frequencia_mHz": frequencia_mHz,
            "energia_absorvida_Wh": energia_absorvida,
            "tempo": plot_data["time_s"],
            "soc_principal": plot_data["soc_percent"],
            "soc_auxiliar": plot_data["soc_aux_percent"],
            "saude_principal": saude_principal,
            "saude_auxiliar": saude_auxiliar,
            "potencia_eletrica_principal": potencia_eletrica_principal,
            "potencia_eletrica_auxiliar": potencia_eletrica_auxiliar,
            "potencia_absorvida_principal": potencia_absorvida_principal,
            "potencia_absorvida_auxiliar": potencia_absorvida_auxiliar,
            "rejeicao_principal": plot_data["rejected_power_kw"],
            "rejeicao_auxiliar": plot_data["rejected_power_aux_kw"],
            "pico_eletrico_principal_kw": np.max(
                np.abs(potencia_eletrica_principal)
            ),
            "pico_eletrico_auxiliar_kw": np.max(
                np.abs(potencia_eletrica_auxiliar)
            ),
            "media_eletrica_principal_kw": np.mean(
                np.abs(potencia_eletrica_principal)
            ),
            "media_eletrica_auxiliar_kw": np.mean(
                np.abs(potencia_eletrica_auxiliar)
            ),
            "pico_absorvido_principal_kw": np.max(potencia_absorvida_principal),
            "pico_absorvido_auxiliar_kw": np.max(potencia_absorvida_auxiliar),
            "media_absorvida_principal_kw": np.mean(potencia_absorvida_principal),
            "media_absorvida_auxiliar_kw": np.mean(potencia_absorvida_auxiliar),
        })
        print(
            f"Simulação concluída para fc = {frequencia_mHz:g} mHz; "
            f"energia absorvida do sistema = {energia_absorvida:.2f} Wh"
        )

    frequencias_plot = np.array(
        sorted({float(resultado["frequencia_mHz"]) for resultado in resultados})
    )
    faixas_cores = [
        (1, "Reds", "ate 1"),
        (5, "Oranges", "acima de 1 ate 5"),
        (10, "Greens", "acima de 5 ate 10"),
        (15, "Blues", "acima de 10 ate 15"),
        (20, "Purples", "acima de 15 ate 20"),
        (float("inf"), "Greys", "acima de 20"),
    ]
    cores_frequencia = {}
    legenda_faixas = []
    rotulos_faixas = []
    limite_inferior = float("-inf")
    for limite_superior, nome_mapa, rotulo_faixa in faixas_cores:
        frequencias_faixa = [
            frequencia
            for frequencia in frequencias_plot
            if limite_inferior < frequencia <= limite_superior
        ]
        mapa_faixa = plt.get_cmap(nome_mapa)
        tons = np.linspace(0.42, 0.88, len(frequencias_faixa))
        if len(frequencias_faixa) == 1:
            tons = np.array([0.65])
        for frequencia, tom in zip(frequencias_faixa, tons):
            cores_frequencia[frequencia] = mapa_faixa(tom)
        legenda_faixas.append(
            tuple(
                Line2D([0], [0], color=mapa_faixa(tom), linewidth=2.5)
                for tom in (0.42, 0.65, 0.88)
            )
        )
        rotulos_faixas.append(rotulo_faixa)
        limite_inferior = limite_superior

    nome_base = arquivo.rsplit(".", 1)[0]
    graficos = [
        (
            "soc",
            "Estado de carga (SoC)",
            "SoC [%]",
            "soc_principal",
            "soc_auxiliar",
        ),
        (
            "potencia_absorvida",
            "Potência absorvida usada no cálculo de energia",
            "Potência absorvida [kW]",
            "potencia_absorvida_principal",
            "potencia_absorvida_auxiliar",
        ),
        (
            "potencia_eletrica_terminal",
            "Potência elétrica nos terminais",
            "Potência elétrica [kW]",
            "potencia_eletrica_principal",
            "potencia_eletrica_auxiliar",
        ),
        (
            "potencia_rejeitada",
            "Potência rejeitada",
            "Potência rejeitada [kW]",
            "rejeicao_principal",
            "rejeicao_auxiliar",
        ),
    ]

    for sufixo, titulo, ylabel, chave_principal, chave_auxiliar in graficos:
        fig, axes = plt.subplots(
            2,
            1,
            figsize=(14, 9),
            sharex=True,
        )
        for resultado in resultados:
            cor = cores_frequencia[float(resultado["frequencia_mHz"])]
            axes[0].plot(
                resultado["tempo"],
                resultado[chave_principal],
                color=cor,
                linewidth=1.1,
                alpha=0.85,
            )
            axes[1].plot(
                resultado["tempo"],
                resultado[chave_auxiliar],
                color=cor,
                linewidth=1.1,
                alpha=0.85,
            )

        for ax in axes:
            ax.set_ylabel(ylabel)
            ax.grid()
            marcar_perfil(ax)
        axes[0].set_title(f"{titulo} - bateria principal ({modelo_b['nome']})")
        axes[1].set_title(f"{titulo} - bateria auxiliar ({modelo_aux['nome']})")
        axes[1].set_xlabel("Tempo [s]")
        if sufixo != "soc":
            axes[0].axhline(0, color="black", linewidth=0.8)
            axes[1].axhline(0, color="black", linewidth=0.8)

        fig.legend(
            handles=legenda_faixas,
            labels=rotulos_faixas,
            handler_map={tuple: HandlerTuple(ndivide=None)},
            loc="center right",
            title="Faixas de frequencia [mHz]\n(claro a escuro = fc crescente)",
            fontsize=8,
            title_fontsize=9,
        )
        fig.tight_layout(rect=(0, 0, 0.82, 1))
        fig.savefig(
            os.path.join(
                diretorio_figuras,
                f"Teste_filtro_comparacao_{sufixo}_{nome_base}.png",
            ),
            dpi=300,
            bbox_inches="tight",
        )

    print("\nPotência elétrica terminal por frequência")
    print(
        "fc [mHz] | Pico |P| principal/auxiliar [kW] | "
        "Média |P| principal/auxiliar [kW]"
    )
    for resultado in resultados:
        print(
            f"{resultado['frequencia_mHz']:>8g} | "
            f"{resultado['pico_eletrico_principal_kw']:.3f} / "
            f"{resultado['pico_eletrico_auxiliar_kw']:.3f} | "
            f"{resultado['media_eletrica_principal_kw']:.3f} / "
            f"{resultado['media_eletrica_auxiliar_kw']:.3f}"
        )

    print("\nPotência e energia absorvidas por frequência")
    print(
        "fc [mHz] | Pico principal/auxiliar [kW] | "
        "Média principal/auxiliar [kW] | Energia total do sistema [Wh]"
    )
    for resultado in resultados:
        print(
            f"{resultado['frequencia_mHz']:>8g} | "
            f"{resultado['pico_absorvido_principal_kw']:.3f} / "
            f"{resultado['pico_absorvido_auxiliar_kw']:.3f} | "
            f"{resultado['media_absorvida_principal_kw']:.3f} / "
            f"{resultado['media_absorvida_auxiliar_kw']:.3f} | "
            f"{resultado['energia_absorvida_Wh']:.2f}"
        )

    resumo_metricas = [
        (
            "pico_eletrico",
            "Pico elétrico |P|",
            "Pico [kW]",
            "pico_eletrico_principal_kw",
            "pico_eletrico_auxiliar_kw",
        ),
        (
            "media_eletrica",
            "Média elétrica |P|",
            "Média [kW]",
            "media_eletrica_principal_kw",
            "media_eletrica_auxiliar_kw",
        ),
        (
            "pico_absorvido",
            "Pico de potência absorvida",
            "Pico [kW]",
            "pico_absorvido_principal_kw",
            "pico_absorvido_auxiliar_kw",
        ),
        (
            "media_absorvida",
            "Média de potência absorvida",
            "Média [kW]",
            "media_absorvida_principal_kw",
            "media_absorvida_auxiliar_kw",
        ),
    ]
    fig_resumo, axes_resumo = plt.subplots(2, 2, figsize=(14, 9), sharex=True)
    for ax, (_, titulo, ylabel, chave_principal, chave_auxiliar) in zip(
        axes_resumo.flat, resumo_metricas
    ):
        ax.plot(
            [resultado["frequencia_mHz"] for resultado in resultados],
            [resultado[chave_principal] for resultado in resultados],
            marker="o",
            color="tab:blue",
            label="Bateria principal",
        )
        ax.plot(
            [resultado["frequencia_mHz"] for resultado in resultados],
            [resultado[chave_auxiliar] for resultado in resultados],
            marker="s",
            color="tab:orange",
            label="Bateria auxiliar",
        )
        ax.set_title(titulo)
        ax.set_xlabel("Frequência de corte [mHz]")
        ax.set_ylabel(ylabel)
        ax.grid()
        ax.legend()
        marcar_perfil(ax)

    fig_resumo.tight_layout()
    fig_resumo.savefig(
        os.path.join(
            diretorio_figuras,
            f"Teste_filtro_resumo_pico_media_{nome_base}.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    fig_energia, ax_energia = plt.subplots(figsize=(12, 6))
    ax_energia.plot(
        [resultado["frequencia_mHz"] for resultado in resultados],
        [resultado["energia_absorvida_Wh"] for resultado in resultados],
        marker="o",
        color="tab:blue",
    )
    ax_energia.set_title("Energia absorvida pelo sistema por perfil")
    ax_energia.set_xlabel("Frequência de corte [mHz]")
    ax_energia.set_ylabel("Energia absorvida [Wh]")
    ax_energia.grid()
    marcar_perfil(ax_energia)
    fig_energia.tight_layout()
    fig_energia.savefig(
        os.path.join(
            diretorio_figuras,
            f"Teste_filtro_comparacao_energia_absorvida_{nome_base}.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    fig, axes = plt.subplots(
        2,
        1,
        figsize=(14, 9),
        sharex=True,
    )
    meses = np.arange(horizonte_analise_meses)
    for resultado in resultados:
        cor = cores_frequencia[float(resultado["frequencia_mHz"])]
        axes[0].plot(
            meses,
            resultado["saude_principal"],
            color=cor,
            linewidth=1.1,
            alpha=0.85,
        )
        axes[1].plot(
            meses,
            resultado["saude_auxiliar"],
            color=cor,
            linewidth=1.1,
            alpha=0.85,
        )

    axes[0].set_title(f"Saúde estimada - bateria principal ({modelo_b['nome']})")
    axes[1].set_title(f"Saúde estimada - bateria auxiliar ({modelo_aux['nome']})")
    for ax in axes:
        ax.set_ylabel("Saúde [%]")
        ax.set_ylim(70, 100)
        ax.grid()
        marcar_perfil(ax)
    axes[1].set_xlabel("Mês")
    fig.suptitle(f"Projeção de saúde no horizonte de {horizonte_analise_meses} meses")
    fig.legend(
        handles=legenda_faixas,
        labels=rotulos_faixas,
        handler_map={tuple: HandlerTuple(ndivide=None)},
        loc="center right",
        title="Faixas de frequencia [mHz]\n(claro a escuro = fc crescente)",
        fontsize=8,
        title_fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 0.82, 1))
    fig.savefig(
        os.path.join(
            diretorio_figuras,
            f"Teste_filtro_comparacao_vida_util_{nome_base}.png",
        ),
        dpi=300,
        bbox_inches="tight",
    )

    plt.show()
    