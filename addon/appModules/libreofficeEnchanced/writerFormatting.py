"""Read keyboard formatting changes without waiting for UNO on the NVDA thread."""

from keyboardHandler import KeyboardInputGesture

from .localization import translate as _
from .office import property_value


ALIGNMENTS = {
    "control+e": (3, _("Centered")),
    "control+j": (2, _("Justified")),
    "control+l": (0, _("Aligned left")),
    "control+r": (1, _("Aligned right")),
}

TEXT_FORMATS = {
    "control+b": ("CharWeight", _("bold"), lambda value: value >= 150),
    "control+i": ("CharPosture", _("italics"), lambda value: value in (1, 2, 4, 5)),
    "control+u": ("CharUnderline", _("underline"), lambda value: value == 1),
    "control+d": ("CharUnderline", _("double underline"), lambda value: value == 2),
    "control+shift+p": ("CharEscapement", _("superscript"), lambda value: value > 0),
    "control+shift+b": ("CharEscapement", _("subscript"), lambda value: value < 0),
}

FORMAT_PROPERTIES = {
    **dict.fromkeys(ALIGNMENTS, "ParaAdjust"),
    **{key: details[0] for key, details in TEXT_FORMATS.items()},
    **dict.fromkeys(("control+[", "control+]"), "CharHeight"),
    **{f"control+{number}": "ParaStyleName" for number in range(6)},
}


def writer_format_key(gesture):
    if isinstance(gesture, KeyboardInputGesture):
        return "+".join([*sorted(gesture.modifierNames), gesture.mainKeyName])
    return None


def writer_format_value(cursor, name):
    # XPropertyState reports AMBIGUOUS_VALUE for a selection with mixed formatting.
    if cursor.getPropertyState(name) == 2:
        return None
    return cursor.getPropertyValue(name)


def writer_format_message(document, key, value):
    if value is None:
        return None
    if key in ALIGNMENTS:
        expected, label = ALIGNMENTS[key]
        return label if value == expected else None
    if key in TEXT_FORMATS:
        _property, label, is_enabled = TEXT_FORMATS[key]
        template = _("{formatting} on") if is_enabled(value) else _("{formatting} off")
        return template.format(formatting=label)
    if FORMAT_PROPERTIES[key] == "CharHeight":
        return _("Font size {size} pt").format(size=f"{value:g}")
    styles = document.model.getStyleFamilies().getByName("ParagraphStyles")
    style = styles.getByName(value)
    name = property_value(style, "DisplayName", value)
    return _("Paragraph style {name}").format(name=name)


def read_writer_formatting(office, key, is_current):
    document = office.current()
    if not is_current() or document.kind != "writer" or document.model.isReadonly():
        return None
    cursor = document.controller.getViewCursor()
    value = writer_format_value(cursor, FORMAT_PROPERTIES[key])
    return writer_format_message(document, key, value)
