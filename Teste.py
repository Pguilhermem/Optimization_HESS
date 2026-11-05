import pandas as pd

df = pd.read_csv("data/LUT_batt.csv", sep=";")

df["SoC"] = 100 - df["SoC"]

df.to_csv("data/LUT_batt.csv", sep=";", index=False)

print("LUT_batt.csv invertida com sucesso!")
