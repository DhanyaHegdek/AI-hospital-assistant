import pytest
from fastapi import HTTPException

from app import main, traces
from app.tools.auth import Caller


def test_cost_uses_the_configured_prices(monkeypatch):
    monkeypatch.setenv("PRICE_IN_PER_M", "1")
    monkeypatch.setenv("PRICE_OUT_PER_M", "2")
    assert traces.estimate_cost(1_000_000, 500_000) == 2.0


def test_only_an_admin_can_see_traces():
    for caller in (Caller(), Caller("nurse"), Caller("patient", patient_id=1)):
        with pytest.raises(HTTPException) as e:
            main.recent_traces(caller)
        assert e.value.status_code == 403
    assert isinstance(main.recent_traces(Caller("admin")), list)