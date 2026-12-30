"""Hand-written answer key for the 33 sentences in sentences.json.

Each fN(h) decides directly whether the history dict h satisfies sentence N.
Written only from the English, READING_RULES.md and HISTORY_FORMAT.md.
Run this file to compare it with answers worked out by hand for the examples.
"""


# --- trivial helpers ---------------------------------------------------------

def by_id(things, wanted):
    for x in things:
        if x["id"] == wanted:
            return x
    raise KeyError(wanted)


def ids(things):
    return {x["id"] for x in things}


# --- the sentences -----------------------------------------------------------

def f1(h):
    # The server must answer every request within 200 ms after the request.
    for r in h["request"]:
        if not any(a["by"] == "server" and a["of"] == r["id"]
                   and r["t"] <= a["t"] <= r["t"] + 200
                   for a in h["answer"]):
            return False
    return True


def f2(h):
    # The server must not answer any request during any maintenance.
    for a in h["answer"]:
        for m in h["maintenance"]:
            if a["by"] == "server" and m["t"] <= a["t"] <= m["end"]:
                return False
    return True


def f3(h):
    # The server must answer every request outside every maintenance
    # within 200 ms after the request.
    for r in h["request"]:
        if any(m["t"] <= r["t"] <= m["end"] for m in h["maintenance"]):
            continue
        if not any(a["by"] == "server" and a["of"] == r["id"]
                   and r["t"] <= a["t"] <= r["t"] + 200
                   for a in h["answer"]):
            return False
    return True


def f4(h):
    # Every answer must be at least 20 ms after the request of the answer.
    for a in h["answer"]:
        r = by_id(h["request"], a["of"])
        if a["t"] < r["t"] + 20:
            return False
    return True


def f5(h):
    # Every answer must be at most 200 ms after the request of the answer.
    for a in h["answer"]:
        r = by_id(h["request"], a["of"])
        if a["t"] < r["t"] or a["t"] > r["t"] + 200:
            return False
    return True


def f6(h):
    # When a request fails, the sender of the request must retry the request
    # exactly 3 times within 10 s after the failure.
    for f in h["failure"]:
        r = by_id(h["request"], f["of"])
        n = 0
        for y in h["retry"]:
            if (y["by"] == r["sender"] and y["of"] == r["id"]
                    and f["t"] <= y["t"] <= f["t"] + 10000):
                n += 1
        if n != 3:
            return False
    return True


def f7(h):
    # When a request fails, the sender of the request must retry the request
    # at least 1 time within 10 s after the failure.
    for f in h["failure"]:
        r = by_id(h["request"], f["of"])
        if not any(y["by"] == r["sender"] and y["of"] == r["id"]
                   and f["t"] <= y["t"] <= f["t"] + 10000
                   for y in h["retry"]):
            return False
    return True


def f8(h):
    # When a request fails, the server must not answer the request
    # within 200 ms after the failure.
    for f in h["failure"]:
        for a in h["answer"]:
            if (a["by"] == "server" and a["of"] == f["of"]
                    and f["t"] <= a["t"] <= f["t"] + 200):
                return False
    return True


def f9(h):
    # Every 2 retries of the same request must be at least 6 s apart.
    for y in h["retry"]:
        for z in h["retry"]:
            if (y["id"] != z["id"] and y["of"] == z["of"]
                    and abs(y["t"] - z["t"]) < 6000):
                return False
    return True


def f10(h):
    # Every deploy must be approved by an admin.
    admins = ids(h["admin"])
    for d in h["deploy"]:
        if not any(p["of"] == d["id"] and p["by"] in admins
                   for p in h["approval"]):
            return False
    return True


def f11(h):
    # There is an admin X such that X must approve every deploy.
    for x in h["admin"]:
        approved = {p["of"] for p in h["approval"] if p["by"] == x["id"]}
        if all(d["id"] in approved for d in h["deploy"]):
            return True
    return False


def f12(h):
    # Every deploy must be approved by at least 2 admins.
    admins = ids(h["admin"])
    for d in h["deploy"]:
        approvers = {p["by"] for p in h["approval"]
                     if p["of"] == d["id"] and p["by"] in admins}
        if len(approvers) < 2:
            return False
    return True


