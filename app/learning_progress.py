"""Pure course progression rules, independently testable without the base DB."""
def lesson_states(ordered_lessons, completed_ids):
    """Return sequential course states; absent course content never grants credit.

    Already-completed lessons stay reviewable. The first missing or incomplete
    lesson blocks new progress until the sequential course is ready.
    """
    result = {}
    blocked = False
    for lesson_id, has_content in ordered_lessons:
        if not has_content:
            state = "locked"
            blocked = True
        elif lesson_id in completed_ids:
            state = "completed"
        elif not blocked:
            state = "current"
            blocked = True
        else:
            state = "locked"
        result[lesson_id] = state
    return result


def numbered_lesson_states(ordered_lessons, completed_ids, first_order):
    """Check absent slots as well as empty content; preserve review of earned lessons.

    Entries are (global order, lesson id, has content). Absent lessons are not
    returned but block new progress after the gap.
    """
    entries = []
    expected = first_order
    for order, lesson_id, has_content in sorted(ordered_lessons):
        if order > expected:
            entries.append((None, False))
        entries.append((lesson_id, has_content and order >= expected))
        expected = max(expected, order + 1)
    result = lesson_states(entries, completed_ids)
    result.pop(None, None)
    return result
