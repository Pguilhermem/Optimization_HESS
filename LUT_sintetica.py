# Código pra criar LUT sintética

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

def Nova_LUT(Saude_i, Saude_final, vida):

    ciclos = np.linspace(0, vida, 401)

    a = (Saude_final - Saude_i) / vida
    b = Saude_i

    Saude = a * ciclos + b

    data = pd.DataFrame({
        "Ciclos": ciclos,
        "Saude": Saude
    })

    return data

vida = 1500
Saude_i = 100
Saude_final = 80

nova_lut = Nova_LUT(Saude_i, Saude_final, vida)

print(nova_lut)

nova_lut.to_csv("data/LUT_saude_sint_HINA_1.5_TESTE.csv", sep=";", index=False)
LUT_original = pd.read_csv("data/LUT_saude_batt.csv", sep=";")

# Nova LUT
LUT_nova = Nova_LUT(Saude_i, Saude_final, vida)

# Plot
plt.figure(figsize=(9, 5))

plt.plot(LUT_original["Ciclos"], LUT_original["Saude"],
         label="LUT experimental")

plt.plot(LUT_nova["Ciclos"], LUT_nova["Saude"],
         label="LUT linear")

plt.xlabel("Ciclos")
plt.ylabel("Saúde (%)")
plt.title("Comparação das curvas de degradação")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()