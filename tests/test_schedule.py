from app import agent
from app.tools.auth import Caller
from tests.helpers import future_day, slot


def _schedule(conn, caller, world):
    return agent.dispatch(conn, caller, "get_doctor_schedule",
                          {"doctor_id": world.doc1, "date": future_day(0).isoformat()})


def test_a_nurse_sees_booked_times_and_names_only(conn, world):
    booked = agent.dispatch(conn, world.nurse, "book_appointment",
                            {"doctor_id": world.doc1, "slot_start": slot(future_day(0), 10).isoformat(),
                             "patient_id": world.pat1})
    assert booked["ok"]
    result = _schedule(conn, world.nurse, world)
    assert result["ok"]
    [row] = result["data"]["appointments"]
    assert row["time"] == "10:00" and set(row) == {"time", "patient"}


def test_others_cannot_see_the_schedule(conn, world):
    for caller in (world.visitor, world.patient1, world.doctor1):
        assert _schedule(conn, caller, world)["ok"] is False
    assert "get_doctor_schedule" not in {d.name for d in agent.tools_for(Caller())}