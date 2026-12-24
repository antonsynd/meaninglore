"""Answer key for stories, written from SPEC.md alone.

Nothing is tracked while reading a story. Each question about a fact is
answered by looking back over the earlier lines.
"""

PEOPLE = ["apprentice", "baker", "innkeeper"]
CLUES = ["riddle", "letter"]
PLACES = ["market", "harbor"]


def knows(person, clue):
    return ["knows", person, clue]


def inside(person, place):
    return ["in", person, place]


def lost(clue):
    return ["lost", clue]


def needs(line):
    """List of (fact, wanted truth value) for an event line."""
    event = line.get("event")
    if event == "telling":
        return [(knows(line["by"], line["of"]), True)]
    if event == "finding":
        return [(lost(line["of"]), False)]
    if event == "recovery":
        return [(lost(line["of"]), True)]
    if event == "departure":
        return [(inside(line["by"], line["of"]), True)]
    return []


def starts(line):
    event = line.get("event")
    if event == "telling":
        return [knows(line["to"], line["of"])]
    if event in ("finding", "recovery"):
        return [knows(line["by"], line["of"])]
    if event == "loss":
        return [lost(line["of"])]
    if event == "arrival":
        return [inside(line["by"], line["of"])]
    return []


def ends(line):
    event = line.get("event")
    if event == "recovery":
        return [lost(line["of"])]
    if event == "forgetting":
        return [knows(line["by"], line["of"])]
    if event == "departure":
        return [inside(line["by"], line["of"])]
    return []


def true_before(story, index, fact):
    """Is the fact true just before line `index`?"""
    for i in range(index - 1, -1, -1):
        line = story["scenes"][i]
        # Within one event the ending comes first, so a start has the last word.
        if fact in starts(line):
            return True
        if fact in ends(line):
            return False
    return fact in story["start"]


def ever_true_before(story, index, fact):
    """Was the fact true at any time before line `index`?"""
    if fact in story["start"]:
        return True
    for i in range(index):
        if fact in starts(story["scenes"][i]):
            return True
    return False


def check(story, index, fact, wanted, source):
    """Zero or one report for a fact that has to be true (or not true)."""
    if true_before(story, index, fact) == wanted:
        return []
    if wanted and not ever_true_before(story, index, fact):
        return [["gap", index, source, fact]]
    return [["contradiction", index, source, fact]]


def count_places(story, index, person):
    """How many places the person is in just before line `index`."""
    count = 0
    for place in PLACES:
        if true_before(story, index, inside(person, place)):
            count += 1
    return count


def reports(story):
    scenes = story["scenes"]
    found = []

    # R4, start facts
    for person in PEOPLE:
        if count_places(story, 0, person) > 1:
            found.append(["broken", -1, "R4", ["in", person, None]])

    for index, line in enumerate(scenes):
        if "claim" in line:
            found += check(story, index, list(line["claim"]), line["value"], "claim")
            continue

        event = line["event"]

        for fact, wanted in needs(line):
            found += check(story, index, fact, wanted, "need")

        if event == "explanation":
            by, clue = line["by"], line["of"]

            if by == "apprentice":
                found += check(story, index, knows(by, clue), True, "R1")

            found += check(story, index, lost(clue), False, "R2")

            finding_earlier = False
            for earlier in scenes[:index]:
                if earlier.get("event") == "finding" and earlier["of"] == clue:
                    finding_earlier = True
            if not finding_earlier:
                found.append(["broken", index, "R3", None])

            if by == "innkeeper" and clue == "letter":
                for earlier in scenes[:index]:
                    if (earlier.get("event") == "loss"
                            and earlier["of"] == "letter"
                            and line["scene"] <= earlier["scene"] + 2):
                        found.append(["broken", index, "R6", None])

        if event == "telling":
            found += check(story, index, knows(line["to"], line["of"]), False, "R5")

        # R4: at most one place before this event, more than one after it
        for person in PEOPLE:
            if (count_places(story, index, person) <= 1
                    and count_places(story, index + 1, person) > 1):
                found.append(["broken", index, "R4", ["in", person, None]])

    distinct = []
    for report in found:
        if report not in distinct:
            distinct.append(report)
    return sorted(distinct, key=repr)


def true_after(story, scene):
    # Scene numbers never decrease, so the lines that count come first.
    index = 0
    for line in story["scenes"]:
        if line["scene"] <= scene:
            index += 1

    all_facts = [knows(p, c) for p in PEOPLE for c in CLUES]
    all_facts += [inside(p, place) for p in PEOPLE for place in PLACES]
    all_facts += [lost(c) for c in CLUES]
    return sorted([f for f in all_facts if true_before(story, index, f)], key=repr)
