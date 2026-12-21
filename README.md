# Auction Tic-Tac-Toe

An exact solver for **auction tic-tac-toe**, a version of tic-tac-toe where
players buy squares with money instead of taking turns.

## The game

- X and O each start with a whole number of dollars.
- The **picker** chooses an empty square. Both players then write down a
  **sealed bid**: whole dollars, from $0 up to what they have.
- The higher bid wins the square and pays that amount to the bank. The loser
  pays nothing. **Ties go to the picker.**
- The player who **lost** the auction picks the next square.
- Three in a row wins. A full board with no line is a draw.

## What the code does

`solver.py` works out the result with perfect play for every position and
every money split up to a chosen limit. Money only ever helps, so for each
position it stores one number per amount O could have: the fewest dollars X
needs to force a win, and the fewest X needs to avoid losing. The tables are
built backwards from finished boards. Solving every position for money up to
$100 takes a few seconds.

| File | What it does |
|---|---|
| `solver.py` | The solver. `python3 solver.py` solves the game and runs the consistency checks. |
| `extra_dollar.py` | One player has n+1 dollars, the other n. Finds where the extra dollar forces a win and where the poorer player can hold a draw. |
| `play.py` | Play against the computer as X or O, with any starting money under $100. |

## Why there are no mixed strategies

Bids are sealed, so you might expect players to need random (mixed)
strategies, as in rock-paper-scissors. They never do: every auction's payoff
table has a **pure saddle point**, a pair of single bids that neither player
can improve on. Here is why.

**One goal at a time.** Fix one goal for X, say forcing a win. Each auction's
payoff table then holds only 1s (X still forces the win) and 0s (X doesn't).
Two facts decide every entry:

- **f(b):** can X still force the win after *taking* the square for $b?
  Paying more leaves X with less, so f(b) = 1 up to some cutoff B and 0 from
  B on.
- **g(c):** can X still force the win after *O takes* the square for $c?
  The more O pays, the poorer O is, so g(c) = 0 up to some cutoff C and 1
  after it.

Both cutoffs exist because more money never hurts. That holds for every
later position, working backwards from finished boards.

**Matching the bids up.** Say X picked the square, so X wins ties. If X bids
b and O bids c, X takes the square when b >= c and O takes it when c > b.

- **X has a bid that always works** (a row of all 1s) when some bid b is
  cheap enough to keep f(b) = 1 (b < B) and high enough that if O tops it, O
  pays more than C (b >= C). Bids can't be negative, so this happens exactly
  when max(C, 0) < B.
- **O has a bid that always works** (a column of all 0s) when some bid c
  makes f = 0 if X matches or beats it (c >= B) and g = 0 if O takes the
  square (c <= C). A bid of 0 only needs the first part, because X always
  matches it. So this happens exactly when B <= max(C, 0).

Exactly one of those two conditions is true, so exactly one player has a
single bid that settles this goal whatever the other bids, and that bid is a
saddle point. When O picks, O wins ties, and the same reasoning gives the
conditions C < max(B - 1, 0) for X and max(B - 1, 0) <= C for O. Players
can't bid more than they have, which only removes bids that nobody needs.

The max(·, 0) matters because taking a square isn't always good, even for
free. The loser of an auction picks the next square and wins its ties, so
sometimes it is better to let the opponent have a square.

**Win, draw and loss together.** Run the same argument for X's goal of
"at least a draw":

- If X can force a win, the value is +1.
- Otherwise O has a bid that stops X winning. If X also has a bid that
  guarantees at least a draw, those two bids meet at a draw, which is a
  saddle point, so the value is 0.
- Otherwise O can force a win, and the value is -1.

So every position is a forced win, a forced draw or a forced loss, reached
with single fixed bids, and randomising can never do better. This is also
what makes the solver possible: each position needs only the two threshold
tables, not a matrix game.

`python3 solver.py` runs `self_check()`, which confirms the computed tables
behave exactly this way at every position and money split. These conditions
were also checked directly on all 26 million auctions with up to $12 per
player. An earlier
version of this project solved every auction as a matrix game with linear
programming. On every position tested, it found a pure saddle point and the
same results as this solver.

## Results

One player has n+1 dollars and the other has n (`extra_dollar.py`, checked
for n = 0 to 100). The poorer player never forces a win, so each game is
either a win for the richer player or a draw.

| Who picks first | Richer player forces a win for | Largest such n | Smallest n that is a draw | Draw for every n from |
|---|---|---|---|---|
| Richer player | n = 0–20, 22–24, 26–27 | 27 ($28 vs $27) | 21 ($22 vs $21) | 28 |
| Poorer player | n = 0–6, 9–10 | 10 ($11 vs $10) | 7 ($8 vs $7) | 11 |

The extra dollar decides the game only at small stakes. With more money,
the poorer player can always hold a draw.

The wins and draws alternate before settling because bids are whole
dollars. The richer player needs a margin of roughly 6–7% to force a win, and
that requirement rises in uneven whole-dollar steps. While it is under about
$1, whether one extra dollar is enough depends on how the rounding falls in
each auction. For example, at $8 vs $7 with the poorer player picking first,
the richer player would need to bid about $1.50 on the first square: $1 lets
the opponent take it too cheaply, and $2 leaves too little money after
winning it. At $10 vs $9 the same square works out to exactly $2.

## How to run

Requires Python 3.8+ and numpy:

```
pip install -r requirements.txt
```

Solve the game and run the checks (money up to $100 by default):

```
python3 solver.py
python3 solver.py --max-money 150
```

Find where one extra dollar forces a win (n = 0 to 100 by default):

```
python3 extra_dollar.py
python3 extra_dollar.py --max 200
```

Play against the computer:

```
python3 play.py            # asks for your side, each player's starting money and who picks first
python3 play.py --hints    # also shows the result with best play after each auction
```

Starting money must be from $0 to $99. Squares are numbered 1–9 left to right, top to bottom. The computer settles
its bid before you type yours, so it never sees your bid. If a position can
be forced, the computer plays the move that forces it.

## Credits

The threshold method in `solver.py` is based on code by Shane Lee.
