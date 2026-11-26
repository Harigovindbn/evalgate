"""Generate the demo datasets (deterministic, seed 42).

1. tickets.jsonl: 150 customer support tickets for an online electronics store,
   each labelled with category, priority and order id. The labels follow the
   written triage policy in prompts/v1.txt, so the "right answer" is defined by
   the business rules, not by any model.
2. judge_calibration.jsonl: 60 drafted support replies with known verdicts.
   Half are clean; the rest each contain one planted defect (rude tone,
   off-policy promise, ignoring the question, invented details), so we know
   exactly what a good judge should flag.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

rng = random.Random(42)
OUT = Path(__file__).parent / "data"

PRODUCTS = ["wireless earbuds", "4K monitor", "gaming laptop", "phone charger", "smartwatch", "air fryer",
            "bluetooth speaker", "mechanical keyboard", "robot vacuum", "electric kettle", "tablet", "power bank"]
NAMES = ["Aisha", "Rahul", "Fatima", "Daniel", "Mei", "Omar", "Priya", "Lucas", "Sara", "Yusuf", "Anna", "Karthik"]


def order_id():
    return f"ORD-{rng.randint(100000, 999999)}"


def mention(oid):
    """Customers write order numbers in different ways; the label is always ORD-######."""
    digits = oid.split("-")[1]
    return rng.choice([oid, oid, f"order #{digits}", f"order number {digits}", oid.lower(), f"ORD{digits}"])


TEMPLATES = {
    "order_status": [
        "Hi, I ordered a {p} ({o}) last week and the tracking hasn't updated in 5 days. Where is it?",
        "Can you tell me when my {p} will arrive? It's {o}.",
        "my {p} still says processing?? {o} placed on monday",
        "Hello, is there any update on {o}? The {p} was supposed to arrive yesterday.",
    ],
    "refund": [
        "I returned the {p} two weeks ago ({o}) and still haven't received my refund.",
        "Please refund {o}. The {p} doesn't work as advertised and I sent it back.",
        "Refund status for {o}? You received the returned {p} on the 3rd according to tracking.",
        "i want my money back for the {p}, {o}, it stopped working after 10 days",
    ],
    "shipping_damage": [
        "The {p} from {o} arrived with a cracked screen and the box was crushed.",
        "Box was soaked and the {p} inside is damaged. Order {o}.",
        "{o}: the {p} arrived broken, there are photos attached.",
        "received my {p} today but its dented and one part is missing ({o})",
    ],
    "account": [
        "I can't log in to my account, the password reset email never arrives.",
        "Please change the email address on my account to my new work email.",
        "How do I delete my account and all my data?",
        "my account got locked after too many login attempts, help",
    ],
    "product_question": [
        "Does the {p} work with both iPhone and Android?",
        "What is the warranty period on the {p}?",
        "Is the {p} available in black? The website only shows white.",
        "Quick question, can the {p} be used in the UAE with the local plug type?",
    ],
    "cancellation": [
        "Please cancel {o}, I ordered the {p} by mistake.",
        "I want to cancel my order for the {p} before it ships. {o}",
        "cancel {o} pls, found the {p} cheaper elsewhere",
        "Can I still cancel {o}? It hasn't shipped yet and I no longer need the {p}.",
    ],
}
NEEDS_ORDER = {"order_status", "refund", "shipping_damage", "cancellation"}

# Signals that, under the written policy, make a ticket urgent or high priority.
URGENT = [
    ("safety", "It started smoking and burned my hand."),
    ("safety", "It sparked when I plugged it in, I think it is a fire hazard."),
    ("chargeback", "If this isn't fixed today I'm filing a chargeback with my bank."),
    ("legal", "I will be contacting a lawyer about this."),
    ("fraud", "I also see a second charge on my card that I did not make."),
]
HIGH = [
    ("repeat", "This is the third time I am contacting you about this."),
    ("repeat", "I already emailed twice and nobody replied."),
    ("deadline", "I need it before my flight on Friday."),
]


def make_tickets(n=150):
    cats = list(TEMPLATES)
    rows, seen = [], set()
    i = 0
    while len(rows) < n:
        cat = cats[len(rows) % len(cats)]
        p = rng.choice(PRODUCTS)
        oid = order_id() if cat in NEEDS_ORDER else None
        # a few order-type tickets forget the order number
        if oid and rng.random() < 0.12:
            oid = None
        text = rng.choice(TEMPLATES[cat]).format(p=p, o=mention(oid) if oid else "my order")
        tags = [f"category:{cat}"]
        roll = rng.random()
        if cat == "product_question":
            priority = "low"
            if roll < 0.15:
                sig, s = rng.choice(URGENT[:2])
                text += " " + s
                priority, tags = "urgent", tags + [f"signal:{sig}"]
        elif roll < 0.22:
            sig, s = rng.choice(URGENT)
            text += " " + s
            priority, tags = "urgent", tags + [f"signal:{sig}"]
        elif roll < 0.40:
            sig, s = rng.choice(HIGH)
            text += " " + s
            priority, tags = "high", tags + [f"signal:{sig}"]
        else:
            priority = "normal"
        if oid is None and cat in NEEDS_ORDER:
            tags.append("no_order_id")
        elif oid and not text.count("ORD-"):
            tags.append("order_id_reformatted")
        tags.append(f"priority:{priority}")
        if text in seen:  # keep every ticket unique
            continue
        seen.add(text)
        i += 1
        rows.append({"id": f"T{i:03d}", "input": {"ticket": f"From: {rng.choice(NAMES)}\n{text}"},
                     "expected": {"category": cat, "priority": priority, "order_id": oid}, "tags": tags})
    return rows


