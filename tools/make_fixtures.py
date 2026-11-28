"""Create small ODF documents for local NVDA checks."""

from argparse import ArgumentParser
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


NS = """
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
 xmlns:xlink="http://www.w3.org/1999/xlink"
 xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
 xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0"
 xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
 xmlns:of="urn:oasis:names:tc:opendocument:xmlns:of:1.2"
"""


def write_odf(directory, filename, kind, body, styles=""):
    mimetype = f"application/vnd.oasis.opendocument.{kind}"
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content {NS} office:version="1.3">
  <office:automatic-styles>{styles}</office:automatic-styles>
  <office:body>{body}</office:body>
</office:document-content>'''
    manifest = f'''<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">
  <manifest:file-entry manifest:full-path="/" manifest:media-type="{mimetype}" manifest:version="1.3"/>
  <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>'''
    with ZipFile(directory / filename, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", mimetype, compress_type=ZIP_STORED)
        archive.writestr("content.xml", content)
        archive.writestr("META-INF/manifest.xml", manifest)


def make_writer(directory):
    styles = '''<style:style style:name="NextPage" style:family="paragraph">
      <style:paragraph-properties fo:break-before="page"/>
    </style:style>'''
    body = '''<office:text>
<text:p>Start dokumentu. <text:a xlink:type="simple" xlink:href="#spis">Do spisu treści</text:a>.</text:p>
<text:table-of-content text:name="Spis treści" text:protected="false">
<text:table-of-content-source text:outline-level="2">
<text:index-title-template>Spis treści</text:index-title-template>
<text:table-of-content-entry-template text:outline-level="1" text:style-name="Contents_20_1">
<text:index-entry-link-start/><text:index-entry-text/><text:index-entry-link-end/>
</text:table-of-content-entry-template>
<text:table-of-content-entry-template text:outline-level="2" text:style-name="Contents_20_2">
<text:index-entry-link-start/><text:index-entry-text/><text:index-entry-link-end/>
</text:table-of-content-entry-template>
</text:table-of-content-source>
<text:index-body>
<text:index-title text:name="Spis treści_Head"><text:p><text:bookmark text:name="spis"/>Spis treści</text:p></text:index-title>
<text:p><text:a xlink:type="simple" xlink:href="#wyniki">Wyniki badań</text:a></text:p>
<text:p><text:a xlink:type="simple" xlink:href="#koniec">Podsumowanie</text:a></text:p>
</text:index-body></text:table-of-content>
<text:h text:outline-level="1">Wprowadzenie</text:h>
<text:p>Przykład polskich znaków Ąćęłńóśźż.</text:p>
<text:h text:style-name="NextPage" text:outline-level="2"><text:bookmark text:name="wyniki"/>Wyniki badań</text:h>
<text:p>Tekst przed tabelą.</text:p>
<table:table table:name="Pomiary">
<table:table-column table:number-columns-repeated="3"/>
<table:table-header-rows>
<table:table-row>
<table:table-cell><text:p>Próbka</text:p></table:table-cell>
<table:table-cell><text:p>Temperatura</text:p></table:table-cell>
<table:table-cell><text:p>Wynik</text:p></table:table-cell>
</table:table-row>
</table:table-header-rows>
<table:table-row>
<table:table-cell><text:p>Alfa</text:p></table:table-cell>
<table:table-cell><text:p>18 stopni</text:p></table:table-cell>
<table:table-cell><text:p>Poprawny</text:p></table:table-cell>
</table:table-row>
<table:table-row>
<table:table-cell table:number-columns-spanned="2"><text:p>Scalona próbka</text:p></table:table-cell>
<table:covered-table-cell/>
<table:table-cell><text:p/></table:table-cell>
</table:table-row>
</table:table>
<text:p>Tekst za tabelą. <text:a xlink:type="simple" xlink:href="#spis">Wróć do spisu treści</text:a>.</text:p>
<text:h text:style-name="NextPage" text:outline-level="1"><text:bookmark text:name="koniec"/>Podsumowanie</text:h>
<text:p>Ostatni akapit na dalszej stronie.</text:p>
</office:text>'''
    write_odf(directory, "Writer.odt", "text", body, styles)


def make_calc(directory):
    body = '''<office:spreadsheet>
<table:table table:name="Dane">
<table:table-row>
<table:table-cell office:value-type="string"><text:p>Próbka</text:p></table:table-cell>
<table:table-cell office:value-type="string"><text:p>Wartość</text:p></table:table-cell>
</table:table-row>
<table:table-row>
<table:table-cell office:value-type="string"><office:annotation><text:p>Notatka próbki Alfa.</text:p></office:annotation><text:p>Alfa</text:p></table:table-cell>
<table:table-cell table:formula="of:=2+3" office:value-type="float" office:value="5"><text:p>5</text:p></table:table-cell>
</table:table-row>
</table:table>
<table:table table:name="Podsumowanie"><table:table-row>
<table:table-cell office:value-type="string"><text:p>Arkusz drugi</text:p></table:table-cell>
</table:table-row></table:table>
</office:spreadsheet>'''
    write_odf(directory, "Calc.ods", "spreadsheet", body)


def make_drawing(directory):
    body = '''<office:drawing><draw:page draw:name="Schemat">
<draw:frame draw:name="Opis schematu" svg:x="2cm" svg:y="2cm" svg:width="10cm" svg:height="2cm">
<draw:text-box><text:p>Tekst na stronie rysunku.</text:p></draw:text-box>
</draw:frame>
</draw:page></office:drawing>'''
    write_odf(directory, "Draw.odg", "graphics", body)


def make_nested_table(directory):
    body = '''<office:text>
