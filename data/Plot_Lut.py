from simulation import Simulation
import matplotlib.pyplot as plt

sim = Simulation()
sim.plot_LUT("LUT_saude_batt.csv")

plt.show(block=True)