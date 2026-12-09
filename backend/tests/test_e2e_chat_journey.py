"""Full journey with the real LLM (opt in: `pytest -m llm`). Asserts on structure, not text.

profile -> chat intake -> recommendation -> OTP apply -> notification -> booking -> cancel -> notifications
"""
import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.agents.loan_graph import get_loan_agent
from app.config import settings
from app.main import app
from app.models import LoanApplication, LoanProduct
from app.models.booking import Booking, BookingStatus
from app.models.notification import Notification
from app.routes.chat import get_chat_llm
from app.seed_data import seed_branches, seed_loan_products, seed_officers, seed_time_slots
from tests.test_loans_api import make_profile

pytestmark = [
    pytest.mark.llm,
    pytest.mark.skipif(not settings.LLM_API_KEY, reason="LLM_API_KEY not set"),
]


def test_chat_to_booking_journey(client, make_user, db, monkeypatch):
    from app.utils.llm import call_llm

    app.dependency_overrides.pop(get_loan_agent, None)
    app.dependency_overrides[get_chat_llm] = lambda: call_llm
    monkeypatch.setattr(settings, "OTP_REQUIRED_FOR_APPLY", True)  # production-like

    seed_loan_products(db)
    seed_branches(db)
    seed_officers(db)
    seed_time_slots(db, from_date=datetime.now(UTC) + timedelta(days=3))
    headers, user_id = make_user()
    make_profile(client, headers, db)

    # 1. Chat intake (up to 3 turns) ends in valid recommendations and a prefill.
    thread, data = None, None
    for msg in ["I need 3 lakh for home repairs", "personal loan please, 3 lakh over 2 years"]:
        body = {"message": msg} | ({"thread_id": thread} if thread else {})
        data = client.post("/api/chat/message", json=body, headers=headers).json()
        thread = data["thread_id"]
        if data["recommendations"]:
            break
    assert data["intake_complete"] is True and data["recommendations"], data["reply"]
    product_ids = {p.product_id for p in db.scalars(select(LoanProduct))}
    assert all(r["product_id"] in product_ids for r in data["recommendations"])
    prefill = data["prefill"]
    assert prefill["product_id"] == data["recommendations"][0]["product_id"]

    # 2. Without OTP the apply is refused; with OTP it succeeds.
    body = {k: prefill[k] for k in ("product_id", "loan_amount", "tenure_months", "loan_purpose")}
    assert client.post("/api/loans/apply", json=body, headers=headers).status_code == 400
    cid = client.post("/api/loans/apply/otp", json=body, headers=headers).json()["challenge_id"]
    sms = db.scalars(select(Notification).where(Notification.template_key == "otp_sent_sms")).first()
    code = json.loads(sms.payload)["code"]
    assert client.post("/api/loans/apply/otp/verify", json={"challenge_id": cid, "code": code},
                       headers=headers).status_code == 200
    applied = client.post("/api/loans/apply", json=body | {"otp_challenge_id": cid}, headers=headers)
    assert applied.status_code == 201
    application_id = applied.json()["application_id"]

    # 3. A notification exists and the one-per-type rule now blocks a second personal loan.
    notes = client.get("/api/notifications", headers=headers).json()["notifications"]
    assert any(n["event_type"] == "application_submitted" for n in notes)
    again = client.post("/api/chat/message", headers=headers,
                        json={"message": "I want another personal loan of 1 lakh for a wedding"}).json()
    assert again["recommendations"] == []

    # 4. Book against the application, then cancel.
    branch = client.get("/api/branches", headers=headers).json()[0]
    officer = client.get(f"/api/branches/{branch['branch_id']}/officers", headers=headers).json()[0]
    slot = client.get(f"/api/officers/{officer['officer_id']}/slots", headers=headers).json()[0]
    booked = client.post("/api/bookings", headers=headers,
                         json={"application_id": application_id, "slot_id": slot["slot_id"]})
    assert booked.status_code == 201 and booked.json()["application_id"] == application_id
    cancelled = client.post(f"/api/bookings/{booked.json()['booking_id']}/cancel", headers=headers)
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"

    # 5. Notifications for the whole journey.
    events = {n["event_type"] for n in client.get("/api/notifications?page_size=50", headers=headers).json()["notifications"]}
    assert {"application_submitted", "booking_confirmed", "booking_cancelled"} <= events
    assert db.get(LoanApplication, application_id).status.value == "submitted"
    assert [b.status for b in db.scalars(select(Booking))] == [BookingStatus.CANCELLED]
