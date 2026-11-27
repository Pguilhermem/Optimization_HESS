from simulation import Simulation
import matplotlib.pyplot as plt
from batt import Batt
import pandas as pd
import os

modelos_bateria = {
    0: {
        "nome": "LFP_40Ah",
        "quimica": "LFP",
        "capacidade_Ah": 40,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "c_rate": 6,
        "preco_usd": 36.62,
        "volume_m3": 0.596,    #L, Volume da célula?
        "peso_kg": 1.085,       #kg
        "vida_ciclos": 4000,
        "SOC_inicial": 20,
        "R_cell": 0.7e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv"
    },
    1: {
        "nome": "LFP_60Ah",                 #Genérico para teste
        "quimica": "LFP",
        "capacidade_Ah": 60,
        "tensao_nominal_V": 3.2,
        "tensao_maxima_V": 3.65,
        "c_rate": 4,
        "preco_usd": 28.5,
        "volume_m3": 0.596,    #L
        "peso_kg": 1.5,       #kg
        "vida_ciclos": 2000,  
        "SOC_inicial": 20,
        "R_cell": 0.7e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv"
    },
    2: {
        "nome": "Na_50Ah",                 #Genérico para teste
        "quimica": "Na",
        "capacidade_Ah": 50,
        "tensao_nominal_V": 2.85,
        "tensao_maxima_V": 3.5,
        "c_rate": 0.5,
        "preco_usd": 27.5,
        "volume_m3": 0.596,    #L
        "peso_kg": 1.65,       #kg
        "vida_ciclos": 8000,  
        "SOC_inicial": 20,
        "R_cell": 0.7e-3, # Ohms, resistência interna da célula
        "LUT": "data\\LUT_batt.csv"
    }
}

# Ler arquivo Excel original
df = pd.read_excel("data/C21-LFP40Ah-SOC-OCV.xlsx")

# Parâmetros do teste
dt = 1                         # Intervalo de amostragem (s)
tempo_simulacao = 3600         # Duração do teste (s)
c_rate_teste = 0.5             # Taxa de carregamento de teste

resultados = {}

#Variáveis para plotar tensão
resultados_tensao = {}
tempo = list(range(tempo_simulacao))


# Definir as LUTs e suas respectivas colunas
luts_excel = {
    "LUT_1C_Rested.csv": ("SOC", "1C放电静态\n1C Discharge (Rested)"),
    "LUT_05C_Rested.csv": ("SOC", "0.5C放电静态\n0.5C Discharge (Rested)"),
    "LUT_1C_Dynamic.csv": ("SOC.1", "0.5C放电动态\n1C Discharge (Dynamic)"),
    "LUT_05C_Dynamic.csv": ("SOC.1", "1C放电动态\n0.5C Discharge (Dynamic)")
}

# Gerar os arquivos CSV
# Gerar as quatro LUTs a partir do Excel
for arquivo, (coluna_soc, coluna_tensao) in luts_excel.items():

    df_lut = df[[coluna_soc, coluna_tensao]].copy()
    df_lut.columns = ["SoC", "Tensao"]

    # Converter somente as LUTs extraídas do Excel
    df_lut["SoC"] = df_lut["SoC"] * 100

    caminho = os.path.join("data", arquivo)

    df_lut.to_csv(caminho, sep=";", index=False)

    print(f"LUT gerada e convertida: {caminho}")
# Dicionário com os caminhos de todas as LUTs
luts = {
    "LUT_batt": "data/LUT_batt.csv",
    "LUT_1C_Rested": "data/LUT_1C_Rested.csv",
    "LUT_05C_Rested": "data/LUT_05C_Rested.csv",
    "LUT_1C_Dynamic": "data/LUT_1C_Dynamic.csv",
    "LUT_05C_Dynamic": "data/LUT_05C_Dynamic.csv"
}

# Dicionário para análise do impacto dos ciclos de vida útil
luts_saude = {
    "LUT_saude_1": "data/LUT_saude_batt.csv",
    "LUT_saude_2": "data/LUT_saude_batt_sensibilidade.csv",
}

resultados_saude = {}

# Conferir se todos os arquivos existem
for nome, caminho in luts.items():

    if not os.path.exists(caminho):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho}")

    print(f"Encontrado: {caminho}")

"""
for i in range(len(modelos_bateria)):
    modelo = modelos_bateria[i]
    sim = Simulation()
    sim.plot_LUT(modelo["LUT"])

plt.show(block=True)
"""

