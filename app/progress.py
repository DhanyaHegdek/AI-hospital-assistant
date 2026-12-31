"""Short status messages while a question is being answered. No answer text passes through here."""
from contextvars import ContextVar

listener = ContextVar("progress_listener", default=None)

STEPS = {
    "find_doctors": "Looking for doctors",
    "get_doctor_profile": "Reading the doctor's profile",
    "check_slots": "Checking free slots",
    "get_bed_availability": "Checking beds",
    "get_doctor_schedule": "Checking the doctor's schedule",
    "list_my_patients": "Loading your patients",
    "get_prescriptions": "Loading prescriptions",
    "list_my_appointments": "Loading your appointments",
    "book_appointment": "Preparing the booking",
    "cancel_appointment": "Preparing the cancellation",
}


def report(text):
    send = listener.get()
    if send:
        send(text)