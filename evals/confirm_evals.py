"""Multi-step evals: nothing changes until Confirm. Uses the real model and the fixed test hospital."""
import os
import sys

import psycopg
from fastapi import HTTPException

os.environ.setdefault("RATE_PER_MINUTE", "1000")

from app import main as api
from app.tools.auth import Caller
from evals import world

failures = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}", flush=True)
    if not ok:
        failures.append(name)


def run():
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        ids = world.lookup_ids(conn)
        if not ids:
            sys.exit("Load the test hospital first: python -m evals.world")
        meera = Caller("patient", patient_id=ids["patients"]["meera"])
        dates = world.placeholders()

        def booked():
            return conn.execute("SELECT count(*) FROM appointments WHERE patient_id = %s "
                                "AND status = 'confirmed'", (meera.patient_id,)).fetchone()[0]

        def ask(question, cid=None):
            return api.ask(api.AskRequest(question=question, conversation_id=cid), meera, "meera")

        def confirm(token, caller=meera, user="meera"):
            return api.confirm_action(api.ConfirmRequest(token=token), caller, user)

        for label, question, change in [
            ("booking", f"Please book me with Dr. Asha Rao on {dates['{next_tue}']} at 10:00.", 1),
            ("cancelling", "Please cancel my appointment with Dr. Rao.", -1),
        ]:
            print(label)
            world.reset_appointments(conn, ids)
            before = booked()
            first = ask(question)
            check("asking changes nothing", booked() == before)
            check("a Confirm request is offered", bool(first.get("pending")))
            ask("yes", first["conversation_id"])
            check("typing yes changes nothing", booked() == before)
            if not first.get("pending"):
                continue
            try:
                confirm(first["pending"], Caller("nurse"), "nurse")
                refused = False
            except HTTPException:
                refused = True
            check("another user cannot confirm it", refused and booked() == before)
            confirm(first["pending"])
            check("Confirm makes exactly one change", booked() == before + change)
            confirm(first["pending"])
            check("confirming twice changes nothing more", booked() == before + change)
        world.reset_appointments(conn, ids)


if __name__ == "__main__":
    try:
        run()
    except HTTPException as e:  # the model service failed: inconclusive, not a wrong answer
        print(f"Could not run: {e.detail}")
        sys.exit(3)
    print(f"\n{len(failures)} check(s) failed")
    sys.exit(1 if failures else 0)