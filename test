#!/bin/bash
#
# Test script for our final project: discrete vs continuous auction tic-tac-toe.
#
#   ./test.sh          # the other player starts with $100
#   ./test.sh 250      # ... or with any whole amount from $1 to $300
#
# Runs in well under a minute.

cd "$(dirname "$0")" || exit 1
PYTHON=${PYTHON:-python3}
V=${1:-100}

if ! [[ "$V" =~ ^[0-9]+$ ]] || [ "$V" -lt 1 ] || [ "$V" -gt 300 ]; then
    echo "usage: ./test.sh [amount from 1 to 300]"
    exit 1
fi
if ! $PYTHON -c "import numpy" 2>/dev/null; then
    echo "numpy is missing; install it with:  $PYTHON -m pip install --user numpy"
    exit 1
fi

banner() {
    echo
    echo "======================================================================"
    echo "$1"
    echo "======================================================================"
}

cat <<'TEXT'
AUCTION TIC-TAC-TOE: DISCRETE VS CONTINUOUS

Group members: Elliot Lichtman and Shane Lee

THE GAME
  Tic-tac-toe where players buy squares instead of taking turns. X and O
  each start with some money. The "picker" chooses an empty square, then both
  players submit sealed bids. The higher bid takes the square and pays that
  bid to the bank; ties go to the picker. The player who lost the auction
  picks the next square. Three in a row wins; a full board is a draw.

  We study two versions:
    discrete   - money and bids are whole dollars
    continuous - money and bids can be any amount (only each player's
                 share of the total matters)

RESEARCH QUESTION
  How do the discrete and continuous versions of auction tic-tac-toe differ?
  In particular, how much money does a player need to force a win or hold a
  draw in each version, and how do whole-dollar bids change the answer?

WHAT THE CODE DOES
  Both solvers are exact. More money never hurts, so for every position
  (board + who picks next) and each goal (X wins / X doesn't lose) there is a
  threshold:
    discrete_solver.py   - need[o] = fewest whole dollars X needs to force the
                           goal when O has o, for every o up to a limit
                           (numpy tables, every position up to $100 in ~10s)
    continuous_solver.py - T = the share of the total money X needs; exact
                           fractions (every position in under a second)
  Both are built backwards from finished boards. We prove (README.md) and
  check that every auction has a pure saddle point, so no mixed strategies
  are ever needed and every position is a forced win, draw or loss.
    compare.py      - the tester: money needed in each version, given what the
                      other player starts with, plus sweeps over all amounts
                      and all positions
    extra_dollar.py - n+1 dollars against n, in both versions
    play.py         - play either version against the computer
TEXT

banner "1. Solve both versions and run the consistency checks"
$PYTHON discrete_solver.py --max-money 100 || exit 1
$PYTHON continuous_solver.py || exit 1

banner "2. Tester: the other player starts with \$$V"
$PYTHON compare.py "$V" || exit 1

banner "3. Every opponent amount from \$1 to \$100, and every position"
$PYTHON compare.py --sweep 100 --all-positions 100 || exit 1

banner "4. One extra dollar: n+1 against n"
$PYTHON extra_dollar.py --max 100 || exit 1

banner "RESULTS"
cat <<'TEXT'
The output above is our complete set of results (it all runs in under a
minute). In summary:

1. Both versions are decided by single (pure) bids. Every position is a
   forced win, draw or loss, and the solvers' checks confirm it.

2. Against an opponent with $100 (X picks first / O picks first), X needs:
     to force a win:   discrete $106 / $107
                       continuous more than $105.50 / more than $106.07
   In the continuous version only the share matters: X needs more than
   51.34% of the money (51.47% if O picks first), at any scale.

3. Whole dollars usually cost a little more. Over every position in the game
   with O holding $1-$100, the whole-dollar amount X needs is never more than
   $1 below the continuous one and at most $4 above it, and above it in 62%
   of cases (mean +$0.50). Outbidding a player who wins ties costs a whole
   extra dollar instead of a tiny amount, and that adds up over auctions.

4. At small stakes the versions really differ, because a whole dollar is a
   big share of the money:
   - Equal money is always a draw in the continuous version. With whole
     dollars, whoever picks first forces a win at $1-$5, $7 and $9 each.
   - With n+1 dollars against n, the richer player forces a win for n up to
     18 (continuous) vs up to 27 (discrete) when it picks first, and up to 16
     vs up to 10 when the poorer player picks first. In the discrete version
     wins and draws alternate before settling (e.g. win at n = 9-10 but draw
     at 7-8); in the continuous version the share (n+1)/(2n+1) falls steadily
     and the result changes only once.
   - At larger amounts the versions only disagree when the money split is
     within a few dollars of a threshold. For example, $58 vs $55 with X
     picking first is a win for X with whole dollars but a draw in the
     continuous version, where X needs more than $58.03.

REPRODUCING / GOING FURTHER
  ./test.sh 250                                  tester with the opponent at $250
  python3 compare.py 10 50 300                   any amounts from $1 to $300
  python3 compare.py --sweep 300 --all-positions 300    (1-2 minutes)
  python3 extra_dollar.py --max 300
  python3 continuous_solver.py --csv data        every threshold as CSV
  python3 play.py                                play against the computer
TEXT
