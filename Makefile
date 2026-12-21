# Auction tic-tac-toe: discrete vs continuous.
# Nothing needs compiling; "make" checks that Python 3.8+ and numpy are available.
#
#   make              check the requirements
#   make test         run the test script (opponent amount $$100)
#   make test V=250   run it with the other player starting with $$250
#   make play         play against the computer

PYTHON ?= python3
V ?= 100

all: check

check:
	@$(PYTHON) -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" \
		|| { echo "Python 3.8 or newer is needed"; exit 1; }
	@$(PYTHON) -c "import numpy" 2>/dev/null \
		|| { echo "numpy is missing; install it with:  $(PYTHON) -m pip install --user numpy"; exit 1; }
	@chmod +x test.sh
	@echo "Ready. Run ./test.sh (or make test) for the results, or make play to play."

test: check
	./test.sh $(V)

play: check
	$(PYTHON) play.py

clean:
	rm -rf __pycache__ data

.PHONY: all check test play clean