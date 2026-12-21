"""
Discrete vs continuous: how much money does each side need?

The other player starts with V dollars. This prints, for both versions of the
game and for both choices of who picks the first square:

  * how much X needs to force a win when O has V
  * how much O needs to hold at least a draw when X has V

Discrete means whole-dollar money and bids. Continuous means any amount.

    python3 compare.py 100              # one or more opponent amounts (1-300)
    python3 compare.py 10 25 50 100
    python3 compare.py --sweep 100      # every V from 1 to 100, summarised
    python3 compare.py --all-positions 100
        # every position in the game (not just the empty board), with O
        # holding $1-$100: how far the whole-dollar answer is from the
        # continuous one
"""

import argparse
import math
import time
from fractions import Fraction

import numpy as np

import continuous_solver
import discrete_solver
from tictactoe import START_BOARD, game_over

LIMIT = 300   # largest opponent amount for single lookups (keeps the discrete solve under a minute)


def money(amount):
    """$12, $12.50, $105.4974..."""
    amount = Fraction(amount)
    if amount.denominator == 1:
        return "$%d" % amount
    return "$%.2f" % float(amount)


class Both:
    """Both solvers, with the discrete one sized for opponents up to max_v."""

    def __init__(self, max_v):
        # X never needs much more than 1.1 times O's money from the start
        self.max_money = int(math.ceil(1.15 * max_v)) + 10
        t = time.time()
        self.discrete = discrete_solver.AuctionTTT(self.max_money)
        self.t_discrete = time.time() - t
        t = time.time()
        self.continuous = continuous_solver.AuctionTTT()
        self.t_continuous = time.time() - t

    # --- discrete: whole dollars, X forces a win exactly when x >= need[o]

    def discrete_x_to_win(self, v, first):
        n = int(self.discrete.win.need(START_BOARD, first)[v])
        assert n <= self.max_money
        return n

    def discrete_o_to_draw(self, v, first):
        """Fewest whole dollars for O so that X (with v) can't force a win."""
        need = self.discrete.win.need(START_BOARD, first)
        for o in range(self.max_money + 1):
            if need[o] > v:
                return o
        raise AssertionError("increase max_money")

    # --- continuous: X forces a win exactly when its share is above T

    def threshold(self, first):
        return self.continuous.win.threshold(START_BOARD, first)

    def continuous_x_to_win(self, v, first):
        """X forces a win with more than this."""
        t = self.threshold(first)
        return v * t / (1 - t)

    def continuous_o_to_draw(self, v, first):
        """O holds at least a draw with this much or more."""
        t = self.threshold(first)
        return v * (1 - t) / t


def lookup(both, v):
    print("\nThe other player starts with $%d." % v)
    print("%-40s %-22s %-22s" % ("", "X picks first", "O picks first"))
    rows = [
        ("X needs to force a win (O has $%d)" % v, None, None),
        ("  discrete (whole dollars)", lambda f: money(both.discrete_x_to_win(v, f)), None),
        ("  continuous (any amount)", lambda f: "more than " + money(both.continuous_x_to_win(v, f)), None),
        ("O needs to hold a draw (X has $%d)" % v, None, None),
        ("  discrete (whole dollars)", lambda f: money(both.discrete_o_to_draw(v, f)), None),
        ("  continuous (any amount)", lambda f: money(both.continuous_o_to_draw(v, f)) + " or more", None),
    ]
    for label, fn, _ in rows:
        if fn is None:
            print(label)
        else:
            print("%-40s %-22s %-22s" % (label, fn("X"), fn("O")))


