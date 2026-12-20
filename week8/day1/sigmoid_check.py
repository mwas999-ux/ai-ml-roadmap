import numpy as np


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


print("score  ->  probability of PHISHING")
for z in [-6, -2, 0, 2, 6]:
    print(f"{z:>5}  ->  {sigmoid(z):.4f}")
