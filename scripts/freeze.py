"""Freeze settings, rules and lines of a clip before anybody counts it.

python scripts/freeze.py C_D1
python scripts/freeze.py scoring      the cause rules, before any test clip is scored
"""

import sys

from dronecount.freeze import freeze

for name in sys.argv[1:]:
    freeze(name)
    print(f"{name}: frozen")
