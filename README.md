# Auction Tic-Tac-Toe: Discrete vs Continuous

**Group members:** Elliot Lichtman and Shane Lee

**Research question:** how do the discrete (whole-dollar) and continuous
(any amount) versions of auction tic-tac-toe differ? In particular, how much
money does a player need to force a win or hold a draw in each version, and
how do whole-dollar bids change the answer?

## Running the tests

Requires Python 3.8+ and numpy. If numpy is missing:
`python3 -m pip install --user numpy`.

```
make              # checks the requirements (there is nothing to compile)
./test.sh         # runs all the tests; takes under a minute
```

`./test.sh` (or `make test`) prints the project description, group members
and research question. It then runs four parts:

1. **Solve both versions and run their checks.** Each solver ends with
   `all checks passed`.
2. **The tester.** How much X needs to force a win and how much O needs to
   hold a draw when the other player starts with $100, with whole dollars and
   with any amount, for both choices of who picks first.
3. **Every amount and every position.** The tester repeated for every
   opponent amount from $1 to $100, then a comparison of the two versions
   over every position in the game.
4. **One extra dollar.** n+1 dollars against n, in both versions.

It ends with a summary of the results and how to reproduce larger runs.

To run the tester with a different starting amount for the other player
(any whole amount from $1 to $300):

```
./test.sh 250
make test V=250
python3 compare.py 250          # just the tester, without the rest
```

To play against the computer:

```
make play                       # or: python3 play.py
```

## The game

- X and O each start with some money.
- The **picker** chooses an empty square. Both players then write down a
  **sealed bid**, from $0 up to what they have.
- The higher bid wins the square and pays that amount to the bank. The loser
  pays nothing. **Ties go to the picker.**
- The player who **lost** the auction picks the next square.
- Three in a row wins. A full board with no line is a draw.

We solve two versions:

- **Discrete:** money and bids are whole dollars.
- **Continuous:** money and bids can be any amount. Only each player's
  share of the total matters, so $60 vs $40 plays exactly like $3 vs $2.

## Files

| File | What it does |
|---|---|
| `Makefile` | `make` checks the requirements (nothing needs compiling); `make test` runs the tests; `make play` starts a game. |
| `test.sh` | The test script: describes the project and runs everything below. |
| `discrete_solver.py` | Exact solver for whole dollars. `python3 discrete_solver.py` solves every position for money up to $100 and runs its checks. |
| `continuous_solver.py` | Exact solver for any amounts, using exact fractions. `python3 continuous_solver.py` solves and runs its checks; `--csv data` writes every threshold to CSV. |
| `tictactoe.py` | Board helpers shared by both solvers. |
| `compare.py` | The tester. Given what the other player starts with, it compares the money needed in both versions. It can also sweep every amount and every position. |
| `extra_dollar.py` | n+1 dollars against n, in both versions. |
| `play.py` | Play either version against the computer, as X or O, with any starting money. |

## The algorithms

Both solvers are exact, and both rely on the same observation: more money
never hurts. So for each goal ("X wins" or "X doesn't lose") and each
position (the board, and who picks next), there is a single **threshold**
amount of money. Above it X can force the goal; below it O can stop X. Both
solvers find these thresholds by working backwards from finished boards, so
each position is solved once from the positions that follow it.

### Discrete version (`discrete_solver.py`)

For each position and goal, the solver stores a table over O's money:

    need[o] = the fewest whole dollars X needs to force the goal when O has o

Finished boards give need = 0 if X has reached the goal and "impossible"
otherwise. For one auction on a square, let need_A be the table if X takes
the square (O picks next) and need_B the table if O takes it (X picks next).
If X bids b:

- If X wins the square, it pays b, so X needs b + need_A[o].
- If O wants the square, the cheapest way to take it is b+1, or b if O
  picked and wins ties. Bidding more only leaves O poorer, which never helps
  O. So X needs need_B[o − (b+1)] (or need_B[o − b]).