<text:h text:outline-level="1">Nested table example</text:h>
<table:table table:name="Outer table">
<table:table-column table:number-columns-repeated="2"/>
<table:table-row>
<table:table-cell><text:p>Outer first cell</text:p></table:table-cell>
<table:table-cell><text:p>Outer second cell</text:p></table:table-cell>
</table:table-row>
<table:table-row>
<table:table-cell><text:p>Before the nested table</text:p>
<table:table table:name="Inner table">
<table:table-column table:number-columns-repeated="2"/>
<table:table-row>
<table:table-cell><text:p>Inner first cell</text:p></table:table-cell>
<table:table-cell><text:p>Inner second cell</text:p></table:table-cell>
</table:table-row>
<table:table-row>
<table:table-cell><text:p>Inner third cell</text:p></table:table-cell>
<table:table-cell><text:p>Inner fourth cell</text:p></table:table-cell>
</table:table-row>
</table:table>
</table:table-cell>
<table:table-cell><text:p>Last outer cell</text:p></table:table-cell>
</table:table-row>
</table:table>
</office:text>'''
    write_odf(directory, "Writer-nested.odt", "text", body)


def make_impress(directory):
    body = '''<office:presentation>
<draw:page draw:name="Slajd pierwszy">
<draw:frame presentation:class="title" svg:x="2cm" svg:y="2cm" svg:width="16cm" svg:height="2cm">
<draw:text-box><text:p>Tytuł pierwszego slajdu</text:p></draw:text-box></draw:frame>
<draw:frame draw:name="Opis" svg:x="2cm" svg:y="5cm" svg:width="16cm" svg:height="3cm">
<draw:text-box><text:p>Treść slajdu jeden.</text:p></draw:text-box></draw:frame>
<presentation:notes>
<draw:frame presentation:class="notes" svg:x="2cm" svg:y="10cm" svg:width="16cm" svg:height="6cm">
<draw:text-box><text:p>Notatka prelegenta na pierwszym slajdzie.</text:p></draw:text-box></draw:frame>
</presentation:notes></draw:page>
<draw:page draw:name="Slajd drugi">
<draw:frame draw:name="Opis" svg:x="2cm" svg:y="2cm" svg:width="16cm" svg:height="2cm">
<draw:text-box><text:p>Treść drugiego slajdu.</text:p></draw:text-box></draw:frame>
</draw:page></office:presentation>'''
    write_odf(directory, "Impress.odp", "presentation", body)


ENGLISH_TEXT = {
    "Start dokumentu.": "Start of the document.",
    "Do spisu treści": "Go to the table of contents",
    "Spis treści": "Table of contents",
    "Wyniki badań": "Research results",
    "Podsumowanie": "Summary",
    "Wprowadzenie": "Introduction",
    "Przykład polskich znaków Ąćęłńóśźż.": "Sample accented characters: café and Łódź.",
    "Tekst przed tabelą.": "Text before the table.",
    "Pomiary": "Measurements",
    "Próbka": "Sample",
    "Temperatura": "Temperature",
    "Wynik": "Result",
    "Alfa": "Alpha",
    "18 stopni": "18 degrees",
    "Poprawny": "Valid",
    "Scalona próbka": "Merged sample",
    "Tekst za tabelą.": "Text after the table.",
    "Wróć do spisu treści": "Return to the table of contents",
    "Ostatni akapit na dalszej stronie.": "Last paragraph on a later page.",
    "Dane": "Data",
    "Wartość": "Value",
    "Notatka próbki Alfa.": "Note for sample Alpha.",
    "Arkusz drugi": "Second sheet",
    "Schemat": "Diagram",
    "Opis schematu": "Diagram description",
    "Tekst na stronie rysunku.": "Text on the drawing page.",
    "Slajd pierwszy": "First slide",
    "Tytuł pierwszego slajdu": "Title of the first slide",
    "Opis": "Description",
    "Treść slajdu jeden.": "Content of slide one.",
    "Notatka prelegenta na pierwszym slajdzie.": "Presenter note for the first slide.",
    "Slajd drugi": "Second slide",
    "Treść drugiego slajdu.": "Content of slide two.",
}


def make_english_examples(test_env):
    output = test_env / "fixtures-en"
    output.mkdir(exist_ok=True)
    keys = sorted(ENGLISH_TEXT, key=len, reverse=True)
    strings = re.compile("|".join(map(re.escape, keys)))
    sources = [
        test_env / "fixtures" / name for name in ("Writer.odt", "Calc.ods", "Draw.odg")
    ] + [
        test_env / "fixtures-native" / name
        for name in ("Writer-generated.odt", "Writer-Office.docx", "Impress-notes.odp")
    ]
    for source in sources:
        with ZipFile(source) as original, ZipFile(output / source.name, "w") as english:
            for entry in original.infolist():
                data = original.read(entry)
                if entry.filename in ("content.xml", "word/document.xml"):
                    data = strings.sub(lambda match: ENGLISH_TEXT[match[0]], data.decode("utf-8")).encode("utf-8")
                english.writestr(entry, data)
    make_nested_table(output)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--english", action="store_true", help="Create English copies from the retained test documents")
    args = parser.parse_args()
    test_env = Path(__file__).resolve().parents[1] / "test-env"
    if args.english:
        make_english_examples(test_env)
        return
    directory = test_env / "fixtures"
    directory.mkdir(parents=True, exist_ok=True)
    for make in (make_writer, make_calc, make_drawing, make_impress):
        make(directory)


if __name__ == "__main__":
    main()
