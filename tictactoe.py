"""Board helpers shared by the discrete and continuous solvers.

A board is a 9-character string of "X", "O" and "." (empty), read row by row
from the top left. Squares are numbered 0-8 in code and 1-9 when shown to a
player.
"""

EMPTY = "."
START_BOARD = EMPTY * 9
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8),
         (0, 3, 6), (1, 4, 7), (2, 5, 8),
         (0, 4, 8), (2, 4, 6)]

WIN = "win"          # X wants three in a row
NO_LOSS = "no-loss"  # X is happy with a draw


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
