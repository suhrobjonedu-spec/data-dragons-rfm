"""Smoke tests: every page of the Streamlit app runs without an exception,
and the main filters change the numbers (run: python -m pytest)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.config import CLEAN_PARQUET

APP = str(Path(__file__).resolve().parents[1] / "app" / "app.py")
PAGES = ["views/home.py", "views/segments.py", "views/sales.py", "views/cohorts.py",
         "views/clusters.py", "views/campaign.py", "views/basket.py", "views/method.py",
         "views/validation.py", "views/customer.py"]

pytestmark = pytest.mark.skipif(not CLEAN_PARQUET.exists(), reason="run scripts/prepare_data.py first")


@pytest.fixture(scope="module")
def app():
    at = AppTest.from_file(APP, default_timeout=240)
    at.run()
    assert not at.exception
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(app, page):
    app.switch_page(page)
    app.run()
    assert not app.exception, [e.message for e in app.exception]


def test_market_filter_changes_kpis(app):
    app.switch_page("views/segments.py")
    app.run()
    before = app.metric[0].value
    market = app.sidebar.button_group[0]          # the "Market" segmented control
    market.set_value("International").run()
    assert not app.exception
    after = app.metric[0].value
    assert before != after


def test_template_email_button(app):
    app.switch_page("views/campaign.py")
    app.run()
    button = next(b for b in app.button if b.label == "Draft the e-mail")
    button.click().run()
    assert not app.exception
    assert any("Subject:" in m.value for m in app.markdown)


def test_overview_button_opens_the_group(app):
    app.switch_page("views/home.py")
    app.run()
    button = next(b for b in app.button if b.label == "See the Win back customers")
    button.click().run()
    assert not app.exception
    assert set(app.session_state["seg_pick"]) == {"At Risk", "Can't Lose Them"}


def test_strategy_button_opens_the_email_drafter(app):
    app.switch_page("views/segments.py")
    app.run()
    next(b for b in app.button if b.label == "Draft marketing e-mail with AI").click().run()
    assert not app.exception
    assert app.session_state["em_seg"] in {"Champions", "At Risk", "Can't Lose Them", "Loyal Customers",
                                           "Potential Loyalists", "New Customers", "Need Attention", "Lost"}
