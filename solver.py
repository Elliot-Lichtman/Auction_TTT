"""
Exact solver for discrete auction tic-tac-toe.

Rules
-----
* X and O each start with a whole number of dollars.
* One player (the "picker") chooses an empty square. Both players then submit
  sealed bids: whole dollars, from 0 up to what they have.
* The higher bid wins the square and pays that bid to the bank (the loser
  pays nothing). Ties go to the picker.
* The player who lost the auction picks the next square.
* Three in a row wins; a full board with no line is a draw.

Method
------
More money never hurts, so for each goal ("X wins" or "X doesn't lose") and
each position (board, picker) we store one table over O's money:

    need[o] = the fewest dollars X needs to force the goal when O has o dollars

X can force the goal exactly when x >= need[o]. Anything X can't do with
max_money dollars is stored as max_money + 1. The tables are filled in by
working backwards from finished boards (see GoalSolver._bid_needs).

Every position turns out to be decided by a single bid, so no mixed
(randomised) strategies are ever needed; see README.md. self_check() verifies
this for every position and money split, and `python3 solver.py` runs it.
"""

import argparse
import sys
import time

import numpy as np

EMPTY = "."
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),
         (0, 3, 6), (1, 4, 7), (2, 5, 8),
         (0, 4, 8), (2, 4, 6)]

WIN = "win"          # X wants three in a row
NO_LOSS = "no-loss"  # X is happy with a draw

START_BOARD = EMPTY * 9


# ---------------------------------------------------------------- board helpers

def winner(board):
    """'X', 'O' or None."""
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def game_over(board):
    return winner(board) is not None or EMPTY not in board


def place(board, square, player):
    return board[:square] + player + board[square + 1:]


def open_squares(board):
    return [i for i in range(9) if board[i] == EMPTY]


def other(player):
    return "O" if player == "X" else "X"


def swap_players(board):
    """The same board with X and O exchanged."""
    return board.replace("X", "x").replace("O", "X").replace("x", "O")


def symmetries(board):
    """The board under all 8 rotations and reflections."""
    rotate = [6, 3, 0, 7, 4, 1, 8, 5, 2]
    flip = [2, 1, 0, 5, 4, 3, 8, 7, 6]
    out = []
    b = board
    for _ in range(4):
        out.append(b)
        out.append("".join(b[i] for i in flip))
        b = "".join(b[i] for i in rotate)
    return out


# ------------------------------------------------------------- one-goal solver

class GoalSolver:
    """Threshold tables for one goal, always from X's point of view."""

    def __init__(self, goal, max_money):
        self.goal = goal
        self.max_money = max_money
        self.impossible = max_money + 1
        self.memo = {}          # (board, picker) -> need table
        self.square_memo = {}   # (board, square, picker) -> need table

        # grids for the bid search: rows are O's money, columns are X's bid
        m = max_money + 1
        o = np.arange(m)[:, None]
        b = np.arange(m)[None, :]
        self.bids = b
        # O's money left after outbidding X's bid b as cheaply as possible.
        # If X picked, X wins ties, so O must bid b + 1. If O picked, b is enough.
        self.left = {"X": o - b - 1, "O": o - b}

    def need(self, board, picker):
        """Table over O's money: fewest dollars X needs, with `picker` to choose."""
        key = (board, picker)
        if key in self.memo:
            return self.memo[key]

        m = self.max_money + 1
        if game_over(board):
            w = winner(board)
            if w == "X" or (w is None and self.goal == NO_LOSS):
                res = np.zeros(m, dtype=np.int32)
            else:
                res = np.full(m, self.impossible, dtype=np.int32)
        else:
            tables = [self.square_need(board, sq, picker) for sq in open_squares(board)]
            # X picks the square that is easiest for X, O the hardest
            if picker == "X":
                res = np.minimum.reduce(tables)
            else:
                res = np.maximum.reduce(tables)

        self.memo[key] = res
        return res

    def _bid_needs(self, board, square, picker):
        """For every (O's money o, X's bid b): the money X needs if X wins the
        square paying b, and the money X needs if O outbids. X needs both."""
        need_won = self.need(place(board, square, "X"), "O")   # X won it, O picks next
        need_lost = self.need(place(board, square, "O"), "X")  # O won it, X picks next

        if_win = self.bids + need_won[:, None]
        if picker == "O":
            # O wins a 0-0 tie, so a bid of 0 never gets X the square
            if_win[:, 0] = 0

        left = self.left[picker]
        # O can't outbid when left < 0. Outbidding by more than the minimum only
        # leaves O with less money, which never helps O.
        if_lose = np.where(left >= 0, need_lost[np.clip(left, 0, None)], 0)
        return if_win, if_lose

    def square_need(self, board, square, picker):
        """Table over O's money: fewest dollars X needs when `square` is auctioned."""
        key = (board, square, picker)
        if key not in self.square_memo:
            if_win, if_lose = self._bid_needs(board, square, picker)
            best = np.maximum(if_win, if_lose).min(axis=1)
            self.square_memo[key] = np.minimum(best, self.impossible).astype(np.int32)
        return self.square_memo[key]

    def bid_costs(self, board, square, picker, o):
        """For each bid b: the money X needs to stay on track after bidding b."""
        if_win, if_lose = self._bid_needs(board, square, picker)
        return np.maximum(if_win[o], if_lose[o])


