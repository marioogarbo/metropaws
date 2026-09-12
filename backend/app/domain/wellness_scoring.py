"""Scoring rubric for the public Pet Wellness Readiness Check.

Eight preventive-care areas, 100 points in total. The visitor answers with a
SLUG ("full" / "partial" / "none"), never with a point value, so a tampered
client can misreport which radio was clicked -- unfalsifiable in any design --
but cannot invent a score.

MIRRORED IN `website/lib/wellness-scoring.ts`, which runs the same rubric to
show the visitor a result instantly, with no network in the path. Editing the
questions, the points, the bands or the advice means editing BOTH files, and
the strings must match character for character: the website shows its own copy
and the server stores its own, so a divergence is a number that exists in one
place and not the other.

The declaration order of AREAS is load-bearing three times over: it is the
question order on the website, the column order in the admin export, and the
final tiebreak when two areas are equally weak.
"""
from dataclasses import dataclass

ANSWER_SLUGS = ("full", "partial", "none")

PET_TYPES = ("Dog", "Cat")

WEBSITE_SOURCE = "website_wellness_check"
EXPO_SOURCE = "WPE2026_BOOTH612"
SOURCES = (WEBSITE_SOURCE, EXPO_SOURCE)

SPEND_BRACKETS = (
    "Below PHP 3,000",
    "PHP 3,000 to PHP 5,999",
    "PHP 6,000 to PHP 9,999",
    "PHP 10,000 to PHP 19,999",
    "PHP 20,000 and above",
    "Rather not say",
)

ROADMAP_TIMEFRAMES = ("Next 30 days", "Next 3 months", "Within 12 months")

ROADMAP_LENGTH = len(ROADMAP_TIMEFRAMES)

CONSENT_TEXT_VERSION = "wellness-check-2026-09"


@dataclass(frozen=True)
class WellnessArea:
    """One question, its answers, and what to do about a weak one.

    `prompt` carries a `{pet}` placeholder rather than being pre-formatted, so
    the data stays serialisable and the pet's name is substituted in one place.
    """

    key: str
    short_label: str
    prompt: str
    points: dict[str, int]
    option_labels: dict[str, str]
    plan_title: str
    plan_detail: str
    maintenance_title: str
    maintenance_detail: str
    note: str = ""

    @property
    def max_points(self) -> int:
        return max(self.points.values())