def f13(h):
    # Every deploy must be approved by every admin.
    for d in h["deploy"]:
        approvers = {p["by"] for p in h["approval"] if p["of"] == d["id"]}
        for x in h["admin"]:
            if x["id"] not in approvers:
                return False
    return True


def f14(h):
    # At least 2 admins must approve a deploy. (not necessarily the same one)
    n = 0
    for x in h["admin"]:
        if any(p["by"] == x["id"] and p["of"] == d["id"]
               for d in h["deploy"] for p in h["approval"]):
            n += 1
    return n >= 2


def f15(h):
    # Exactly 1 admin must approve no deploy.
    n = 0
    for x in h["admin"]:
        if not any(p["by"] == x["id"] for p in h["approval"]):
            n += 1
    return n == 1


def f16(h):
    # At most 1 deploy must be approved by an admin.
    admins = ids(h["admin"])
    n = 0
    for d in h["deploy"]:
        if any(p["of"] == d["id"] and p["by"] in admins
               for p in h["approval"]):
            n += 1
    return n <= 1


def f17(h):
    # Every service has exactly 1 owner.
    owners = ids(h["owner"])
    for s in h["service"]:
        mine = {y for (x, y) in h["has"] if x == s["id"] and y in owners}
        if len(mine) != 1:
            return False
    return True


def f18(h):
    # Every service that has a token has exactly 1 owner.
    owners = ids(h["owner"])
    tokens = ids(h["token"])
    for s in h["service"]:
        things = {y for (x, y) in h["has"] if x == s["id"]}
        if things & tokens and len(things & owners) != 1:
            return False
    return True


def f19(h):
    # Every service has every token.
    for s in h["service"]:
        things = {y for (x, y) in h["has"] if x == s["id"]}
        for k in h["token"]:
            if k["id"] not in things:
                return False
    return True


def f20(h):
    # Every token must be covered by exactly 1 span.
    spans = ids(h["span"])
    for k in h["token"]:
        covering = {x for (x, y) in h["covers"] if y == k["id"] and x in spans}
        if len(covering) != 1:
            return False
    return True


def f21(h):
    # No client may retry any request within 6 s after the request.
    clients = ids(h["client"])
    for r in h["request"]:
        for y in h["retry"]:
            if (y["by"] in clients and y["of"] == r["id"]
                    and r["t"] <= y["t"] <= r["t"] + 6000):
                return False
    return True


def f22(h):
    # No server may answer any request during any maintenance.
    servers = ids(h["server"])
    for a in h["answer"]:
        for m in h["maintenance"]:
            if a["by"] in servers and m["t"] <= a["t"] <= m["end"]:
                return False
    return True


def f23(h):
    # The server must log no request.
    return not any(g["by"] == "server" for g in h["log"])


def f24(h):
    # The server must log every request at most 1 time.
    for r in h["request"]:
        n = sum(1 for g in h["log"]
                if g["by"] == "server" and g["of"] == r["id"])
        if n > 1:
            return False
    return True


def f25(h):
    # The server must log every request exactly 1 time
    # within 200 ms after the request.
    # (logs outside the 200 ms are not counted)
    for r in h["request"]:
        n = sum(1 for g in h["log"]
                if g["by"] == "server" and g["of"] == r["id"]
                and r["t"] <= g["t"] <= r["t"] + 200)
        if n != 1:
            return False
    return True


def f26(h):
    # The server must log every request within 200 ms after the request
    # exactly 1 time.
    # Read as: "log within 200 ms" happens exactly once. See AMBIGUOUS.
    for r in h["request"]:
        in_window = [g for g in h["log"]
                     if g["by"] == "server" and g["of"] == r["id"]
                     and 0 <= g["t"] - r["t"] <= 200]
        if len(in_window) != 1:
            return False
    return True


def f27(h):
    # Every client must retry every request at most 2 times.
    for c in h["client"]:
        for r in h["request"]:
            n = sum(1 for y in h["retry"]
                    if y["by"] == c["id"] and y["of"] == r["id"])
            if n > 2:
                return False
    return True


