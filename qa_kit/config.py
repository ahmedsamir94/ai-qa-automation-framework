"""One configuration for every suite. The two values that change between runs come from the environment."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "rules" / "shop-rules.md"
SUITES = ROOT / "suites"

# Where results, evidence and reports go. The planted-fault runs each get their own folder.
BUILD = Path(os.environ.get("QA_BUILD", ROOT / "build")).resolve()

# The share of rules that must have a test before a cycle may start, in percent.
TARGET = float(os.environ.get("QA_COVERAGE", "99"))
