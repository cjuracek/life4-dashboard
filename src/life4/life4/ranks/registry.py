"""Loads the vendored LIFE4 snapshot into Life4Rank objects.

Only the in-scope tiers are parsed. The filter runs *before* validation on
purpose: Copper and Bronze carry `calories` and `set` goals that the strict
parser rejects, and they are out of scope precisely because neither can be
derived from a score sheet.
"""

import json
from functools import cache
from importlib.resources import files

from life4.life4.core import Life4Rank, Life4RankEnum
from life4.life4.ranks.parser import parse_goal

#: These four are a preference, not a limit. Silver, Gold, Platinum, Diamond,
#: Cobalt, Onyx and Ruby were measured against this parser on the LIFE4 6.1
#: snapshot: all 509 + 255 of their goals parse, and every string they render
#: appears verbatim in the conformance fixture. Adding a name here is the
#: whole change.
#:
#: Copper and Bronze are a real limit -- see the module docstring.
IN_SCOPE = (
    Life4RankEnum.Pearl,
    Life4RankEnum.Topaz,
    Life4RankEnum.Amethyst,
    Life4RankEnum.Emerald,
)

_SNAPSHOT = files("life4.life4.ranks").joinpath("data/ranks.json")
_VERSION = files("life4.life4.ranks").joinpath("data/version.json")


@cache
def life4_version() -> str:
    """The LIFE4 patch the snapshot was fetched under, e.g. "6.1".

    The API response carries no version, so scripts/fetch_ranks.py records the
    one it was told alongside the snapshot.
    """
    return json.loads(_VERSION.read_text(encoding="utf-8"))["life4_version"]


@cache
def load_ranks() -> dict[Life4RankEnum, list[Life4Rank]]:
    payload = json.loads(_SNAPSHOT.read_text(encoding="utf-8"))
    in_scope_names = {rank.name for rank in IN_SCOPE}

    ranks: dict[Life4RankEnum, list[Life4Rank]] = {tier: [] for tier in IN_SCOPE}
    for entry in payload:
        if entry["name"] not in in_scope_names:
            continue
        tier = Life4RankEnum[entry["name"]]
        requirements = entry["requirements"]
        ranks[tier].append(
            Life4Rank(
                rank=tier,
                subrank=entry["tier"],
                requirements=[parse_goal(goal) for goal in requirements["goals"]],
                substitutions=[
                    parse_goal(goal) for goal in requirements.get("substitutions") or []
                ],
            )
        )

    for subranks in ranks.values():
        subranks.sort(key=lambda rank: rank.subrank)
    return ranks