# ------------------------------------------------------------------ full game

class AuctionTTT:
    """Solves the whole game for every money split up to max_money.

    Values are from X's point of view: 1 = X forces a win, 0 = draw with best
    play, -1 = O forces a win.
    """

    def __init__(self, max_money):
        self.max_money = max_money
        self.win = GoalSolver(WIN, max_money)
        self.no_loss = GoalSolver(NO_LOSS, max_money)
        for picker in "XO":
            self.win.need(START_BOARD, picker)
            self.no_loss.need(START_BOARD, picker)

    def _check_money(self, *amounts):
        for a in amounts:
            if not 0 <= a <= self.max_money:
                raise ValueError("money %d is outside 0..%d" % (a, self.max_money))

    def value(self, board, picker, x, o):
        """Result with best play, with `picker` about to choose a square."""
        self._check_money(x, o)
        if self.win.need(board, picker)[o] <= x:
            return 1
        if self.no_loss.need(board, picker)[o] <= x:
            return 0
        return -1

    def square_value(self, board, square, picker, x, o):
        """Result with best play once `square` has been put up for auction."""
        self._check_money(x, o)
        if self.win.square_need(board, square, picker)[o] <= x:
            return 1
        if self.no_loss.square_need(board, square, picker)[o] <= x:
            return 0
        return -1

    # --- moves. Each is worked out from X's side; for O we swap the players.

    def _x_square(self, board, x, o):
        """Best square for X to put up, with X picking."""
        best = max(self.square_value(board, sq, "X", x, o) for sq in open_squares(board))
        goal = self.win if best == 1 else self.no_loss
        # among the best squares, take the one that leaves X the most spare money
        return min((sq for sq in open_squares(board)
                    if self.square_value(board, sq, "X", x, o) == best),
                   key=lambda sq: goal.square_need(board, sq, "X")[o])

    def _x_bid(self, board, square, picker, x, o):
        """X's bid. If X can force a result, it is a bid that keeps that result
        whatever O bids. If not, it is the bid that comes closest."""
        if self.win.square_need(board, square, picker)[o] <= x:
            goal = self.win
        else:
            goal = self.no_loss
        costs = goal.bid_costs(board, square, picker, o)[: x + 1]
        return int(np.argmin(costs))   # smallest bid among the cheapest

    def choose_square(self, board, me, x, o):
        """Square for player `me` to auction when it is `me`'s turn to pick."""
        if me == "X":
            return self._x_square(board, x, o)
        return self._x_square(swap_players(board), o, x)

    def choose_bid(self, board, square, picker, me, x, o):
        """Sealed bid for player `me`. It depends only on the position, never
        on the other player's bid."""
        if me == "X":
            return self._x_bid(board, square, picker, x, o)
        return self._x_bid(swap_players(board), square, other(picker), o, x)

    # --- checks

    def self_check(self):
        """Returns a list of problems; empty means every check passed.

        1. Determinacy: at every position and money split, exactly one of
           "X can force a win" and "O can stop X winning" holds. (O's side is
           X's "no loss" table with the players swapped.) Together with the same
           for draws, this is why pure bids are enough.
        2. More money for O never helps X.
        3. Rotations and reflections of a board give the same tables.
        """
        problems = []
        money = np.arange(self.max_money + 1)
        for (board, picker), need in list(self.win.memo.items()):
            x_forces = money[None, :] >= need[:, None]                          # [o, x]
            need_o = self.no_loss.need(swap_players(board), other(picker))     # over x
            o_stops = money[:, None] >= need_o[None, :]                          # [o, x]
            if np.any(x_forces == o_stops):
                problems.append("not decided by pure bids: %s %s" % (board, picker))

        for solver in (self.win, self.no_loss):
            for (board, picker), need in list(solver.memo.items()):
                if np.any(np.diff(need) < 0):
                    problems.append("more money for O helps X: %s %s" % (board, picker))
                if any(not np.array_equal(solver.need(b, picker), need)
                       for b in symmetries(board)):
                    problems.append("symmetry broken: %s %s" % (board, picker))
        return problems


def main():
    parser = argparse.ArgumentParser(description="Solve auction tic-tac-toe and run the checks.")
    parser.add_argument("--max-money", type=int, default=100,
                        help="solve every money split up to this many dollars (default 100)")
    args = parser.parse_args()

    start = time.time()
    game = AuctionTTT(args.max_money)
    print("solved %d positions for money up to $%d in %.1fs"
          % (len(game.win.memo), args.max_money, time.time() - start))

    problems = game.self_check()
    if problems:
        print("checks FAILED:")
        for p in problems[:10]:
            print("  " + p)
        sys.exit(1)
    print("all checks passed: every position is decided by pure bids")


if __name__ == "__main__":
    main()
