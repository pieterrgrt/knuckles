import os

os.environ.setdefault("KN_WERKER", "0")  # geen achtergrondthread in tests; werker.stap() wordt direct aangeroepen
