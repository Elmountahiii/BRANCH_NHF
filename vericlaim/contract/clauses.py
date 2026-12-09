"""Read the clauses of the synthetic policy."""
import re
from dataclasses import dataclass

from vericlaim import config


@dataclass(frozen=True)
class Clause:
    id: str
    title: str
    text: str


def load_clauses() -> dict[str, Clause]:
    policy = config.CONTRACT_FILE.read_text(encoding="utf-8")
    sections = re.split(r"^## Clause (C-[0-9]{2}) - (.+)$", policy, flags=re.MULTILINE)
    return {
        clause_id: Clause(clause_id, title, body.strip("\n"))
        for clause_id, title, body in zip(sections[1::3], sections[2::3], sections[3::3])
    }