def f28(h):
    # The server must answer every request within 200 ms after the request
    # during a maintenance.
    for r in h["request"]:
        if not any(a["by"] == "server" and a["of"] == r["id"]
                   and r["t"] <= a["t"] <= r["t"] + 200
                   and m["t"] <= a["t"] <= m["end"]
                   for m in h["maintenance"] for a in h["answer"]):
            return False
    return True


def f29(h):
    # The server must answer at least 2 requests during a maintenance.
    # (the two may be answered in two different maintenances)
    n = 0
    for r in h["request"]:
        if any(a["by"] == "server" and a["of"] == r["id"]
               and m["t"] <= a["t"] <= m["end"]
               for m in h["maintenance"] for a in h["answer"]):
            n += 1
    return n >= 2


def f30(h):
    # The server must log every request that has a token.
    tokens = ids(h["token"])
    logged = {g["of"] for g in h["log"] if g["by"] == "server"}
    for r in h["request"]:
        has_token = any(x == r["id"] and y in tokens for (x, y) in h["has"])
        if has_token and r["id"] not in logged:
            return False
    return True


def f31(h):
    # There is a token X such that the server must log every request
    # that has X.
    logged = {g["of"] for g in h["log"] if g["by"] == "server"}
    for k in h["token"]:
        holders = [r["id"] for r in h["request"]
                   if any(x == r["id"] and y == k["id"] for (x, y) in h["has"])]
        if all(r in logged for r in holders):
            return True
    return False


def f32(h):
    # There is a request X such that the server must not answer X.
    for r in h["request"]:
        if not any(a["by"] == "server" and a["of"] == r["id"]
                   for a in h["answer"]):
            return True
    return False


def f33(h):
    # The server must log a request within 200 ms after the request.
    for r in h["request"]:
        for g in h["log"]:
            if (g["by"] == "server" and g["of"] == r["id"]
                    and r["t"] <= g["t"] <= r["t"] + 200):
                return True
    return False


ORACLE = {
    "1": f1, "2": f2, "3": f3, "4": f4, "5": f5, "6": f6, "7": f7, "8": f8,
    "9": f9, "10": f10, "11": f11, "12": f12, "13": f13, "14": f14, "15": f15,
    "16": f16, "17": f17, "18": f18, "19": f19, "20": f20, "21": f21,
    "22": f22, "23": f23, "24": f24, "25": f25, "26": f26, "27": f27,
    "28": f28, "29": f29, "30": f30, "31": f31, "32": f32, "33": f33,
}


# --- what the rules left open ------------------------------------------------
# "general" entries concern several sentences at once.

