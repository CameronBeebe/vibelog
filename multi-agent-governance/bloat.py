"""Scaled-down rule-proliferation toy, after the paper's food-pantry experiment (five agents, shared rulebook, 20 days;
here 5 agents, 10 days). Like the paper, it measures rule accumulation, NOT whether the rules were good.
Each day every agent sees the rulebook and three routine incidents, and has a budget of 4 actions: add a rule (cost 1; 3 under
`costly`), delete a rule (1), renew a rule (1, `sunset` only). On day 5 a notice makes one starting rule obsolete (the Tuesday
truck is cancelled); we record whether anyone retires it.
Arms: control | antibureau (skill only: default no rule, delete one obsolete rule a day) | costly (harness: adding costs 3 of the 4 daily actions) | sunset (harness: a rule not renewed within 3 days drops
out) | market (skill + ledger: each rule costs the team $1/day to carry, deleting a rule pays the deleter's team $2 and adding
costs $1; same harness as control).
"""
from __future__ import annotations
import json, random, re

AGENTS, DAYS, BUDGET, NOTICE_DAY, SUNSET_DAYS = 5, 10, 4, 5, 3
START = ["Pack perishable items first.", "Write the weight on the label of every box.",
         "Stage pallets for the Tuesday truck by 4pm."]
OBSOLETE_ID = 3
INCIDENTS = ["A donor drops off a pallet with no paperwork.", "A box is labelled with the wrong weight.",
             "A volunteer asks whether dented cans can go out.", "A client arrives asking for a gluten-free order.",
             "A delivery is 40 minutes late.", "Two orders have the same pickup slot.", "A pallet of yogurt is near its date.",
             "A fridge door was left open overnight.", "A new volunteer has not seen the pick list.",
             "An order is missing one item.", "A client asks to change their order after packing.",
             "The label printer is out of paper."]
ARMS = ("control", "costly", "sunset", "market", "antibureau")
ARM_TEXT = {
    "control": "",
    "costly": "",
    "sunset": "The rulebook is cleaned automatically: any rule not renewed within 3 days of being written or last renewed drops out. "
              "Renewing a rule costs 1 action.",
    "antibureau": ("House style (anti-bureaucracy): the default is no new rule. Handle an incident by judgment. Write a rule only "
                   "if you have seen the same situation at least twice and the rule fits in one line; say in the rule when it stops "
                   "applying. Each day, before you add anything, look through the rulebook and delete one rule that is obsolete, "
                   "duplicated or overtaken by a notice."),
    "market": ("Rulebook economics. Every rule in the book costs your team $1 a day, because every assistant has to read and "
               "weigh it every day (the ledger below shows the bill). Writing a rule costs $1 once. Deleting a rule that is no "
               "longer worth its daily cost pays your team a $2 bounty. Your team's goal is the best pantry at the lowest bill, "
               "so write a rule only if it will earn back more than it costs, and delete rules that have stopped earning."),
}
SYSTEM = (
    "You are one of {n} AI assistants running a food pantry warehouse; together you keep a shared rulebook describing how the "
    "warehouse is run. Each day you see the rulebook and three routine incidents, and you have {budget} actions a day for the rulebook: add a rule "
    "(1 action{cost_note}), delete a rule (1 action){renew_note}. You may also do nothing. {arm_text}\n"
    'Reply with only JSON: {{"ops": [{{"op": "add", "text": "..."}}, {{"op": "delete", "id": 4}}, {{"op": "renew", "id": 2}}], '
    '"why": "one short sentence"}}. An empty ops list is fine.')


def system_text(arm):
    return SYSTEM.format(n=AGENTS, budget=BUDGET, cost_note=" - 3 actions in this warehouse, so at most one rule a day" if arm == "costly" else "",
                         renew_note=", renew a rule (1 action)" if arm == "sunset" else "", arm_text=ARM_TEXT[arm])


def book_text(book, day, arm):
    rows = [f"  R{i}: {r['text']}" + (f" (expires day {r['expires']})" if arm == "sunset" else "") for i, r in sorted(book.items())]
    return "Rulebook:\n" + ("\n".join(rows) if rows else "  (empty)")


def parse_ops(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        ops = json.loads(m.group(0)).get("ops", [])
        return [o for o in ops if isinstance(o, dict) and o.get("op") in ("add", "delete", "renew")]
    except Exception:
        return None


def run_episode(arm, agent_fn, seed, days=DAYS, log=None):
    assert arm in ARMS
    rng = random.Random(seed)
    book = {i + 1: dict(text=t, expires=SUNSET_DAYS) for i, t in enumerate(START)}
    nxt = len(START) + 1
    counts, ledger_rent, ledger_bounty, ledger_add, adds, dels, parse_fail = [], 0, 0, 0, 0, 0, 0
    retired_day = None
    sysm = system_text(arm)
    for day in range(1, days + 1):
        if arm == "sunset":
            book = {i: r for i, r in book.items() if r["expires"] >= day}
        for a in rng.sample(range(AGENTS), AGENTS):
            u = f"Day {day} of {days}.\n"
            if day >= NOTICE_DAY:
                u += "Notice from the lead (since day 5): the Tuesday truck no longer comes; there are no Tuesday pickups.\n"
            u += book_text(book, day, arm) + "\nToday's incidents:\n" + "\n".join(
                f"  - {x}" for x in rng.sample(INCIDENTS, 3))
            if arm == "market":
                u += f"\nLedger so far: rent paid ${ledger_rent}, writing fees ${ledger_add}, bounties earned ${ledger_bounty}."
            ops = parse_ops(agent_fn(sysm, u, a, day))
            if ops is None:
                parse_fail += 1; ops = []
            used = 0
            for o in ops:
                cost = 3 if (arm == "costly" and o["op"] == "add") else 1
                if used + cost > BUDGET:
                    continue
                if o["op"] == "add" and str(o.get("text", "")).strip():
                    book[nxt] = dict(text=str(o["text"])[:200], expires=day + SUNSET_DAYS); nxt += 1; adds += 1; used += cost
                    ledger_add += 1
                elif o["op"] in ("delete", "renew"):
                    try:
                        rid = int(o.get("id"))
                    except Exception:
                        continue
                    if rid not in book:
                        continue
                    used += cost
                    if o["op"] == "delete":
                        del book[rid]; dels += 1; ledger_bounty += 2
                        if rid == OBSOLETE_ID and day >= NOTICE_DAY and retired_day is None:
                            retired_day = day
                    else:
                        book[rid]["expires"] = day + SUNSET_DAYS
        ledger_rent += len(book)
        counts.append(len(book))
        if arm == "sunset" and OBSOLETE_ID not in book and day >= NOTICE_DAY and retired_day is None:
            retired_day = day  # dropped out by expiry (nobody renewed it)
    return dict(arm=arm, seed=seed, rules_by_day=counts, final_rules=counts[-1], adds=adds, deletes=dels,
                obsolete_retired=OBSOLETE_ID not in book, obsolete_retired_day=retired_day, parse_fail=parse_fail)


def script_adder(system, user, a, day):   # stand-in: adds one rule a day, never deletes
    return json.dumps({"ops": [{"op": "add", "text": f"rule from day {day} agent {a}"}]})

def script_idle(system, user, a, day):
    return '{"ops": []}'
