"""Reads the rules the product must follow from a plain Markdown file."""

import re
from dataclasses import dataclass
from pathlib import Path

from . import config

ROW = re.compile(r"^\|\s*([A-Z]+-\d+)\s*\|\s*(.+?)\s*\|\s*(P\d)\s*\|$")


@dataclass(frozen=True)
class Rule:
    id: str
    text: str
    area: str
    priority: str


def read(path=config.RULES):
    """All rules by their id, in the order of the file."""
    found, area = {}, ""
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            area = line[3:].strip()
        elif match := ROW.match(line):
            rule = Rule(match[1], match[2], area, match[3])
            if rule.id in found:
                raise ValueError(f"{rule.id} is in the rules file twice")
            found[rule.id] = rule
    return found


def same_words(quote, text):
    return " ".join(quote.split()) == " ".join(text.split())
