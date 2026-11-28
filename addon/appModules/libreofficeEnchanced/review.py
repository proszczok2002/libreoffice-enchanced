"""TextInfo support for LibreOffice content beyond the visible accessibility tree."""

from bisect import bisect_right
from dataclasses import dataclass, field

import browseMode
import controlTypes
import cursorManager
import textInfos
from textInfos.offsets import Offsets, OffsetsTextInfo


@dataclass
class Element:
    kind: str
    start: int
    end: int
    label: str
    target: str = ""
    level: int = 0


@dataclass
class Block:
    start: int
    end: int
    text: str
    anchor: object
    controls: tuple
    links: list = field(default_factory=list)


class Story:
    def __init__(self):
        self.blocks = []
        self.starts = []
        self.elements = []
        self.tables = {}
        self.length = 0
        self.text = ""

    def add(self, text, anchor=None, controls=()):
        start = self.length
        self.length += len(text) + 1
        block = Block(start, self.length - 1, text, anchor, controls)
        self.starts.append(start)
        self.blocks.append(block)
        return block

    def element(self, kind, block, label=None, target="", level=0, start=0, end=None):
        element = Element(kind, block.start + start, block.start + end if end is not None else block.end, label or block.text, target, level)
        self.elements.append(element)
        if kind == "link":
            block.links.append(element)
        return element

    def finish(self):
        if not self.blocks:
            self.add("")
        self.text = "\n".join(block.text for block in self.blocks) + "\n"
        self.elements.sort(key=lambda element: element.start)

    def block_at(self, offset):
        return self.blocks[max(0, bisect_right(self.starts, offset) - 1)]

    def fields(self, start, end):
        fields = []
        for index in range(max(0, bisect_right(self.starts, start) - 1), len(self.blocks)):
            block = self.blocks[index]
            if block.start >= end:
                break
            left, right = max(start, block.start), min(end, block.end + 1)
            fields.extend(textInfos.FieldCommand("controlStart", value) for value in block.controls)
            for link in block.links:
                if link.end <= left or link.start >= right:
                    continue
                link_start, link_end = max(left, link.start), min(right, link.end)
                if left < link_start:
                    fields.append(self.text[left:link_start])
                value = textInfos.ControlField(role=controlTypes.Role.LINK)
                fields.extend((
                    textInfos.FieldCommand("controlStart", value),
                    self.text[link_start:link_end],
                    textInfos.FieldCommand("controlEnd", value),
                ))
                left = link_end
            if left < right:
                fields.append(self.text[left:right])
            fields.extend(textInfos.FieldCommand("controlEnd", value) for value in reversed(block.controls))
        return fields


class StoryTextInfo(OffsetsTextInfo):
    encoding = "utf_32_le"

    def _getStoryText(self):
        return self.obj.story.text

    def _getStoryLength(self):
        return self.obj.story.length

    def _getCaretOffset(self):
        return self.obj.reviewOffsets[0]

    def _getSelectionOffsets(self):
        return self.obj.reviewOffsets

    def _setCaretOffset(self, offset):
        self.obj.reviewOffsets = (offset, offset)

    def _setSelectionOffsets(self, start, end):
        self.obj.reviewOffsets = (start, end)

    def _getNVDAObjectFromOffset(self, offset):
        return self.obj.rootNVDAObject

    def _getOffsetsFromNVDAObject(self, obj):
        if obj == self.obj.rootNVDAObject:
            return 0, self._getStoryLength()
        raise LookupError("No virtual range for the accessible object")

    def getTextWithFields(self, formatConfig=None):
        return self.obj.story.fields(self._startOffset, self._endOffset)


class StoryItem(browseMode.TextInfoQuickNavItem):
    def __init__(self, kind, document, element):
        super().__init__(kind, document, document.range(element.start, element.end))
        self.element = element

    @property
    def label(self):
        return self.element.label

    def isChild(self, parent):
        return self.element.level > parent.element.level > 0


class StoryBrowseMode(browseMode.BrowseModeDocumentTreeInterceptor):
    def __init__(self, obj):
        self.story = None
        self.reviewOffsets = (0, 0)
        super().__init__(obj)

    def range(self, start, end):
        return StoryTextInfo(self, Offsets(start, end))

    def makeTextInfo(self, position):
        return StoryTextInfo(self, position)

    def _shouldSetFocusToObj(self, obj):
        return False

    def shouldPassThrough(self, obj, reason=None):
        return self.passThrough

    def _set_selection(self, info, reason=controlTypes.OutputReason.CARET):
        cursorManager.CursorManager._set_selection(self, info)

    def _iterNodesByType(self, itemType, direction="next", pos=None):
        if direction not in ("next", "previous"):
            raise NotImplementedError
        level = int(itemType[-1]) if itemType.startswith("heading") and itemType[-1:].isdigit() else 0
        kind = "heading" if level else itemType
        if kind not in {"heading", "link", "table", "list", "listItem", "graphic", "blockQuote", "annotation"}:
            raise NotImplementedError
        backward = direction == "previous"
        elements = reversed(self.story.elements) if backward else self.story.elements
        for element in elements:
            if element.kind != kind or (level and element.level != level):
                continue
            if pos is not None:
                if backward and element.start >= pos._startOffset:
                    continue
                if not backward and element.start <= pos._startOffset:
                    continue
            yield StoryItem(itemType, self, element)

    def _getTableCellAt(self, tableID, startPos, row, column):
        try:
            start, end = self.story.tables[tableID][row, column]
        except KeyError as error:
            raise LookupError from error
        return self.range(start, end)

