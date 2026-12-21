"""
Research question: Where does one extra dollar force a win in auction tic-tac-toe?
Does this match the threshold for the continuous version of the game? (no!)

One player starts with n + 1 dollars and the other with n. For every n up to
--max this finds the result with best play in both versions of the game, both
when the richer player picks the first square and when the poorer one does.
(The poorer player never forces a win, so each result is a win for the richer
player or a draw.)

    python3 extra_dollar.py              # n = 0..100
    python3 extra_dollar.py --max 200
"""

import argparse

import continuous_solver
import discrete_solver
from tictactoe import START_BOARD

SYMBOL = {1: "W", 0: "D"}


def print_strip(values):
    """W/D for every n, ten to a group, fifty to a line."""
    for start in range(0, len(values), 50):
        chunk = values[start:start + 50]
        groups = ["".join(SYMBOL[v] for v in chunk[i:i + 10]) for i in range(0, len(chunk), 10)]
        print("      n = %3d+  %s" % (start, " ".join(groups)))


def ranges(ns):
    """[0, 1, 2, 5, 6] -> '0-2, 5-6'"""
    out = []
    for n in ns:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(str(a) if a == b else "%d-%d" % (a, b) for a, b in out)


def main():
    parser = argparse.ArgumentParser(description="Where does one extra dollar force a win?")
    parser.add_argument("--max", type=int, default=100, help="largest n to check (default 100)")
    args = parser.parse_args()

    print("solving (discrete up to $%d) ..." % (args.max + 1), flush=True)
    games = {"discrete": discrete_solver.AuctionTTT(args.max + 1),
             "continuous": continuous_solver.AuctionTTT()}

    print("\nThe richer player has n+1 dollars, the poorer n.")
    print("W = the richer player forces a win, D = draw with best play.")
    # X is the richer player; "first" is who picks the first square
    for first, label in (("X", "Richer player picks first"), ("O", "Poorer player picks first")):
        print("\n%s:" % label)
        for name, game in games.items():
            values = [game.value(START_BOARD, first, n + 1, n) for n in range(args.max + 1)]
            assert -1 not in values, "the poorer player should never force a win"
            wins = [n for n, v in enumerate(values) if v == 1]
            print("  %s:" % name)
            print_strip(values)
            print("    richer player forces a win for n = %s; draw for every n from %d to %d"
                  % (ranges(wins) or "none", (max(wins) + 1) if wins else 0, args.max))


if __name__ == "__main__":
    main()