AREAS: tuple[WellnessArea, ...] = (
    WellnessArea(
        key="vaccination",
        short_label="Core vaccinations",
        prompt="Are {pet}'s core vaccinations current?",
        points={"full": 20, "partial": 10, "none": 0},
        option_labels={
            "full": "Yes, current",
            "partial": "Partly current or not sure",
            "none": "Overdue or none",
        },
        plan_title="Book a core vaccination review",
        plan_detail=(
            "Review vaccination status with a licensed veterinarian and write "
            "down the next due date."
        ),
        maintenance_title="Keep the vaccination dates on file",
        maintenance_detail="Note the next due date so the schedule does not slip.",
    ),
    WellnessArea(
        key="vet",
        short_label="Preventive vet check",
        prompt="Has {pet} had a preventive vet check in the last 12 months?",
        points={"full": 15, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes",
            "partial": "More than 12 months ago or not sure",
            "none": "Never, or no regular preventive check",
        },
        plan_title="Schedule a preventive check",
        plan_detail=(
            "Plan a preventive veterinary check and ask what routine schedule "
            "suits your pet."
        ),
        maintenance_title="Hold the yearly check",
        maintenance_detail="Book the next preventive check before it is due.",
    ),
    WellnessArea(
        key="parasite",
        short_label="Parasite prevention",
        prompt="Is parasite prevention part of {pet}'s routine?",
        points={"full": 15, "partial": 7, "none": 0},
        option_labels={
            "full": "Yes, regular and current",
            "partial": "Occasional or not sure",
            "none": "No routine",
        },
        plan_title="Set a parasite prevention routine",
        plan_detail=(
            "Ask your veterinarian which parasite prevention suits your pet, "
            "and set reminders for the due dates."
        ),
        maintenance_title="Keep the prevention dates current",
        maintenance_detail="Stay on the schedule your veterinarian set.",
        note="This covers fleas, ticks, and deworming.",
    ),
    WellnessArea(
        key="dental",
        short_label="Dental and oral care",
        prompt="Does {pet} get regular dental or oral care?",
        points={"full": 10, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes, regular home or professional care",
            "partial": "Occasionally",
            "none": "Rarely or never",
        },
        plan_title="Start a dental routine",
        plan_detail=(
            "Add regular oral care at home, and raise dental checks with your "
            "veterinarian when appropriate."
        ),
        maintenance_title="Keep the dental routine going",
        maintenance_detail=(
            "Stay with the home and professional care already in place."
        ),
    ),
    WellnessArea(
        key="grooming",
        short_label="Grooming and hygiene",
        prompt="Does {pet} have a suitable grooming and hygiene routine?",
        points={"full": 10, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes, regular and suitable",
            "partial": "Irregular",
            "none": "No routine, or not sure",
        },
        plan_title="Settle a grooming schedule",
        plan_detail=(
            "Set a consistent grooming and hygiene routine that suits your pet."
        ),
        maintenance_title="Hold the grooming schedule",
        maintenance_detail="Keep the routine at the interval that already works.",
    ),
    WellnessArea(
        key="nutrition",
        short_label="Nutrition",
        prompt=(
            "Is {pet}'s feeding routine consistent and suited to their life stage?"
        ),
        points={"full": 10, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes",
            "partial": "Somewhat, or not sure",
            "none": "No consistent routine",
        },
        plan_title="Review the feeding plan",
        plan_detail=(
            "Check that feeding is consistent and that the diet suits your "
            "pet's age and needs."
        ),
        maintenance_title="Revisit the diet as they age",
        maintenance_detail=(
            "Check the diet still suits your pet as their life stage changes."
        ),
    ),
    WellnessArea(
        key="activity",
        short_label="Activity and enrichment",
        prompt="Does {pet} get regular activity or enrichment for their age?",
        points={"full": 10, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes, regular",
            "partial": "Occasional",
            "none": "Very limited",
        },
        plan_title="Build activity into the week",
        plan_detail=(
            "Work regular, age-appropriate exercise and enrichment into the "
            "weekly routine."
        ),
        maintenance_title="Keep the weekly activity up",
        maintenance_detail="Adjust the activity as your pet's energy changes.",
        note="Play, training, and walks all count.",
    ),
    WellnessArea(
        key="records",
        short_label="Records and reminders",
        prompt="Do you keep wellness records and reminders for {pet}?",
        points={"full": 10, "partial": 5, "none": 0},
        option_labels={
            "full": "Yes, organised records with reminders",
            "partial": "Partial records",
            "none": "No organised records",
        },
        plan_title="Put the records in one place",
        plan_detail=(
            "Organise vaccination, consultation, grooming and preventive-care "
            "records, and set reminders for what is next."
        ),
        maintenance_title="Keep the records up to date",
        maintenance_detail="Add each visit to the record while it is fresh.",
    ),
)

AREA_BY_KEY: dict[str, WellnessArea] = {area.key: area for area in AREAS}

TOTAL_POINTS = sum(area.max_points for area in AREAS)

# Descending, so the first threshold a score clears is its band.
BANDS: tuple[tuple[int, str, str], ...] = (
    (
        85,
        "Strong Wellness Routine",
        "Nothing here needs fixing. Keep it on schedule.",
    ),
    (
        70,
        "Good Foundation, Some Areas to Strengthen",
        "The foundation is there. A few areas would benefit from attention.",
    ),
    (
        50,
        "Wellness Planning Recommended",
        "Several parts of the routine are running without a plan behind them.",
    ),
    (
        0,
        "Several Preventive Care Areas Need Attention",
        "Start with the first item below. It carries the most weight.",
    ),
)