AMBIGUOUS = [
    ("2", "'any request during any maintenance': is it the answer or the "
          "request that is during the maintenance? The rule for 'N outside "
          "every maintenance' ties the phrase to the noun, and no rule says "
          "whether 'N during any maintenance' works the same way. Options: "
          "(a) the answer is during, (b) the request itself is during. "
          "Chose (a): most natural, and 'only the verb's own event is timed'."),
    ("22", "Same question as sentence 2; chose the answer being during the "
           "maintenance."),
    ("29", "'at least 2 requests during a maintenance': (a) the answers are "
           "during a maintenance, (b) the requests are. Chose (a), as in 2. "
           "Under (a), left-to-right scope then says the two answers may fall "
           "in two different maintenances; many English readers would expect "
           "one maintenance containing both. Followed the scope rule."),
    ("28", "'within 200 ms after the request during a maintenance': 'during' "
           "may describe (a) the answer or (b) the request just before it. "
           "Chose (a), so one and the same answer must be both within 200 ms "
           "and in some maintenance; the maintenance may differ per request."),
    ("26", "The count comes after the time phrase, and the rules only say a "
           "LATER phrase restricts an EARLIER count. Options: (a) exactly one "
           "log inside the 200 ms, logs outside are ignored (same as 25); "
           "(b) exactly one log in the whole history, and it is inside the "
           "200 ms. Chose (a): 'log within 200 ms' is what happens once. "
           "Low confidence: (b) follows if the later-phrase rule is taken as "
           "the only way to restrict a count."),
    ("25", "Settled by the later-phrase rule (extra logs outside the 200 ms "
           "are fine), but ordinary English also allows 'logged once in all, "
           "and that within 200 ms'. Followed the rule."),
    ("6", "Settled by the same rule: a fourth retry after 10 s, or a retry "
          "before the failure, does no harm. Two failures of one request each "
          "need 3 retries in their own window, and one retry may count for "
          "both."),
    ("14", "Left-to-right scope: each of 2 admins approves some deploy, "
           "possibly different ones. 'The same deploy' is also a common "
           "English reading; not chosen."),
    ("15", "'Exactly 1 admin must approve no deploy' counts admins with no "
           "approval. The rule for 'no N may' says 'no event of that kind at "
           "all', which does not cover 'no' in object position under a count; "
           "read it as 'no deploy approved by that admin'. As a requirement "
           "the sentence could also mean that one admin is forbidden to "
           "approve; judged as plain fact instead."),
    ("16", "'At most 1 deploy must be approved' in ordinary English can mean "
           "'at most 1 deploy needs approval'. By the 'must' rule it is judged "
           "as: at most 1 deploy has an approval by some admin."),
    ("32", "'There is a request X such that the server must not answer X': "
           "judged as 'some request was never answered by the server', per the "
           "'must' rule, with no time limit. False when there is no request."),
    ("33", "'log a request within 200 ms after the request': 'a' has no rule "
           "of its own. Options: (a) at least one request is so logged, "
           "(b) generic: every request, (c) any log that happens is prompt. "
           "Chose (a). False when there is no request or no log."),
    ("11", "With no deploy the sentence is true as soon as an admin exists; "
           "with no admin it is false even if there is no deploy. The rules "
           "give 'every' an empty case but say nothing on 'there is'."),
    ("31", "Same as 11: false when there is no token, and true when some token "
           "belongs to no request at all, even if nothing is logged."),
    ("9", "Retries by anyone count, including two different clients or a "
          "server, because the sentence names no doer. Two retries at the same "
          "moment are two events 0 s apart, so false."),
    ("21", "'any request' includes requests sent by another client, and "
           "retries whose doer is not a client (the format allows a server) "
           "are ignored. A retry recorded before the request is allowed."),
    ("4", "'Every answer' includes answers by other servers or by clients, not "
          "only 'the server'. An answer before its request makes it false."),
    ("5", "As 4 for whose answers count. An answer before its request is false "
          "by the 'at most D after' rule, though 'at most 200 ms after' in "
          "plain arithmetic would allow it."),
    ("10", "No timing is stated, so an approval counts even when recorded "
           "after the deploy, or long before it. Same for 11 to 16."),
    ("general", "'the server' is the thing with id 'server'. If a history has "
                "no such thing the rules don't say what happens; here the "
                "sentence is judged as if that server did nothing."),
    ("general", "'any' has no rule. In 2, 21 and 22 it is under a negative and "
                "read as 'no request / maintenance whatever'."),
    ("general", "Nothing says when a history ends. A window still open at the "
                "last recorded event is treated as complete, so a missing "
                "answer counts as missing."),
]


# --- self-check: answers worked out by hand for example_histories.json -------

HAND = [
    # sentences that are TRUE in each example; all others are false
    {1, 2, 3, 5, 6, 7, 8, 13, 16, 17, 18, 19, 22, 30, 31},
    {2, 4, 7, 8, 14, 16, 17, 18, 19, 20, 21, 22, 27, 32},
    {2, 4, 6, 7, 8, 15, 16, 17, 18, 19, 20, 22, 24, 25, 26, 30, 33},
]

if __name__ == "__main__":
    import json
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "example_histories.json")) as fh:
        histories = json.load(fh)
    with open(os.path.join(here, "sentences.json")) as fh:
        assert set(json.load(fh)) == set(ORACLE)
    assert len(histories) == len(HAND)
    bad = 0
    for i, h in enumerate(histories):
        for n, f in ORACLE.items():
            got = f(h)
            assert isinstance(got, bool)
            if got != (int(n) in HAND[i]):
                bad += 1
                print("history", i, "sentence", n, "code says", got)
    print("mismatches with hand answers:", bad)
