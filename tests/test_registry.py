from conftest import chart, dataset

from life4.life4.core import Life4RankEnum
from life4.life4.ranks.registry import IN_SCOPE, life4_version, load_ranks


def test_life4_version_names_the_vendored_patch():
    # The API carries no version, so scripts/fetch_ranks.py records it beside
    # the snapshot. Bump this literal in the same commit as the new snapshot.
    assert life4_version() == "6.1"


def test_scope_is_pearl_through_emerald():
    assert IN_SCOPE == (
        Life4RankEnum.Pearl,
        Life4RankEnum.Topaz,
        Life4RankEnum.Amethyst,
        Life4RankEnum.Emerald,
    )


def test_every_in_scope_tier_has_five_subranks():
    ranks = load_ranks()
    assert set(ranks) == set(IN_SCOPE)
    for tier, subranks in ranks.items():
        assert [r.subrank for r in subranks] == [1, 2, 3, 4, 5], tier


def test_out_of_scope_tiers_are_filtered_before_validation():
    # Copper carries `calories` and `set` goals the parser rejects. If the
    # filter ran after validation this call would raise.
    load_ranks()


def test_amethyst_one_matches_the_published_requirements():
    amethyst = load_ranks()[Life4RankEnum.Amethyst][0]
    # LIFE4 6.1, copied from the rendered Amethyst I card on
    # life4ddr.com/rank-requirements.
    assert [str(r) for r in amethyst.requirements] == [
        "Clear all 14s over 985k (20E, 975k)",
        "PFC 60 14s",
        "AAA 210 14s",
        "Clear all 15s over 975k (30E, 950k)",
        "PFC 10 15s",
        "AAA 120 15s",
        "Clear all 16s over 950k (30E, 900k)",
        "PFC a 16",
        "AAA 60 16s",
        "Clear 90 17s over 900k (20E, 850k)",
        "AAA 10 17s",
        "Clear 15 18s over 800k (5E, 750k)",
        "950k+ an 18",
        "700k+ a 19",
        "MFC a 6+",
        "SDP a 13+",
        "MA Points: 6",
        "Earn Amethyst or above on 1 Trial",
    ]


def test_substitutions_load_separately_from_requirements():
    # Emerald V carries an MA Points goal on each side, with different
    # thresholds, so a mix-up between the two lists shows here.
    emerald_5 = load_ranks()[Life4RankEnum.Emerald][4]
    requirements = [str(r) for r in emerald_5.requirements]
    substitutions = [str(s) for s in emerald_5.substitutions]
    assert "MA Points: 20" in requirements
    assert "MA Points: 50" in substitutions
    assert "MA Points: 50" not in requirements


def test_total_in_scope_goal_count():
    ranks = load_ranks()
    total = sum(
        len(r.requirements) + len(r.substitutions)
        for subranks in ranks.values()
        for r in subranks
    )
    assert total == 660


def test_every_in_scope_requirement_survives_the_ui_access_path():
    """Every requirement evaluates and renders without raising.

    Life4RankDisplay reads .multiple_levels, then .level, then calls
    is_satisfied, display_str and blockers on each requirement. A model
    change that breaks any of those shows up here rather than as a blank
    column in the browser.
    """
    charts = []
    for level in range(1, 20):
        charts.append(
            chart(
                title=f"played-{level}",
                level=level,
                score=950_000,
                record_on="1/1/2026",
            )
        )
        charts.append(chart(title=f"unplayed-{level}", level=level))
    data = dataset(*charts)

    evaluated = 0
    for subranks in load_ranks().values():
        for rank in subranks:
            for req in (*rank.requirements, *rank.substitutions):
                evaluated += 1
                req.is_satisfied(data)
                req.display_str(data)
                req.blockers(data)
                if not req.multiple_levels:
                    assert isinstance(req.level, int), req
    assert evaluated == 660