def sweep(both, top):
    """Every V from 1 to top: discrete answer minus continuous answer."""
    print("\nEvery opponent amount from $1 to $%d, from the empty board." % top)
    print("Gap = whole-dollar answer minus continuous answer.\n")
    print("%-34s %-14s %10s %10s %18s" % ("", "", "min gap", "max gap", "discrete costs more"))
    for first in "XO":
        for name, d_fn, c_fn in (("X to force a win", both.discrete_x_to_win, both.continuous_x_to_win),
                                 ("O to hold a draw", both.discrete_o_to_draw, both.continuous_o_to_draw)):
            gaps = [d_fn(v, first) - float(c_fn(v, first)) for v in range(1, top + 1)]
            more = sum(g > 0 for g in gaps)
            print("%-34s %-14s %+10.2f %+10.2f %13d / %d"
                  % (name, "%s picks first" % first, min(gaps), max(gaps), more, top))

    print("\nA few values (X picks first):")
    print("%8s %14s %22s %14s %22s" % ("V", "X win: disc.", "X win: cont.", "O draw: disc.", "O draw: cont."))
    for v in sorted({1, 2, 5, 10, 20, 50, top}):
        if v <= top:
            print("%8s %14s %22s %14s %22s" % (
                money(v), money(both.discrete_x_to_win(v, "X")),
                "> " + money(both.continuous_x_to_win(v, "X")),
                money(both.discrete_o_to_draw(v, "X")),
                ">= " + money(both.continuous_o_to_draw(v, "X"))))


def all_positions(both, top):
    """Every position, both goals, O holding $1..top: compare the money X needs."""
    o = np.arange(1, top + 1)
    gaps = []
    for goal, d_solver, c_solver in (("win", both.discrete.win, both.continuous.win),
                                     ("no-loss", both.discrete.no_loss, both.continuous.no_loss)):
        for (board, picker) in list(c_solver.memo):
            if game_over(board):
                continue
            t = c_solver.threshold(board, picker)
            if t == 0 or t == 1:
                continue        # always or never possible in both versions
            c = o * float(t) / (1 - float(t))          # X needs more than this
            d = d_solver.need(board, picker)[1:top + 1].astype(float)
            keep = c <= top                             # X needs at most `top`
            assert np.all(d[keep] <= both.max_money)
            gaps.append(d[keep] - c[keep])
    gaps = np.concatenate(gaps)
    print("\nEvery position in the game, both goals, O holding $1 to $%d" % top)
    print("(cases where X needs at most $%d): %d comparisons." % (top, len(gaps)))
    print("Gap = whole dollars X needs minus the continuous amount X needs more than.")
    print("  smallest gap: %+.2f   largest gap: %+.2f   mean gap: %+.2f"
          % (gaps.min(), gaps.max(), gaps.mean()))
    print("  whole dollars cost more in %.1f%% of cases" % (100 * np.mean(gaps > 0)))
    counts = np.histogram(gaps, bins=[-np.inf, -0.5, 0, 0.5, 1, 2, 3, np.inf])[0]
    labels = ["below -0.5", "-0.5 to 0", "0 to 0.5", "0.5 to 1", "1 to 2", "2 to 3", "3 or more"]
    for label, n in zip(labels, counts):
        print("    gap %-11s %6.1f%%" % (label, 100 * n / len(gaps)))


def main():
    parser = argparse.ArgumentParser(description="Compare discrete and continuous auction tic-tac-toe.")
    parser.add_argument("amounts", type=int, nargs="*",
                        help="the other player's starting money, in whole dollars (1-%d)" % LIMIT)
    parser.add_argument("--sweep", type=int, metavar="N", help="summarise every amount from $1 to $N")
    parser.add_argument("--all-positions", type=int, metavar="N",
                        help="compare every position with O holding $1 to $N")
    args = parser.parse_args()

    if not (args.amounts or args.sweep or args.all_positions):
        parser.error("give at least one amount, --sweep N or --all-positions N")
    for v in args.amounts + [args.sweep or 1, args.all_positions or 1]:
        if not 1 <= v <= LIMIT:
            parser.error("amounts must be from 1 to %d" % LIMIT)

    top = max(args.amounts + [args.sweep or 0, args.all_positions or 0])
    print("Solving both versions (discrete up to $%d) ..." % (math.ceil(1.15 * top) + 10), flush=True)
    both = Both(top)
    print("discrete: %.1fs, continuous: %.1fs" % (both.t_discrete, both.t_continuous))

    for v in args.amounts:
        lookup(both, v)
    if args.sweep:
        sweep(both, args.sweep)
    if args.all_positions:
        all_positions(both, args.all_positions)


if __name__ == "__main__":
    main()
