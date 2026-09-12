"""The public wellness check endpoint and its admin side.

The load-bearing property here is that the SERVER owns the score. The website
computes its own copy so the visitor sees a result without waiting on a cold
Render instance, but what gets stored — and therefore what the business later
consolidates — is only ever this process's arithmetic.
"""
import io

import pytest
from openpyxl import load_workbook

from app import auth as auth_utils, models
from app.domain import wellness_scoring as scoring
from app.routers import wellness_checks

BEST_ANSWERS = {area.key: "full" for area in scoring.AREAS}
WORST_ANSWERS = {area.key: "none" for area in scoring.AREAS}


def submission(**overrides) -> dict:
    """A complete submission. Every field here is required (Mario, 2026-09-12)."""
    return {
        "answers": BEST_ANSWERS,
        "pet_type": "Dog",
        "pet_name": "Luna",
        "owner_name": "Ramon Cruz",
        "contact_phone": "09171234567",
    } | overrides


@pytest.fixture
def admin(db):
    user = models.User(
        email="admin@example.test", password_hash="x", role=models.UserRole.admin
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def public(client):
    """The public client, with throttling off so tests stay independent."""
    from app import main

    main.app.dependency_overrides[wellness_checks._check_rate_limit] = lambda: None
    yield client
    main.app.dependency_overrides.pop(wellness_checks._check_rate_limit, None)


@pytest.fixture
def admin_client(public, admin):
    from app import main

    main.app.dependency_overrides[auth_utils.require_admin] = lambda: admin
    yield public
    main.app.dependency_overrides.pop(auth_utils.require_admin, None)


def test_a_submission_is_accepted(public):
    assert public.post("/wellness-checks", json=submission()).status_code == 201


def test_the_server_scores_the_answers(public):
    body = public.post("/wellness-checks", json=submission()).json()
    assert body["total_score"] == 100


def test_the_band_comes_back_with_the_score(public):
    body = public.post("/wellness-checks", json=submission()).json()
    assert body["band"] == "Strong Wellness Routine"


def test_a_client_supplied_score_is_ignored(public, db):
    """A browser can lie about which radio was tapped. It cannot invent a score."""
    public.post(
        "/wellness-checks",
        json=submission(answers=WORST_ANSWERS, total_score=100),
    )
    assert db.query(models.WellnessCheck).one().total_score == 0


def test_the_stored_row_keeps_the_per_area_points(public, db):
    public.post("/wellness-checks", json=submission())
    stored = db.query(models.WellnessCheck).one()
    assert stored.area_scores["vaccination"] == 20


def test_the_roadmap_comes_back_with_three_steps(public):
    body = public.post("/wellness-checks", json=submission()).json()
    assert len(body["roadmap"]) == 3


def test_an_unknown_source_is_rejected(public):
    response = public.post("/wellness-checks", json=submission(source="spam-campaign"))
    assert response.status_code == 422


def test_the_expo_source_is_accepted(public, db):
    public.post("/wellness-checks", json=submission(source=scoring.EXPO_SOURCE))
    assert db.query(models.WellnessCheck).one().source == scoring.EXPO_SOURCE


def test_the_source_defaults_to_the_website(public, db):
    public.post("/wellness-checks", json=submission())
    assert db.query(models.WellnessCheck).one().source == scoring.WEBSITE_SOURCE


def test_an_unknown_pet_type_is_rejected(public):
    assert public.post("/wellness-checks", json=submission(pet_type="Iguana")).status_code == 422


def test_a_malformed_mobile_is_rejected(public):
    response = public.post("/wellness-checks", json=submission(contact_phone="12345"))
    assert response.status_code == 422


def test_a_mobile_is_stored_in_the_house_ten_digit_form(public, db):
    public.post("/wellness-checks", json=submission(contact_phone="+63 917 123 4567"))
    assert db.query(models.WellnessCheck).one().contact_phone == "9171234567"


def test_an_incomplete_answer_set_is_rejected(public):
    partial = {k: v for k, v in BEST_ANSWERS.items() if k != "records"}
    assert public.post("/wellness-checks", json=submission(answers=partial)).status_code == 422


def test_without_consent_the_contact_is_still_stored(public, db):
    """Mario's call, 2026-09-12: consent governs follow-up, not storage."""
    public.post("/wellness-checks", json=submission(consent_given=False))
    assert db.query(models.WellnessCheck).one().contact_phone == "9171234567"


def test_a_declined_consent_is_recorded_as_declined(public, db):
    public.post("/wellness-checks", json=submission(consent_given=False))
    assert db.query(models.WellnessCheck).one().consent_given is False


def test_a_given_consent_is_recorded_as_given(public, db):
    public.post("/wellness-checks", json=submission(consent_given=True))
    assert db.query(models.WellnessCheck).one().consent_given is True


def test_a_submission_without_a_pet_name_is_rejected(public):
    payload = submission()
    del payload["pet_name"]
    assert public.post("/wellness-checks", json=payload).status_code == 422


def test_a_whitespace_only_pet_name_is_rejected(public):
    assert public.post("/wellness-checks", json=submission(pet_name="   ")).status_code == 422


def test_a_submission_without_an_owner_name_is_rejected(public):
    payload = submission()
    del payload["owner_name"]
    assert public.post("/wellness-checks", json=payload).status_code == 422


def test_a_submission_with_no_way_to_reach_anyone_is_rejected(public):
    """The whole point of the required contact step is a reachable lead."""
    payload = submission()
    del payload["contact_phone"]
    assert public.post("/wellness-checks", json=payload).status_code == 422


def test_an_email_alone_satisfies_the_contact_requirement(public, db):
    payload = submission(contact_email="ramon@example.com")
    del payload["contact_phone"]
    public.post("/wellness-checks", json=payload)
    assert db.query(models.WellnessCheck).one().contact_email == "ramon@example.com"


def test_a_pet_name_is_stored_trimmed(public, db):
    public.post("/wellness-checks", json=submission(pet_name="  Luna  "))
    assert db.query(models.WellnessCheck).one().pet_name == "Luna"


def test_replaying_a_submission_id_does_not_create_a_second_row(public, db):
    payload = submission(client_submission_id="booth-retry-1")
    public.post("/wellness-checks", json=payload)
    public.post("/wellness-checks", json=payload)
    assert db.query(models.WellnessCheck).count() == 1


def test_replaying_a_submission_id_returns_the_original_result(public):
    payload = submission(client_submission_id="booth-retry-2")
    first = public.post("/wellness-checks", json=payload).json()
    replayed = public.post("/wellness-checks", json=payload).json()
    assert replayed["id"] == first["id"]


def test_the_admin_list_returns_the_stored_checks(admin_client):
    admin_client.post("/wellness-checks", json=submission())
    assert len(admin_client.get("/admin/wellness-checks").json()) == 1


def test_the_admin_list_filters_by_source(admin_client):
    admin_client.post("/wellness-checks", json=submission())
    admin_client.post("/wellness-checks", json=submission(source=scoring.EXPO_SOURCE))
    rows = admin_client.get(
        f"/admin/wellness-checks?source={scoring.EXPO_SOURCE}"
    ).json()
    assert len(rows) == 1


def test_the_admin_list_filters_by_consent(admin_client):
    admin_client.post("/wellness-checks", json=submission(consent_given=True))
    admin_client.post("/wellness-checks", json=submission(consent_given=False))
    assert len(admin_client.get("/admin/wellness-checks?consent_given=true").json()) == 1


def test_a_check_can_be_deleted(admin_client, db):
    created = admin_client.post("/wellness-checks", json=submission()).json()
    admin_client.delete(f"/admin/wellness-checks/{created['id']}")
    assert db.query(models.WellnessCheck).count() == 0


def test_deleting_a_missing_check_is_a_404(admin_client):
    assert admin_client.delete("/admin/wellness-checks/nope").status_code == 404


def test_the_export_writes_one_row_per_check(admin_client):
    admin_client.post("/wellness-checks", json=submission())
    admin_client.post("/wellness-checks", json=submission(answers=WORST_ANSWERS))
    sheet = load_workbook(
        io.BytesIO(admin_client.get("/admin/exports/wellness-checks.xlsx").content)
    ).active
    assert sheet.max_row == 3  # one header row plus two checks


def test_the_export_carries_a_column_for_every_area_twice(admin_client):
    """Once as the label the visitor read, once as points they can pivot."""
    sheet = load_workbook(
        io.BytesIO(admin_client.get("/admin/exports/wellness-checks.xlsx").content)
    ).active
    assert sheet.max_column == 12 + 2 * len(scoring.AREAS)


def test_the_export_spells_out_the_answer_the_visitor_chose(admin_client):
    admin_client.post("/wellness-checks", json=submission())
    sheet = load_workbook(
        io.BytesIO(admin_client.get("/admin/exports/wellness-checks.xlsx").content)
    ).active
    headers = [cell.value for cell in sheet[1]]
    chosen = sheet.cell(row=2, column=headers.index("Core vaccinations") + 1).value
    assert chosen == "Yes, current"


def test_the_export_records_whether_consent_was_given(admin_client):
    admin_client.post("/wellness-checks", json=submission(consent_given=False))
    sheet = load_workbook(
        io.BytesIO(admin_client.get("/admin/exports/wellness-checks.xlsx").content)
    ).active
    headers = [cell.value for cell in sheet[1]]
    assert sheet.cell(row=2, column=headers.index("Consent Given") + 1).value == "No"