@dataclass(frozen=True)
class RoadmapStep:
    timeframe: str
    area: str
    title: str
    detail: str


@dataclass(frozen=True)
class WellnessResult:
    area_scores: dict[str, int]
    total_score: int
    band: str
    band_reading: str
    strong_areas: list[str]
    areas_to_strengthen: list[str]
    roadmap: list[RoadmapStep]


def validate_answers(answers: dict[str, str]) -> dict[str, str]:
    """Check a submitted answer set against the rubric, or raise ValueError."""
    if not isinstance(answers, dict):
        raise ValueError("Answers must be an object keyed by wellness area.")

    missing = sorted(AREA_BY_KEY.keys() - answers.keys())
    if missing:
        raise ValueError(f"Missing answers for: {', '.join(missing)}")

    unknown = sorted(answers.keys() - AREA_BY_KEY.keys())
    if unknown:
        raise ValueError(f"Unknown wellness areas: {', '.join(unknown)}")

    bad = sorted(key for key, slug in answers.items() if slug not in ANSWER_SLUGS)
    if bad:
        raise ValueError(
            f"Answers must be one of {', '.join(ANSWER_SLUGS)}. "
            f"Bad values for: {', '.join(bad)}"
        )

    return {area.key: answers[area.key] for area in AREAS}


def score_areas(answers: dict[str, str]) -> dict[str, int]:
    return {area.key: area.points[answers[area.key]] for area in AREAS}


def band_for(total_score: int) -> tuple[str, str]:
    for threshold, name, reading in BANDS:
        if total_score >= threshold:
            return name, reading
    raise ValueError(f"No band covers a score of {total_score}")


def split_areas(area_scores: dict[str, int]) -> tuple[list[str], list[str]]:
    """Split the areas into strong and to-strengthen, at full marks.

    Full marks is the bar rather than a ratio because it maps exactly onto what
    the visitor tapped: they either answered "yes" or they did not.
    """
    strong = [a.short_label for a in AREAS if area_scores[a.key] == a.max_points]
    strengthen = [a.short_label for a in AREAS if area_scores[a.key] < a.max_points]
    return strong, strengthen


def build_roadmap(area_scores: dict[str, int]) -> list[RoadmapStep]:
    """The three weakest areas, worst first, as dated actions.

    Ties break on the area's weight (a 0/20 vaccination gap outranks a 0/10
    grooming gap) and then on declaration order, so the roadmap is fully
    deterministic: two people comparing phones at the booth see the same three
    steps for the same answers.

    A perfect score still gets three steps, but they switch to maintenance
    wording. Telling someone who answered everything correctly to go fix three
    things is the bug that makes a perfect score feel broken.
    """
    ranked = sorted(
        AREAS,
        key=lambda area: (area_scores[area.key] / area.max_points, -area.max_points),
    )
    weakest = ranked[:ROADMAP_LENGTH]
    nothing_to_fix = all(area_scores[a.key] == a.max_points for a in weakest)

    return [
        RoadmapStep(
            timeframe=timeframe,
            area=area.short_label,
            title=area.maintenance_title if nothing_to_fix else area.plan_title,
            detail=area.maintenance_detail if nothing_to_fix else area.plan_detail,
        )
        for timeframe, area in zip(ROADMAP_TIMEFRAMES, weakest)
    ]


def evaluate(answers: dict[str, str]) -> WellnessResult:
    """Score a validated answer set. The one entry point the router calls."""
    area_scores = score_areas(answers)
    total_score = sum(area_scores.values())
    band, reading = band_for(total_score)
    strong, strengthen = split_areas(area_scores)
    return WellnessResult(
        area_scores=area_scores,
        total_score=total_score,
        band=band,
        band_reading=reading,
        strong_areas=strong,
        areas_to_strengthen=strengthen,
        roadmap=build_roadmap(area_scores),
    )
