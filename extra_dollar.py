"""
Research question: Where does one extra dollar force a win in auction tic-tac-toe?
Does this match the threshold for the continuous version of the game? (no!)

One player starts with n + 1 dollars and the other with n. For every n up to
--max this finds the result with best play, both when the richer player picks
the first square and when the poorer one does.

(n, n+1) with X picking first is the same game as (n+1, n) with O picking
first, with the names swapped, so these two cases cover both questions:
where the extra dollar forces a win, and where the poorer player can hold a
draw.

    python3 extra_dollar.py              # n = 0..100
    python3 extra_dollar.py --max 200
"""

import argparse

from solver import AuctionTTT, START_BOARD

SYMBOL = {1: "W", 0: "D"}


def print_strip(values):
    """W/D for every n, ten to a group, fifty to a line."""
    for start in range(0, len(values), 50):
        chunk = values[start:start + 50]
        groups = ["".join(SYMBOL[v] for v in chunk[i:i + 10]) for i in range(0, len(chunk), 10)]
        print("    n = %3d+  %s" % (start, " ".join(groups)))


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

    print("solving for money up to $%d ..." % (args.max + 1), flush=True)
    game = AuctionTTT(args.max + 1)

    print("\nThe richer player has n+1 dollars, the poorer n.")
    print("W = the richer player forces a win, D = draw with best play.\n")
    # X is the richer player; "first" is who picks the first square
    for first, label in (("X", "Richer player picks first"), ("O", "Poorer player picks first")):
        values = [game.value(START_BOARD, first, n + 1, n) for n in range(args.max + 1)]
        assert -1 not in values, "the poorer player should never force a win"
        wins = [n for n, v in enumerate(values) if v == 1]
        draws = [n for n, v in enumerate(values) if v == 0]

        print("%s:" % label)
        print_strip(values)
        print("  richer player forces a win for n = %s" % (ranges(wins) or "none"))
        if wins:
            print("  largest such n: %d  ($%d vs $%d)" % (wins[-1], wins[-1] + 1, wins[-1]))
        if draws:
            print("  smallest n that is a draw: %d  ($%d vs $%d)" % (draws[0], draws[0] + 1, draws[0]))
        if values[-1] == 0:
            settle = max(wins) + 1 if wins else 0
            print("  draw for every n from %d to %d" % (settle, args.max))
        print()


if __name__ == "__main__":
    main()
