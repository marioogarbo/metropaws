"""The Pet Wellness Readiness Check rubric — app.domain.wellness_scoring.

The number this module produces is a public claim: it is shown to a stranger at
an expo booth and stored as the figure the business later consolidates. It is
also mirrored by hand in `website/lib/wellness-scoring.ts`, so these tests pin
the arithmetic and the band edges that the two copies must agree on.
"""
import pytest

from app.domain import wellness_scoring as scoring


def answers_all(slug: str) -> dict[str, str]:
    return {area.key: slug for area in scoring.AREAS}


def test_the_area_maximums_sum_to_one_hundred():
    assert scoring.TOTAL_POINTS == 100


def test_every_area_offers_exactly_the_three_answer_slugs():
    assert all(
        tuple(area.points) == scoring.ANSWER_SLUGS for area in scoring.AREAS
    )


def test_every_area_labels_every_answer_it_scores():
    assert all(
        area.points.keys() == area.option_labels.keys() for area in scoring.AREAS
    )


def test_all_best_answers_score_one_hundred():
    assert scoring.evaluate(answers_all("full")).total_score == 100


def test_all_worst_answers_score_zero():
    assert scoring.evaluate(answers_all("none")).total_score == 0


@pytest.mark.parametrize(
    "score, expected",
    [
        (100, "Strong Wellness Routine"),
        (85, "Strong Wellness Routine"),
        (84, "Good Foundation, Some Areas to Strengthen"),
        (70, "Good Foundation, Some Areas to Strengthen"),
        (69, "Wellness Planning Recommended"),
        (50, "Wellness Planning Recommended"),
        (49, "Several Preventive Care Areas Need Attention"),
        (0, "Several Preventive Care Areas Need Attention"),
    ],
)
def test_the_band_boundaries_are_inclusive_at_the_threshold(score, expected):
    assert scoring.band_for(score)[0] == expected


def test_only_full_marks_counts_as_a_strong_area():
    strong, _ = scoring.split_areas(scoring.score_areas(answers_all("full")))
    assert len(strong) == len(scoring.AREAS)


def test_a_partial_answer_is_flagged_to_strengthen():
    answers = answers_all("full") | {"dental": "partial"}
    _, strengthen = scoring.split_areas(scoring.score_areas(answers))
    assert strengthen == ["Dental and oral care"]


def test_the_roadmap_takes_the_three_weakest_areas():
    answers = answers_all("full") | {
        "dental": "none",
        "grooming": "none",
        "records": "none",
    }
    roadmap = scoring.evaluate(answers).roadmap
    assert [step.area for step in roadmap] == [
        "Dental and oral care",
        "Grooming and hygiene",
        "Records and reminders",
    ]


def test_the_roadmap_breaks_ties_on_the_heavier_area_first():
    """Two areas can be equally weak as a ratio but not equally important.

    Everything at zero is an eight-way tie on ratio, so the order has to come
    from the points each area carries: vaccination (20) outranks the vet check
    (15), which outranks parasite prevention (15) on declaration order.
    """
    roadmap = scoring.evaluate(answers_all("none")).roadmap
    assert [step.area for step in roadmap] == [
        "Core vaccinations",
        "Preventive vet check",
        "Parasite prevention",
    ]


def test_the_roadmap_is_the_same_every_time_for_the_same_answers():
    answers = answers_all("partial")
    assert scoring.evaluate(answers).roadmap == scoring.evaluate(answers).roadmap


def test_a_perfect_score_still_gets_three_steps():
    assert len(scoring.evaluate(answers_all("full")).roadmap) == 3


def test_a_perfect_score_gets_maintenance_wording_not_fixes():
    roadmap = scoring.evaluate(answers_all("full")).roadmap
    assert roadmap[0].title == scoring.AREA_BY_KEY["vaccination"].maintenance_title


def test_one_weak_area_still_gets_improvement_wording():
    answers = answers_all("full") | {"dental": "none"}
    roadmap = scoring.evaluate(answers).roadmap
    assert roadmap[0].title == scoring.AREA_BY_KEY["dental"].plan_title


def test_an_unknown_answer_slug_is_rejected():
    with pytest.raises(ValueError, match="must be one of"):
        scoring.validate_answers(answers_all("maybe"))


def test_a_missing_area_is_rejected():
    answers = answers_all("full")
    del answers["records"]
    with pytest.raises(ValueError, match="Missing answers for: records"):
        scoring.validate_answers(answers)


def test_an_unknown_area_is_rejected():
    answers = answers_all("full") | {"astrology": "full"}
    with pytest.raises(ValueError, match="Unknown wellness areas: astrology"):
        scoring.validate_answers(answers)


def test_validated_answers_come_back_in_question_order():
    shuffled = dict(reversed(list(answers_all("full").items())))
    validated = scoring.validate_answers(shuffled)
    assert list(validated) == [area.key for area in scoring.AREAS]
