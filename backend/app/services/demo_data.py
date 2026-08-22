"""
app/services/demo_data.py
=========================
Realistic sample inbox used by DEMO MODE (Rubric #9 — Demo & Communication).

Why this exists:
  Live Gmail OAuth requires the tester to be an approved test user and to click
  through a consent screen — risky during a timed demo. DEMO MODE loads this
  hand-crafted, varied inbox and runs it through the SAME analysis pipeline
  (LLM + fallback) as real mail, so judges can see every feature (triage,
  thread summary, task extraction, draft generation, insights) in one click —
  no Google account required.

The set is intentionally diverse: urgent client escalation, a multi-message
meeting thread, an invoice, a newsletter, a personal note, a support request,
and a deadline-laden project update — to exercise all categories/priorities.
"""
from datetime import datetime, timedelta


def _dt(days_ago: float) -> datetime:
    return datetime.utcnow() - timedelta(days=days_ago)


def get_demo_emails() -> list[dict]:
    return [
        {
            "id": "demo-001",
            "thread_id": "demo-thread-001",
            "sender": "Priya Nair",
            "sender_email": "priya.nair@acmeretail.com",
            "recipient": "you@company.com",
            "subject": "URGENT: Checkout is down for EU customers",
            "snippet": "Payments are failing for all EU customers since 9am...",
            "body": (
                "Hi,\n\n"
                "Our checkout has been failing for ALL EU customers since about 9am today. "
                "Customers see a 500 error after entering card details. This is costing us "
                "roughly $4k/hour in lost orders.\n\n"
                "Can you please investigate immediately and confirm an ETA for a fix by 2pm today? "
                "Our CEO is asking for updates every 30 minutes.\n\n"
                "Thanks,\nPriya\nVP Engineering, Acme Retail"
            ),
            "received_at": _dt(0.1),
            "is_unread": True,
            "labels": "INBOX,UNREAD,IMPORTANT",
            "message_id_header": "<demo-001@acmeretail.com>",
        },
        {
            "id": "demo-002",
            "thread_id": "demo-thread-002",
            "sender": "David Okafor",
            "sender_email": "david@brightlabs.io",
            "recipient": "you@company.com",
            "subject": "Q3 partnership proposal — need your review by Friday",
            "snippet": "Attaching the draft partnership agreement. Two open points...",
            "body": (
                "Hello,\n\n"
                "Thanks for the great call yesterday. I've drafted the Q3 partnership agreement. "
                "Could you review sections 3 and 4 and send me your feedback by Friday, Aug 29? "
                "Also, please confirm whether your legal team needs to sign off before we proceed.\n\n"
                "Two open points to decide:\n"
                "1. Revenue share split (we proposed 60/40).\n"
                "2. Launch date — we'd like to target Sept 15.\n\n"
                "Looking forward to your thoughts.\n\nBest,\nDavid"
            ),
            "received_at": _dt(0.6),
            "is_unread": True,
            "labels": "INBOX,UNREAD",
            "message_id_header": "<demo-002@brightlabs.io>",
        },
        # --- A multi-message THREAD (for the thread-summary feature) ---
        {
            "id": "demo-003a",
            "thread_id": "demo-thread-003",
            "sender": "Sara Lindqvist",
            "sender_email": "sara@company.com",
            "recipient": "team@company.com",
            "subject": "Team offsite planning",
            "snippet": "Let's lock the offsite date. Proposing week of Oct 6...",
            "body": (
                "Hi team,\n\nLet's finalize our Q4 offsite. I'm proposing the week of Oct 6, "
                "either Lisbon or Barcelona. Can everyone reply with:\n"
                "1) Your availability that week\n2) City preference\n\nThanks!\nSara"
            ),
            "received_at": _dt(2.0),
            "is_unread": False,
            "labels": "INBOX",
            "message_id_header": "<demo-003a@company.com>",
        },
        {
            "id": "demo-003b",
            "thread_id": "demo-thread-003",
            "sender": "Marco Rossi",
            "sender_email": "marco@company.com",
            "recipient": "team@company.com",
            "subject": "Re: Team offsite planning",
            "snippet": "Oct 6 works for me. I vote Barcelona...",
            "body": (
                "Oct 6 works for me. I vote Barcelona — cheaper flights and we have the "
                "customer meetup there anyway. I can own the venue booking.\n\nMarco"
            ),
            "received_at": _dt(1.8),
            "is_unread": False,
            "labels": "INBOX",
            "message_id_header": "<demo-003b@company.com>",
        },
        {
            "id": "demo-003c",
            "thread_id": "demo-thread-003",
            "sender": "Sara Lindqvist",
            "sender_email": "sara@company.com",
            "recipient": "team@company.com",
            "subject": "Re: Team offsite planning",
            "snippet": "Great — Barcelona it is. Can you confirm the budget by Monday?",
            "body": (
                "Great — Barcelona it is, week of Oct 6. Marco, thanks for owning the venue. "
                "One thing left: can someone confirm the final budget with Finance by Monday? "
                "We need sign-off before booking flights.\n\nSara"
            ),
            "received_at": _dt(1.6),
            "is_unread": True,
            "labels": "INBOX,UNREAD",
            "message_id_header": "<demo-003c@company.com>",
        },
        {
            "id": "demo-004",
            "thread_id": "demo-thread-004",
            "sender": "Stripe",
            "sender_email": "invoices@stripe.com",
            "recipient": "you@company.com",
            "subject": "Your invoice for August is ready — $2,480.00 due Sep 1",
            "snippet": "Invoice #INV-2048 for $2,480.00 is due on September 1...",
            "body": (
                "Hello,\n\nYour August invoice #INV-2048 for $2,480.00 is now available and is "
                "due on September 1, 2026. Payment method on file ending 4242 will be charged "
                "automatically. No action needed unless you'd like to update your card.\n\n"
                "— The Stripe Team"
            ),
            "received_at": _dt(1.2),
            "is_unread": False,
            "labels": "INBOX",
            "message_id_header": "<demo-004@stripe.com>",
        },
        {
            "id": "demo-005",
            "thread_id": "demo-thread-005",
            "sender": "TechWeekly",
            "sender_email": "digest@techweekly.com",
            "recipient": "you@company.com",
            "subject": "🚀 This week in AI: 12 stories you shouldn't miss",
            "snippet": "The biggest model releases, funding rounds, and tools...",
            "body": (
                "This week's top AI stories:\n- New open model tops the leaderboard\n"
                "- $200M Series B for an agent startup\n- 5 tools to try this weekend\n\n"
                "Read more on our site. To stop receiving these, unsubscribe here."
            ),
            "received_at": _dt(1.5),
            "is_unread": True,
            "labels": "INBOX,UNREAD,CATEGORY_PROMOTIONS",
            "message_id_header": "<demo-005@techweekly.com>",
        },
        {
            "id": "demo-006",
            "thread_id": "demo-thread-006",
            "sender": "Mom",
            "sender_email": "mom@family.net",
            "recipient": "you@company.com",
            "subject": "Dinner Sunday?",
            "snippet": "Are you coming home for dinner this Sunday? Let me know...",
            "body": (
                "Hi sweetheart,\n\nAre you free to come home for dinner this Sunday around 6pm? "
                "Your sister will be here too. Let me know so I can plan the food.\n\nLove,\nMom"
            ),
            "received_at": _dt(0.8),
            "is_unread": False,
            "labels": "INBOX",
            "message_id_header": "<demo-006@family.net>",
        },
        {
            "id": "demo-007",
            "thread_id": "demo-thread-007",
            "sender": "Jordan Blake",
            "sender_email": "jordan.blake@bigcustomer.com",
            "recipient": "you@company.com",
            "subject": "Support ticket #4471 — API returning 429 errors",
            "snippet": "We're hitting rate limits since the last deploy. Can we get...",
            "body": (
                "Hi team,\n\nSince your last deploy we're consistently getting 429 rate-limit "
                "errors on the /reports endpoint, even well under our documented quota. This is "
                "blocking our nightly export job.\n\nCould you please check whether our plan's "
                "rate limit changed, and let us know by tomorrow? Happy to jump on a call.\n\n"
                "Regards,\nJordan Blake\nData Engineering, BigCustomer Inc."
            ),
            "received_at": _dt(0.4),
            "is_unread": True,
            "labels": "INBOX,UNREAD",
            "message_id_header": "<demo-007@bigcustomer.com>",
        },
    ]
