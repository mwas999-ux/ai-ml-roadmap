"""Week 12 Day 1: one LSTM memory cell, by hand.
The gate numbers here are chosen by us so you can see them work.
In a real LSTM (Day 3), Keras learns them from data."""

import numpy as np


def sigmoid(z):
    return 1 / (1 + np.exp(-z))  # always between 0 and 1: a gate


# Five daily moves in pips (made up)
moves = [60, 10, -10, -90, 10]

memory = 0.0  # the cell state: what the LSTM carries forward

print("day  move  forget  write  candidate  memory  show  output")
for day, move in enumerate(moves, start=1):
    x = move / 100  # shrink to a small number
    size = abs(x)  # how big was the day?

    forget = sigmoid(4 - 6 * size)  # share of OLD memory to keep
    write = sigmoid(-3 + 8 * size)  # share of NEW note to write
    candidate = np.tanh(2 * x)  # the new note, -1 (down) to +1 (up)

    memory = forget * memory + write * candidate

    show = sigmoid(2 * size)  # share of memory to speak out
    output = show * np.tanh(memory)

    print(
        f"{day:>3}  {move:>4}  {forget:6.2f}  {write:5.2f}  "
        f"{candidate:9.2f}  {memory:6.2f}  {show:4.2f}  {output:6.2f}"
    )
