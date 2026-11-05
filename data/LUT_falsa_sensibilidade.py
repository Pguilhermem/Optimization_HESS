import pandas as pd

# Ler LUT original
df = pd.read_csv("data/LUT_saude_batt.csv", sep=";")

# Saúde inicial
saude_inicial = df["Saude"].iloc[0]

# Fator de aceleração da degradação
fator_degradacao = 1.25

# Criar LUT artificial
df_nova = df.copy()

df_nova["Saude"] = (
    saude_inicial
    - fator_degradacao * (saude_inicial - df["Saude"])
).clip(lower=0, upper=100)

# Salvar nova LUT
df_nova.to_csv(
    "data/LUT_saude_batt_sensibilidade.csv",
    sep=";",
    index=False
)

print("LUT artificial criada com sucesso!")