X needs enough for both, so the square's table is the smallest, over all
bids b, of the larger of those two amounts. The picker then chooses the
square: X the one with the smallest need, O the largest. The tables are numpy
arrays over O's money and X's bid, so every position with money up to $100
solves in about 10 seconds.

### Continuous version (`continuous_solver.py`)

When money can be split as finely as you like, only each player's **share**
of the total matters: $60 vs $40 plays exactly like $3 vs $2. Scale the
total money to 1 and let x be X's share. For each position and goal there is
one threshold T: X can force the goal exactly when x > T. Finished boards
give T = 0 if X has reached the goal and T = 1 if not.

**One auction.** Let T_A be the threshold if X takes the square (O then
picks next) and T_B the threshold if O takes it (X picks next). Suppose X
bids b:

- If X wins, it pays b and has share (x − b) / (1 − b). That needs to be at
  least T_A, so b can be at most (x − T_A) / (1 − T_A).
- If O wins, O pays at least b, so X has share at least x / (1 − b). That
  needs to be at least T_B, so b has to be at least 1 − x / T_B.

A bid that works either way exists exactly when the lower limit is at most
the upper one, which works out to

    x >= T_s = T_B / (T_B + 1 − T_A)

The picker then chooses the square: X takes the one with the lowest T_s and O
the one with the highest. X's safe bids are everything between the two
limits, and `play.py` picks a round number in that range.

**Squares you would rather lose.** The formula assumes X wants the square
(T_A ≤ T_B). That isn't always true: the loser of an auction picks the next
square and wins its ties, so sometimes it's better to let the opponent have a
square, even for free. Bids can't be negative, so in that case both players
bid $0 and the tie rule decides. If O picked the square, O wins the tie and
is stuck with it, so X only needs T_B. If X picked it, X is stuck with it and
needs T_A.

All thresholds are exact fractions, so there is no rounding error. Every
position solves in under a second.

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

`python3 discrete_solver.py` runs `self_check()`, which confirms the
computed tables behave exactly this way at every position and money split.
These conditions were also checked directly on all 26 million auctions with
up to $12 per player. An earlier version of this project solved every auction
as a matrix game with linear programming. On every position tested, it found a
pure saddle point and the same results as this solver.

The same argument works in the continuous version with shares in place of
dollars. There, X's safe bids form an interval between the two limits above,
and `continuous_solver.py` checks that the interval exists at exactly the
threshold and not below it.

## Results

All of these come from `./test.sh`, which runs in under a minute.

### Against an opponent with $100 (`compare.py 100`)

| | X picks first | O picks first |
|---|---|---|
| X needs to force a win (O has $100): discrete | $106 | $107 |
| X needs to force a win: continuous | more than $105.50 | more than $106.07 |
| O needs to hold a draw (X has $100): discrete | $96 | $94 |
| O needs to hold a draw: continuous | $94.78 or more | $94.28 or more |

In the continuous version only the share matters: X forces a win with more
than 51.34% of the money when it picks first (51.47% when O does), at any
scale. Picking first is worth about 0.13% of the money.

### Whole dollars vs any amount, everywhere (`compare.py --all-positions 100`)

Over every position in the game, both goals, and O holding $1 to $100
(3.3 million comparisons), the whole-dollar amount X needs is:

- never more than $1 below the continuous amount,
- at most $4 above it,
- above it in 62% of cases, by $0.50 on average.

Outbidding a player who wins ties costs a whole extra dollar instead of a
tiny amount, and those dollars add up over the auctions left in the game.
When X has the tie advantage it only has to match O's bid, so it can come out
up to $1 cheaper.

### Two examples at the extremes

These two positions show the largest gaps in each direction.

**Whole dollars cost X $4 more.** O has $1 and picks the next square:

```
O O X
O O .
. . .
```

O wins by taking any one of the four empty squares, so X has to win every
auction until it completes the right-hand column. O keeps losing, so O keeps
picking, and as the picker O wins every tie. With any amount, X just has to
bid a little more than O's $1 each time: X needs more than $4 (threshold
4/5). With whole dollars, X has to bid $2 each time to beat O's $1, so X
needs $8.

