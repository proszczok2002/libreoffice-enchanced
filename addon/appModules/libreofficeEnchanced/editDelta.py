"""Identify one contiguous deletion from before and after text snapshots."""


from typing import Optional


def removed_text(before: str, after: str) -> Optional[str]:
    removed_length = len(before) - len(after)
    if removed_length <= 0:
        return None

    # A repeated prefix can admit more than one deletion position.
    # Use the rightmost compatible one when no caret position is available.
    for start, (old_character, new_character) in enumerate(zip(before, after)):
        if old_character != new_character:
            break
    else:
        start = len(after)

    if not before.endswith(after[start:]):
        return None
    return before[start:start + removed_length]
