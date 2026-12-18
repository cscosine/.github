"""What a generated workflow of csorchestrator says of its project (`.github/workflows/<repo>.yml`): the providers
with their versions, and what it checks out, at which ref. The recipe is the source, and its workflow is always up to
date with it (a pre-commit hook): read here so that no recipe has to run. Used by ecosystem.py and
ecosystem_report.py."""

import json
import re
from typing import NamedTuple


class Checkout(NamedTuple):
    org: str
    repo: str
    ref: str


def providers(workflow: str) -> dict[str, str]:
    """Provider -> version, `{"csfoundation": "0.5.0"}`; its release is the tag `v<version>`."""
    m = re.search(r'"providers": (\{[^{}]*\})', workflow)
    return json.loads(m.group(1)) if m else {}


def checkouts(workflow: str) -> list[Checkout]:
    """Every repository it checks out, csCMake included, the project itself not (it has no `repository:`); once each."""
    found = re.findall(r"^\s+repository: (\S+)\n\s+ref: (\S+)$", workflow, re.M)
    return list(dict.fromkeys(Checkout(*name.strip("\"'").split("/", 1), ref.strip("\"'")) for name, ref in found))


CANDIDATE = re.compile(r"-rc(\d+)$")


def promoted(candidate: str, final: str, tags: list[str]) -> bool:
    """Is `final` what `candidate` became? It has the same files, so who uses the candidate is not behind. The last
    candidate of a final is the one it publishes."""
    if not CANDIDATE.search(candidate) or CANDIDATE.sub("", candidate) != final:
        return False
    rcs = [t for t in tags if CANDIDATE.search(t) and CANDIDATE.sub("", t) == final]
    return candidate == max(rcs, key=lambda t: int(CANDIDATE.search(t).group(1)), default=candidate)  # type: ignore[union-attr]
