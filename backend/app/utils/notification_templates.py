"""Notification message templates keyed by template_key.

Templates receive a payload dict and return a rendered body string.
No PII (income, credit score, full phone, OTP) may appear in the output.
"""

TEMPLATES: dict[str, dict] = {
    "otp_sent_in_app": {
        "version": 1,
        "render": lambda _p: "An OTP has been sent to your registered phone number.",
    },
    "otp_sent_sms": {
        "version": 1,
        "render": lambda p: f"Your BankPilot OTP is {p['code']}. Valid for 5 minutes. Do not share.",
    },
    "application_submitted_in_app": {
        "version": 1,
        "render": lambda p: (
            f"Your loan application {p['application_code']} has been submitted successfully."
        ),
    },
    "application_submitted_sms": {
        "version": 1,
        "render": lambda p: (
            f"BankPilot: Application {p['application_code']} submitted. "
            "Track it in your dashboard."
        ),
    },
    "application_status_changed_in_app": {
        "version": 1,
        "render": lambda p: (
            f"Your application {p['application_code']} status changed to "
            f"{p['new_status'].replace('_', ' ')}."
        ),
    },
    "application_status_changed_sms": {
        "version": 1,
        "render": lambda p: (
            f"BankPilot: Application {p['application_code']} is now "
            f"{p['new_status'].replace('_', ' ')}."
        ),
    },
    "booking_confirmed_customer": {
        "version": 1,
        "render": lambda p: (
            f"Your appointment with {p['officer_name']} at {p['branch_name']} "
            f"on {p['slot_time']} is confirmed."
        ),
    },
    "booking_confirmed_officer": {
        "version": 1,
        "render": lambda p: (
            f"New appointment: customer for application {p['application_code']} "
            f"on {p['slot_time']}."
        ),
    },
    "booking_cancelled_customer": {
        "version": 1,
        "render": lambda p: (
            f"Your appointment on {p['slot_time']} has been cancelled."
        ),
    },
    "booking_cancelled_officer": {
        "version": 1,
        "render": lambda p: (
            f"Appointment cancelled: application {p['application_code']} "
            f"slot {p['slot_time']}."
        ),
    },
}


def render_template(template_key: str, payload: dict) -> str:
    tpl = TEMPLATES.get(template_key)
    if tpl is None:
        return f"[{template_key}] {payload}"
    return tpl["render"](payload)
