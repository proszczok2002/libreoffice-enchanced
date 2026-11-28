"""Read Impress slides, presenter notes, and Draw pages."""

from html import escape

import ui

from .elements import Entry, show_elements
from .localization import translate as _
from .office import OFFICE_ERRORS, indexed, property_value


def slide_show(document):
    if document.kind == "impress":
        presentation = document.model.getPresentation()
        if presentation.isRunning():
            return presentation.getController()
    return None


def shape_text(shape):
    try:
        return shape.getString().strip()
    except OFFICE_ERRORS:
        return ""


def shape_label(shape):
    return (
        property_value(shape, "Title", "")
        or property_value(shape, "Name", "")
        or shape_text(shape)
        or _("Shape")
    )


def shapes_in(container):
    for shape in indexed(container):
        if shape.getShapeType() == "com.sun.star.drawing.GroupShape":
            yield from shapes_in(shape)
        else:
            yield shape


def table_cells(model):
    columns = model.getColumns().getCount()
    for row in range(model.getRows().getCount()):
        yield [model.getCellByPosition(col, row).getString() for col in range(columns)]


def page_html(page):
    sections = []
    for shape in shapes_in(page):
        label = shape_label(shape).strip()
        content = shape_text(shape)
        description = property_value(shape, "Description", "") or ""
        if shape.getShapeType() == "com.sun.star.drawing.TableShape":
            rows = table_cells(property_value(shape, "Model"))
            html_rows = "".join("<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>" for row in rows)
            sections.append(f"<table><caption>{escape(label)}</caption>{html_rows}</table>")
        else:
            if label and label != content:
                sections.append(f"<h3>{escape(label)}</h3>")
            sections.extend(f"<p>{escape(line)}</p>" for line in content.splitlines() if line)
            if description and description != content and description != label:
                sections.append(f"<p>{escape(description)}</p>")
    return "".join(sections)


def read_pages(document):
    pages = list(indexed(document.model.getDrawPages()))
    if not pages:
        ui.message(_("There are no pages to read."))
        return
    title = _("Presentation") if document.kind == "impress" else _("Drawing")
    headings = [page.getName() or str(index) for index, page in enumerate(pages, 1)]
    lines = [f"<h1>{escape(title)}</h1>"]
    if len(pages) > 1:
        lines.append("<ul>" + "".join(f'<li><a href="#page-{i}">{escape(name)}</a></li>' for i, name in enumerate(headings, 1)) + "</ul>")
    for i, (page, name) in enumerate(zip(pages, headings), 1):
        lines.extend((f'<h2 id="page-{i}">{escape(name)}</h2>', page_html(page)))
    ui.browseableMessage("".join(lines), title=title, isHtml=True)


def page_elements(document):
    controller = document.controller
    show = slide_show(document)

    def pages():
        if show:
            for index in range(show.getSlideCount()):
                page = show.getSlideByIndex(index)
                yield Entry(page.getName(), lambda index=index: show.gotoSlideIndex(index))
        else:
            for page in indexed(document.model.getDrawPages()):
                yield Entry(page.getName(), lambda page=page: controller.setCurrentPage(page))

    providers = {_("S&lides") if document.kind == "impress" else _("&Pages"): pages}
    if not show:
        def objects():
            for shape in shapes_in(controller.getCurrentPage()):
                yield Entry(shape_label(shape), lambda shape=shape: controller.select(shape))
        providers[_("&Objects")] = objects
    show_elements(_("LibreOffice Elements List"), providers)


class SlideSpeech:
    def __init__(self):
        self.notes = False
        self.last_slide = None

    def read(self, document, force=False):
        show = slide_show(document)
        if not show:
            self.last_slide = None
            self.notes = False
            return
        page = show.getCurrentSlide()
        index = show.getCurrentSlideIndex()
        identity = document.model.getURL(), index, self.notes
        if not force and identity == self.last_slide:
            return
        self.last_slide = identity
        if self.notes:
            placeholders = {"PageShape", "HeaderShape", "FooterShape", "DateTimeShape", "SlideNumberShape"}
            notes = (
                shape_text(shape)
                for shape in shapes_in(page.getNotesPage())
                if shape.getShapeType().rsplit(".", 1)[-1] not in placeholders
            )
            ui.message(" ".join(filter(None, notes)) or _("No speaker notes."))
        else:
            content = []
            for shape in shapes_in(page):
                text = shape_text(shape)
                if text:
                    content.append(text)
                elif shape.getShapeType() == "com.sun.star.drawing.TableShape":
                    content.extend(", ".join(row) for row in table_cells(property_value(shape, "Model")))
                elif description := property_value(shape, "Description", ""):
                    content.append(description)
            label = _("Slide {number}, {name}").format(number=index + 1, name=page.getName())
            ui.message("\n".join([label, *content]))

    def toggle(self, document):
        self.notes = not self.notes
        ui.message(_("Speaker notes") if self.notes else _("Slide content"))
        self.read(document, force=True)