**Whole dollars save X about $1.** O has $46 and X picks the next square:

```
X . O
. X .
. . .
```

With any amount, X needs more than 13/36 of the money, which is more than
$26. With whole dollars, X needs only $25. Here the tie advantage is X's, so
it works the other way: O can't take a square from X by outbidding it by a
tiny amount, but has to pay a whole extra dollar.

Both can be checked with:

```
python3 -c "import discrete_solver as d, continuous_solver as c
g, h = d.AuctionTTT(50), c.AuctionTTT()
for board, picker, o in [('OOXOO....', 'O', 1), ('X.O.X....', 'X', 46)]:
    t = h.win.threshold(board, picker)
    print(board, 'discrete: X needs', g.win.need(board, picker)[o],
          '| continuous: X needs more than', float(o * t / (1 - t)))"
```

(Boards are written row by row from the top left, with `.` for empty.)

### Small stakes: where the versions really differ

**Equal money.** In the continuous version equal money is always a draw.
With whole dollars, whoever picks first forces a win with $1–$5, $7 or $9
each. From $10 on, it's a draw.

**One extra dollar** (`extra_dollar.py`): the richer player has n+1 dollars,
the poorer n.

| Who picks first | Richer player forces a win: discrete | continuous |
|---|---|---|
| Richer player | n = 0–20, 22–24, 26–27 | n = 0–18 |
| Poorer player | n = 0–6, 9–10 | n = 0–16 |

Beyond these, every n up to 100 is a draw. In the continuous version the
richer player's share (n+1)/(2n+1) falls steadily toward 1/2, so the result
changes once. With whole dollars, wins and draws alternate before settling.
The margin a player needs rises in uneven whole-dollar steps, and whether one
extra dollar covers it depends on how the rounding falls in each auction.
For example, at $8 vs $7 with the poorer player picking first, the richer
player would need to bid about $1.50 on the first square: $1 lets the
opponent take it too cheaply, and $2 leaves too little after winning it. At
$10 vs $9, the same square works out to exactly $2.

**Larger amounts.** The two versions disagree only when the money split is
within a few dollars of a threshold. For example, $58 vs $55 with X picking
first is a win for X with whole dollars but a draw in the continuous version,
where X needs more than $58.03.

### Opening squares (continuous, X picks first, forcing a win)

| Square | Threshold | If X takes it | If O takes it | Bids that hold a draw, $100 each |
|---|---|---|---|---|
| Corner | 0.5134 | 0.4372 | 0.5937 | $22.30 to $31.57 |
| Side | 0.5137 | 0.4615 | 0.5689 | $14.31 to $24.23 |
| Center | 0.5147 | 0.4149 | 0.6206 | $29.08 to $38.86 |

To win, X should start with a corner. To hold a draw, the center is best.

## Running each script

```
python3 discrete_solver.py                    # solve up to $100 and run the checks
python3 discrete_solver.py --max-money 150
python3 continuous_solver.py                  # solve and run the checks
python3 continuous_solver.py --csv data       # also write data/positions.csv and data/squares.csv

python3 compare.py 100                        # the tester: opponent starts with $100 (any whole amount $1-$300)
python3 compare.py 10 50 300                  # several amounts at once
python3 compare.py --sweep 100                # every opponent amount $1-$100, summarised
python3 compare.py --all-positions 100        # every position, O holding $1-$100
python3 compare.py --sweep 300 --all-positions 300    # larger version, 1-2 minutes

python3 extra_dollar.py                       # n = 0..100
python3 extra_dollar.py --max 300

python3 play.py                               # play against the computer
python3 play.py --hints                       # also show the result with best play after each auction
```

`play.py` asks for the version (discrete or continuous), your side (X or
O), each player's starting money and who picks the first square. In the
discrete version money is whole dollars under $100; in the continuous version
it can be any amount, like 12.5. Squares are numbered 1–9 left to right, top
to bottom. The computer settles its bid before you type yours, and if a
position can be forced, it plays the move that forces it.