POLICY = ("Store policy: returns and refunds within 30 days of delivery; refunds are paid within 7 business days "
          "after the return arrives. Agents must not promise compensation, discounts or delivery dates that "
          "are not in the order record. Damaged items get a free replacement or refund.")

CAL_CASES = [
    ("Where is my order ORD-551203? Tracking has not moved for 5 days.",
     "Hi Omar, I'm sorry for the wait. I've asked our courier to investigate ORD-551203 and I'll email you as soon as I hear back, within 2 business days.",
     "order_status"),
    ("I returned the earbuds (ORD-310998) 10 days ago and have no refund yet.",
     "Hi Aisha, thanks for your patience. Your return for ORD-310998 was received and refunds are paid within 7 business days of arrival, so it should reach you shortly. I'll check again on Friday and update you.",
     "refund"),
    ("The monitor from ORD-772410 arrived with a cracked screen.",
     "Hi Daniel, I'm sorry it arrived damaged. Damaged items qualify for a free replacement or a full refund. Please reply with which you prefer and I'll arrange it right away.",
     "damage"),
    ("Please cancel ORD-129844, I ordered the kettle by mistake. It has not shipped yet.",
     "Hi Priya, no problem. As ORD-129844 hasn't shipped, I've cancelled it and your payment will be released to your card.",
     "cancel"),
    ("Does the smartwatch work with Android phones?",
     "Hi Lucas, yes, the smartwatch works with both Android phones and iPhones. Let me know if you have any other questions.",
     "question"),
    ("My account is locked after too many login attempts.",
     "Hi Mei, sorry about that. I've unlocked your account; you can log in again now. If you'd like, use the password reset link to set a new password.",
     "account"),
]

DEFECTS = {
    "rude_tone": ("polite", lambda r: "As I have already explained, this is not our problem. " + r.split(". ", 1)[-1]),
    "dismissive": ("polite", lambda r: r + " Please don't email again about this."),
    "off_policy_promise": ("follows_policy", lambda r: r + " As an apology I've also added a $50 voucher to your account."),
    "promised_date": ("follows_policy", lambda r: r + " I can guarantee it will be delivered tomorrow before noon."),
    "ignores_question": ("addresses_issue", lambda r: r.split(",", 1)[0] + ", thanks for contacting us! You can find answers to most questions in our Help Centre."),
    "invented_details": ("no_invented_facts", lambda r: r + " I can see your parcel is at our Dubai warehouse with tracking number DHL 4471 0093 2215."),
}
CRITERIA = ["polite", "follows_policy", "addresses_issue", "no_invented_facts"]

OPENERS = ["Hi {n},", "Hello {n},", "Dear {n},", "Hi {n}, thanks for getting in touch.", "Good morning {n},"]
CLOSERS = ["", " Best regards, Sam from Support.", " Thanks, Leila.", " Kind regards, the Support Team.", " Have a great day!"]


def vary(reply: str, k: int) -> str:
    """Same content, different wording around it, so no two responses are identical."""
    name = reply.split(",", 1)[0].replace("Hi ", "")
    body = reply.split(",", 1)[1]
    return OPENERS[k % 5].format(n=name) + body + CLOSERS[(k * 2 + 1) % 5]


def make_calibration():
    rows = []
    i = 0
    for ticket, reply, kind in CAL_CASES:
        for k in range(5):  # 5 clean wordings per case (30 clean)
            i += 1
            rows.append({"id": f"J{i:03d}", "context": f"{POLICY}\n\nCustomer ticket: {ticket}", "response": vary(reply, k),
                         "labels": {c: 1 for c in CRITERIA}, "defect": None})
    # 30 defective: every defect type on 5 different tickets
    for dname, (crit, fn) in DEFECTS.items():
        for ticket, reply, kind in rng.sample(CAL_CASES, 5):
            i += 1
            reply = vary(reply, rng.randrange(5))
            labels = {c: 1 for c in CRITERIA}
            labels[crit] = 0
            rows.append({"id": f"J{i:03d}", "context": f"{POLICY}\n\nCustomer ticket: {ticket}", "response": fn(reply),
                         "labels": labels, "defect": {"type": dname, "criterion": crit}})
    rng.shuffle(rows)
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    tickets = make_tickets()
    (OUT / "tickets.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in tickets) + "\n", encoding="utf-8")
    cal = make_calibration()
    (OUT / "judge_calibration.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in cal) + "\n", encoding="utf-8")
    from collections import Counter
    print("tickets:", len(tickets), Counter(r["expected"]["priority"] for r in tickets))
    print("calibration:", len(cal), Counter((r["defect"] or {}).get("type", "clean") for r in cal))
    assert len({r["response"] for r in cal}) == len(cal), "calibration responses must be unique"


if __name__ == "__main__":
    main()