for i, modelo in modelos_bateria.items():

    for nome_lut, caminho_lut in luts.items():

        batt = Batt()

        # Corrente de carregamento
        corrente_carga = -modelo["capacidade_Ah"] * modelo["c_rate"]

        # Inicialização da bateria
        batt.setParams(
            C=modelo["capacidade_Ah"],
            Rcell=modelo["R_cell"],
            Ns=1,
            Np=1,
            Nm=1,
            Vnom=modelo["tensao_nominal_V"],
            SoC=modelo["SOC_inicial"],
            C_rate_carga=modelo["c_rate"],
            C_rate_descarga=modelo["c_rate"]
        )
        batt.set_LUT(caminho_lut)  # Ajustar ao nome do seu método
        print(f"\n{nome_lut}")

        # Variáveis acumuladoras
        energy_recovered = 0.0
        energia_rejeitada = 0.0
        historico_tensao = []

        # Simulação
        for t in range(0, tempo_simulacao, dt):

            SoC, v_banco, p_reject, i_bat, p_actual, p_terminal = batt.updateEnergy(
                current=corrente_carga,
                dt=dt
            )
            if t == 0:
                print(f"\nModelo: {modelo['nome']}")
                print(f"LUT: {nome_lut}")
                print(f"SoC: {SoC:.2f}%")
                print(f"OCV: {batt._v_ocv:.6f} V")
                print(f"Tensão do banco: {v_banco:.6f} V")
                print(f"Corrente: {i_bat:.6f} A")
                print(f"Resistência: {batt._r_banco:.6f} Ohms")
                v_lut = batt.LUT(20, caminho_lut)
                print(f"Tensão esperada pela LUT em 20%: {v_lut:.6f} V")

            historico_tensao.append(v_banco)
            if t in [0, 1, 100, 1000, 3599]:
                print(
                    f"LUT: {nome_lut} | "
                    f"t: {t} s | "
                    f"SoC: {SoC:.6f}% | "
                    f"V_OCV: {batt._v_ocv:.8f} V | "
                    f"V_banco: {v_banco:.8f} V | "
                    f"P_actual: {p_actual:.8f} W | "
                    f"P_terminal: {p_terminal:.8f} W | "
                    f"P_reject: {p_reject:.8f} W"
                )

            if p_actual < 0:
                energy_recovered += -p_actual * dt / 3600

            energia_rejeitada += p_reject * 1000 * dt / 3600

        # Armazenar resultados
        chave = f"{modelo['nome']}_{nome_lut}"

        resultados[chave] = {
            "SoC_final": SoC,
            "Energia_recuperada_Wh": energy_recovered,
            "Energia_rejeitada_Wh": energia_rejeitada
        }
        resultados_tensao[chave] = historico_tensao


# Resultados
for nome, resultado in resultados.items():

    print(f"\nSimulação: {nome}")
    print(f"SoC final: {resultado['SoC_final']:.2f}%")
    print(f"Energia recuperada: {resultado['Energia_recuperada_Wh']:.2f} Wh")
    print(f"Energia rejeitada: {resultado['Energia_rejeitada_Wh']:.2f} Wh")


# Gerar um gráfico para cada modelo de bateria
for i, modelo in modelos_bateria.items():

    plt.figure(figsize=(10, 5))

    for nome_lut in luts.keys():

        chave = f"{modelo['nome']}_{nome_lut}"

        tensoes = resultados_tensao[chave]

        plt.plot(tempo, tensoes, label=nome_lut)

    plt.xlabel("Tempo (s)")
    plt.ylabel("Tensão no banco (V)")
    plt.title(f"Comparação das LUTs - {modelo['nome']}")
    plt.grid()
    plt.legend()
    plt.tight_layout()

plt.show(block=False)


# SAÚDE DA BATERIA


for i, modelo in modelos_bateria.items():

    maximum_cycles = modelo["vida_ciclos"]

    # Define a resolução da análise
    passo = max(1, maximum_cycles // 500)

    ciclos = list(range(0, maximum_cycles, passo))

    for nome_lut, caminho_lut in luts_saude.items():

        batt = Batt()

        historico_saude = []

        for ciclo in ciclos:

            saude = batt.batteryHealth(
                cycles_used=ciclo,
                maximum_cycles=maximum_cycles,
                LUT_saude_path=caminho_lut
            )

            historico_saude.append(saude)

        chave = f"{modelo['nome']}_{nome_lut}"

        resultados_saude[chave] = historico_saude

        print(
            f"{modelo['nome']} | {nome_lut} | "
            f"Saúde inicial: {historico_saude[0]:.2f}% | "
            f"Saúde final: {historico_saude[-1]:.2f}%"
        )


# Gerar um gráfico para cada modelo de bateria
for i, modelo in modelos_bateria.items():

    plt.figure(figsize=(10, 5))

    for nome_lut in luts_saude.keys():

        chave = f"{modelo['nome']}_{nome_lut}"

        saude = resultados_saude[chave]

        maximum_cycles = modelo["vida_ciclos"]
        passo = max(1, maximum_cycles // 500)
        ciclos = list(range(0, maximum_cycles, passo))

        plt.plot(ciclos, saude, label=nome_lut)

    plt.xlabel("Ciclos utilizados")
    plt.ylabel("Saúde da bateria (%)")
    plt.title(f"Comparação das LUTs de saúde - {modelo['nome']}")
    plt.grid()
    plt.legend()
    plt.tight_layout()

plt.show()