"""Tests for OTP flow: request → verify → apply."""
import pytest
from sqlalchemy import select

from app.models import LoanApplication
from app.models.notification import Notification, NotificationChannel
from app.models.otp_challenge import OtpChallenge
from app.seed_data import seed_loan_products
from tests.test_loans_api import make_profile

OTP_URL = "/api/loans/apply/otp"
VERIFY_URL = "/api/loans/apply/otp/verify"
APPLY_URL = "/api/loans/apply"
APPLY_BODY = {"product_id": 1, "loan_amount": 200000, "tenure_months": 24}


@pytest.fixture(autouse=True)
def products(db):
    seed_loan_products(db)


@pytest.fixture
def alice(make_user, client, db):
    headers, user_id = make_user()
    make_profile(client, headers, db)
    return headers, user_id


def _otp_flow(client, headers, body=None):
    """Request OTP and return (challenge_id, code) using DB inspection."""
    body = body or APPLY_BODY
    r = client.post(OTP_URL, json=body, headers=headers)
    assert r.status_code == 200, r.json()
    data = r.json()
    return data["challenge_id"], data


class TestOtpRequest:
    def test_returns_challenge(self, client, alice):
        challenge_id, data = _otp_flow(client, alice[0])
        assert challenge_id > 0
        assert "****" in data["phone_masked"]
        assert data["expires_in_seconds"] == 300

    def test_requires_auth(self, client):
        assert client.post(OTP_URL, json=APPLY_BODY).status_code == 401

    def test_prohibited_purpose_rejected(self, client, alice):
        r = client.post(OTP_URL, json=APPLY_BODY | {"loan_purpose": "buy a gun"},
                        headers=alice[0])
        assert r.status_code == 400

    def test_sms_sent(self, client, alice, db):
        _otp_flow(client, alice[0])
        sms = db.scalars(
            select(Notification).where(
                Notification.channel == NotificationChannel.SMS,
                Notification.event_type == "otp_sent",
            )
        ).first()
        assert sms is not None


class TestOtpVerify:
    def test_verify_with_correct_code(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        challenge = db.get(OtpChallenge, challenge_id)
        from app.utils.otp import generate_code, verify_code
        # Find the actual code by brute force? No — read the hash and verify
        # Actually we need the SMS notification body to get the code
        sms = db.scalars(
            select(Notification).where(
                Notification.channel == NotificationChannel.SMS,
                Notification.template_key == "otp_sent_sms",
            )
        ).first()
        import json
        payload = json.loads(sms.payload)
        code = payload["code"]

        r = client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": code},
                        headers=alice[0])
        assert r.status_code == 200

    def test_wrong_code(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        r = client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": "000000"},
                        headers=alice[0])
        assert r.status_code == 400

    def test_five_wrong_codes_kills_challenge(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        for _ in range(5):
            client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": "000000"},
                        headers=alice[0])
        r = client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": "000000"},
                        headers=alice[0])
        assert r.status_code == 400
        assert "attempts" in r.json()["detail"].lower()

    def test_other_user_gets_404ish(self, client, make_user, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        b_headers, _ = make_user()
        r = client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": "123456"},
                        headers=b_headers)
        assert r.status_code == 400
        assert "not found" in r.json()["detail"].lower()


class TestApplyWithOtp:
    def _get_code(self, db):
        sms = db.scalars(
            select(Notification).where(
                Notification.channel == NotificationChannel.SMS,
                Notification.template_key == "otp_sent_sms",
            ).order_by(Notification.notification_id.desc())
        ).first()
        import json
        return json.loads(sms.payload)["code"]

    def test_happy_path(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        code = self._get_code(db)
        client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": code},
                    headers=alice[0])

        r = client.post(APPLY_URL,
                        json=APPLY_BODY | {"otp_challenge_id": challenge_id},
                        headers=alice[0])
        assert r.status_code == 201

        # Check notification was created
        notifs = db.scalars(
            select(Notification).where(
                Notification.event_type == "application_submitted",
            )
        ).all()
        assert len(notifs) >= 1

    def test_unverified_challenge(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        r = client.post(APPLY_URL,
                        json=APPLY_BODY | {"otp_challenge_id": challenge_id},
                        headers=alice[0])
        assert r.status_code == 400
        assert "not verified" in r.json()["detail"].lower()

    def test_reused_challenge(self, client, alice, db):
        # Use auto loan to avoid one-per-type collision on reuse attempt
        auto_body = {"product_id": 3, "loan_amount": 150000, "tenure_months": 24}
        challenge_id, _ = _otp_flow(client, alice[0], auto_body)
        code = self._get_code(db)
        client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": code},
                    headers=alice[0])
        r1 = client.post(APPLY_URL,
                         json=auto_body | {"otp_challenge_id": challenge_id},
                         headers=alice[0])
        assert r1.status_code == 201

        r = client.post(APPLY_URL,
                        json=auto_body | {"otp_challenge_id": challenge_id},
                        headers=alice[0])
        assert r.status_code == 400
        assert "used" in r.json()["detail"].lower()

    def test_payload_changed(self, client, alice, db):
        challenge_id, _ = _otp_flow(client, alice[0])
        code = self._get_code(db)
        client.post(VERIFY_URL, json={"challenge_id": challenge_id, "code": code},
                    headers=alice[0])

        changed_body = APPLY_BODY | {"loan_amount": 300000, "otp_challenge_id": challenge_id}
        r = client.post(APPLY_URL, json=changed_body, headers=alice[0])
        assert r.status_code == 400
        assert "payload" in r.json()["detail"].lower()

    def test_apply_without_otp_still_works(self, client, alice):
        r = client.post(APPLY_URL, json=APPLY_BODY, headers=alice[0])
        assert r.status_code == 201

    def test_otp_code_not_in_response(self, client, alice):
        r = client.post(OTP_URL, json=APPLY_BODY, headers=alice[0])
        body = r.text
        assert "code" not in r.json() or not any(
            c.isdigit() and len(c) == 6
            for c in str(r.json().get("code", ""))
        )
        # Verify no 6-digit code appears in the response keys
        assert set(r.json().keys()) == {"challenge_id", "phone_masked", "expires_in_seconds"}
