"""
Play auction tic-tac-toe against the computer, in either version.

    python3 play.py            # asks for the version, your side, the money and who picks first
    python3 play.py --hints    # also shows the result with best play after each auction

Discrete: money and bids are whole dollars, and starting money must be under
$100. Continuous: money and bids can be any amount, like 12 or 12.5 or 0.375.

Squares are numbered as follows:

    1 | 2 | 3
    4 | 5 | 6
    7 | 8 | 9

"""

import argparse
import re
import time
from fractions import Fraction

import continuous_solver
import discrete_solver
from tictactoe import EMPTY, START_BOARD, game_over, other, place, winner

DISCRETE_LIMIT = 100   # discrete starting money must be below this

RESULT = {1: "X can force a win", 0: "a draw", -1: "O can force a win"}
NUMBER = re.compile(r"^\d+(\.\d+)?$|^\.\d+$")


def money_text(amount):
    """Exact amount of money: $12, $12.50, $0.375."""
    amount = Fraction(amount)
    for digits in range(13):
        scaled = amount * 10 ** digits
        if scaled.denominator == 1:
            if digits == 0:
                return "$%d" % scaled
            digits = max(digits, 2)   # $10.50 rather than $10.5
            text = "%d" % (amount * 10 ** digits)
            text = text.rjust(digits + 1, "0")
            return "$%s.%s" % (text[:-digits], text[-digits:])
    return "$%.6f" % float(amount)


def show(board, money):
    cells = [board[i] if board[i] != EMPTY else str(i + 1) for i in range(9)]
    rows = [" %s | %s | %s " % tuple(cells[r:r + 3]) for r in (0, 3, 6)]
    print()
    print("\n---+---+---\n".join(rows))
    print("\nX has %s, O has %s" % (money_text(money["X"]), money_text(money["O"])))


def ask_money(prompt, whole, high=None):
    """A whole number of dollars (discrete) or any amount (continuous), up to high."""
    while True:
        text = input(prompt).strip().lstrip("$")
        if whole and not text.isdigit():
            print("  please type a whole number of dollars")
            continue
        if not whole and not NUMBER.match(text):
            print("  please type an amount like 10 or 12.5")
            continue
        amount = int(text) if whole else Fraction(text)
        if high is None or amount <= high:
            return amount
        print("  that's more than %s" % money_text(high))


def ask_choice(prompt, choices, default=None):
    hint = " [%s]" % default if default else ""
    while True:
        text = input("%s (%s)%s: " % (prompt, " or ".join(choices), hint)).strip()
        if not text and default:
            return default
        for c in choices:
            if text.lower() == c.lower() or (len(text) == 1 and c.lower().startswith(text.lower())):
                return c
        print("  please type %s" % " or ".join(choices))


def ask_square(board):
    while True:
        text = input("Your pick: which square (1-9)? ").strip()
        if text.isdigit() and 1 <= int(text) <= 9:
            sq = int(text) - 1
            if board[sq] == EMPTY:
                return sq
            print("  that square is taken")
        else:
            print("  please choose a number from 1 to 9")


def main():
    parser = argparse.ArgumentParser(description="Play auction tic-tac-toe against the computer.")
    parser.add_argument("--hints", action="store_true",
                        help="show the result with best play after each auction")
    args = parser.parse_args()

    version = ask_choice("Version", ["discrete", "continuous"], default="discrete")
    whole = version == "discrete"
    me = ask_choice("Play as", ["X", "O"])
    limit = DISCRETE_LIMIT - 1 if whole else None
    range_text = " ($0-%d)" % limit if whole else ""
    money = {p: ask_money("%s's starting money%s: " % (p, range_text), whole, limit) for p in "XO"}
    first = ask_choice("Who picks the first square", ["X", "O"], default="X")
    cpu = other(me)

    print("Solving every position ...", flush=True)
    start = time.time()
    if whole:
        game = discrete_solver.AuctionTTT(max(money.values()))
    else:
        game = continuous_solver.AuctionTTT()
    print("done in %.1fs. %s version: you are %s; the computer is %s."
          % (time.time() - start, version.capitalize(), me, cpu))

    board, picker = START_BOARD, first
    if args.hints:
        print("With best play from here: %s." % RESULT[game.value(board, picker, money["X"], money["O"])])

    while not game_over(board):
        show(board, money)

        # 1. the picker chooses a square
        if picker == me:
            square = ask_square(board)
        else:
            square = game.choose_square(board, cpu, money["X"], money["O"])
            print("The computer puts square %d up for auction." % (square + 1))

        # 2. sealed bids: the computer's is fixed before you type yours
        cpu_bid = game.choose_bid(board, square, picker, cpu, money["X"], money["O"])
        if money[me] == 0:
            my_bid = 0
            print("You have $0, so you bid $0.")
        else:
            my_bid = ask_money("Your sealed bid for square %d ($0-%s): "
                               % (square + 1, money_text(money[me]).lstrip("$")), whole, money[me])
        bids = {me: my_bid, cpu: cpu_bid}
        print("Bids: you %s, computer %s." % (money_text(my_bid), money_text(cpu_bid)))

        # 3. higher bid wins and pays; ties go to the picker; the loser picks next
        if bids["X"] != bids["O"]:
            taker = "X" if bids["X"] > bids["O"] else "O"
        else:
            taker = picker
        money[taker] -= bids[taker]
        board = place(board, square, taker)
        picker = other(taker)
        who = "You win" if taker == me else "The computer wins"
        tie = " (tie goes to the picker)" if bids["X"] == bids["O"] else ""
        print("%s square %d%s." % (who, square + 1, tie))

        if args.hints and not game_over(board):
            print("With best play from here: %s." % RESULT[game.value(board, picker, money["X"], money["O"])])

    show(board, money)
    w = winner(board)
    if w is None:
        print("\nIt's a draw.")
    elif w == me:
        print("\nYou win!")
    else:
        print("\nThe computer wins.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGame stopped.")
