from services.api.tests.disposable_browser_fixture import REAL_DB, browser_preservation_profile, disposable_browser_fixture
import os

from services.api.app.repositories import REPOSITORIES, SQLiteRepositories

def test_disposable_browser_fixture_creates_real_generated_plan_and_cleans_up():
    with disposable_browser_fixture() as fixture:
        assert fixture["database"].resolve() != REAL_DB
        assert fixture["database"].exists()
        assert REPOSITORIES.get(fixture["athlete_id"])["races"][2]["end_date"] == "2026-11-08"
        assert REPOSITORIES.get_plan(fixture["plan_id"])["version_number"] == 1
    assert not fixture["database"].exists()


def test_disposable_browser_fixture_ignores_and_restores_developer_supabase_url(monkeypatch):
    developer_url = "postgresql://developer-shell.example.invalid/production"
    monkeypatch.setenv("SUPABASE_DB_URL", developer_url)

    with disposable_browser_fixture() as fixture:
        assert os.getenv("SUPABASE_DB_URL") is None
        assert isinstance(REPOSITORIES._get(), SQLiteRepositories)
        assert REPOSITORIES._get().path.resolve() == fixture["database"].resolve()

    assert os.getenv("SUPABASE_DB_URL") == developer_url


def test_disposable_browser_fixture_seeds_the_explicit_preservation_constraints():
    first = browser_preservation_profile()
    second = browser_preservation_profile()
    first["dated_training_constraints"][0]["category_permissions"]["strength"] = True
    assert second["dated_training_constraints"][0]["category_permissions"] == {"strength": False}

    with disposable_browser_fixture() as fixture:
        profile = REPOSITORIES.get(fixture["athlete_id"])

    assert profile["weekly_availability"][0]["category_permissions"] == {"strength": False}
    assert profile["dated_training_constraints"] == [{
        "date": "2026-09-16", "available": True, "max_training_minutes": 0,
        "category_permissions": {"strength": False},
        "modality_permissions": {"on_water": False},
    }]
    assert profile["training_preferences"]["category_opt_outs"] == ["general_aerobic"]
    assert profile["training_context"]["demanding_double_authorized"] is False
    assert profile["cross_training"]["modalities"]["bike"] == {
        "enabled": True, "routine_standalone_authorized": False,
        "supplemental_aerobic_authorized": False,
        "weather_substitution_authorized": False,
    }
