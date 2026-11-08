import re
import sys
import zipfile
from dataclasses import dataclass
from xml.sax.saxutils import escape

PLACEHOLDER = "Click or tap here to enter text."
BODY_SIZE = 20
TABLE_SIZE = 17
HEADER_FILL = "E8EEF7"
FONT = "IBM Plex Sans"
USAGE_WIDTHS = (950, 1950, 950, 1250, 2255, 2000)
DECISION_WIDTHS = (1900, 3000, 4455)
CELL_MARGINS = (
    '<w:tblCellMar><w:top w:w="50" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
    '<w:bottom w:w="50" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tblCellMar>'
)


type Cell = str | tuple[str, ...]


@dataclass(frozen=True)
class Usage:
    stage: str
    purpose: Cell
    estimate: str
    actual: str
    validation: Cell
    outcome: Cell


@dataclass(frozen=True)
class Decision:
    task: str
    suggestion: str
    action: Cell


TEAM = "Old Men"
TOOLS = (
    "Claude Code (Claude Opus): design documents, code, tests, Docker setup and the scripted demo video",
    "Google Translate text-to-speech: the narration voice of the demo video",
    "Claude Haiku 5.5: inside the product, reads supplier emails for a person to approve (Gemini 2.5 Flash "
    "during the build)",
)
LANGUAGE = "English"
STRATEGY = (
    "We used AI in two separate roles and kept every decision ourselves.",
    "As an engineering assistant, Claude Code worked inside our repository:",
    "\u2022 It turned our Round 1 proposal into a plan and design documents.",
    "\u2022 It wrote the typed code and its tests and ran every check in Docker.",
    "\u2022 It scripted and narrated the demo video.",
    "\u2022 We chose the scope, the data flow, the market for the full pilot and the content of the video.",
    "\u2022 Every change passed lint, strict typing, tests and CI, and we reviewed each pull request.",
    "Inside the product, Claude Haiku 5.5 reads supplier emails and only assists:",
    "\u2022 It extracts the order, date and quantity and quotes its evidence.",
    "\u2022 Eight rule-based checks test the answer.",
    "\u2022 A person approves before any date reaches the risk rules.",
    "\u2022 If the model fails, the email falls back to manual entry, as staff work today.",
)
USAGE = (
    Usage(
        "Design",
        (
            "Turn the Round 1 proposal into:",
            "\u2022 an MVP plan",
            "\u2022 a demo scenario",
            "\u2022 a design per module",
        ),
        "3 days",
        "1 evening, plus a later pass to simplify",
        (
            "\u2022 Checked every section against the brief and the proposal",
            "\u2022 Cut the first design down to one app with four modules",
        ),
        "A plan and a high-level and low-level design that the code follows",
    ),
    Usage(
        "Build",
        (
            "Write the API:",
            "\u2022 ingest per country",
            "\u2022 order timeline",
            "\u2022 five risk rules",
            "\u2022 tasks and plans",
            "\u2022 outbox and KPIs",
        ),
        "5 days",
        "About 1 day",
        (
            "\u2022 Compared rule results with the expected-results table",
            "\u2022 Strict typing, lint and 43 tests in CI",
            "\u2022 Reviewed every pull request",
        ),
        "Typed FastAPI service with no demo logic or demo state",
    ),
    Usage(
        "Build",
        "Write a simulator that plays the source systems of the three countries into the API",
        "3 days",
        "1 night",
        "An end-to-end test plays the whole week and checks every expected alert in all three countries",
        (
            "\u2022 Reproducible demo week",
            "\u2022 Country differences are settings, not code",
        ),
    ),
    Usage(
        "AI feature",
        (
            "Design the supplier email reader:",
            "\u2022 structured output",
            "\u2022 eight checks",
            "\u2022 human review",
            "\u2022 failure handling",
        ),
        "3 days",
        "Half a day",
        (
            "\u2022 Ran both scenario emails through live Gemini, then through Claude after the switch, and "
            "compared them with the expected outcome",
            "\u2022 One test per check and per failure",
        ),
        (
            "\u2022 Clear email: ready to approve with its quoted sentence",
            "\u2022 Unclear email: sent to manual entry",
        ),
    ),
    Usage(
        "Demo",
        (
            "\u2022 Build the web screens",
            "\u2022 Run everything in Docker",
            "\u2022 Record the narrated video from a script",
        ),
        "5 days",
        "About 1.5 days",
        (
            "\u2022 Clicked through every screen",
            "\u2022 Checked frames, captions and voice timing of every cut",
            "\u2022 Recording found bugs the tests missed, each fixed with a test",
        ),
        (
            "\u2022 6:17 video with a synthetic voice, captions and chapter labels",
            "\u2022 Explains each change since Round 1",
            "\u2022 Re-recorded with one command",
        ),
    ),
)
DECISIONS = (
    Decision(
        "Architecture and data flow",
        "One service per module, with seed data and a demo clock inside the API so the demo could jump between "
        "moments",
        (
            "\u2022 Asked for one Python app with four modules and an API with no demo state",
            "\u2022 A separate simulator pushes data through the same ingest endpoints a real connector would use",
            "\u2022 Time only moves forward",
        ),
    ),
    Decision(
        "Testing the email AI",
        "Mock the LLM inside the simulator so the demo always gets the same answer",
        (
            "\u2022 Rejected: reading emails is the product's job, not the simulator's",
            "\u2022 Tests use a fake extractor and the demo uses a real model",
            "\u2022 The recorder stops if the model did not read the emails as the captions say",
        ),
    ),
    Decision(
        "Model choice",
        "Use the newest Gemini Flash model as the default",
        (
            "\u2022 It returned 503 errors when busy, so we chose gemini-2.5-flash",
            "\u2022 We then moved the demo to Claude Haiku 5.5",
            "\u2022 Model and endpoint are settings, so the switch needed no code change",
            "\u2022 Every failure is logged, retried up to three times and sent to manual entry",
        ),
    ),
)
REFLECTION = (
    (
        "\u2022 AI took us from design to working, tested code: the API, the simulator and the web app took days "
        "instead of the weeks we estimated.",
        "\u2022 It also did the careful work we would have cut under time pressure, such as a test for every email "
        "check and every model failure.",
    ),
    (
        "\u2022 We rejected the split into several services and the demo state inside the API, because they added "
        "moving parts the problem did not need.",
        "\u2022 The first scenario used Swedish field names and a long data set, so we asked for English everywhere "
        "and a shorter story.",
        "\u2022 The first video had too much text on screen and machine-like pointer moves, so we cut the text and "
        "smoothed the pointer.",
        "\u2022 The first User Journey and System Context looked generated rather than written, so we redid both in "
        "standard formats.",
    ),
    (
        "\u2022 Choosing what the MVP must prove, that problem orders are caught early, and giving Sweden the full "
        "pilot while Denmark and Norway show their differences as settings.",
        "\u2022 Keeping Lookout read-only, telling the customer only after a plan is confirmed, and requiring a "
        "person to approve every AI extraction.",
        "\u2022 Reporting the KPI as it came out, 4 of 7 problems caught a day early against a 60% target, instead "
        "of tuning the scenario to pass.",
        "\u2022 Limiting AI in the MVP to supplier emails, which staff type by hand today, and leaving PDF "
        "attachments and the data-mapping assistant for later phases.",
    ),
    (
        "\u2022 Code that passed its tests still failed in use: a database connection shared between threads broke "
        "under parallel requests, so we added a regression test.",
        "\u2022 The model service was sometimes busy or cut answers short, which needed explicit handling.",
        "\u2022 In long sessions the assistant lost earlier context and added more than we asked for, so we kept "
        "every decision in the design documents.",
        "\u2022 Recording the final video found three more bugs in the date field, a menu count and the date "
        "picker.",
    ),
)


def run(text: str, size: int, bold: bool = False) -> str:
    weight = "<w:b/><w:bCs/>" if bold else ""
    properties = f'<w:rPr>{weight}<w:color w:val="auto"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>'
    return f'<w:r>{properties}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def lines(texts: tuple[str, ...], size: int) -> str:
    breaks = f'<w:r><w:rPr><w:sz w:val="{size}"/></w:rPr><w:br/></w:r>'
    return breaks.join(run(text, size) for text in texts)


def fill_controls(document: str, contents: list[str]) -> str:
    controls = list(re.finditer(r"<w:sdt>.*?</w:sdt>", document, re.S))
    if len(controls) != len(contents):
        raise ValueError(f"The template has {len(controls)} text fields; expected {len(contents)}.")
    filled = document
    for control, content in reversed(list(zip(controls, contents, strict=True))):
        block = control.group(0).replace("<w:showingPlcHdr/>", "")
        block = re.sub(r"<w:r\b(?:(?!</w:r>).)*?" + re.escape(PLACEHOLDER) + r".*?</w:r>", lambda _: content, block, flags=re.S)
        filled = filled[: control.start()] + block + filled[control.end() :]
    return filled


def table_after(document: str, marker: str) -> tuple[int, int]:
    position = document.index(marker)
    start = document.rindex("<w:tbl>", 0, position)
    end = document.index("</w:tbl>", position) + len("</w:tbl>")
    return start, end


def fill_table(document: str, marker: str, rows: list[list[Cell]], widths: tuple[int, ...]) -> str:
    start, end = table_after(document, marker)
    table = document[start:end]
    grid = "".join(f'<w:gridCol w:w="{width}"/>' for width in widths)
    table = re.sub(r"<w:tblGrid>.*?</w:tblGrid>", f"<w:tblGrid>{grid}</w:tblGrid>", table, flags=re.S)
    table = re.sub(r'<w:tblW w:w="\d+" w:type="\w+"/>', f'<w:tblW w:w="{sum(widths)}" w:type="dxa"/>', table)
    table = table.replace("<w:tblLook ", CELL_MARGINS + "<w:tblLook ", 1)
    table_rows = re.findall(r"<w:tr\b.*?</w:tr>", table, re.S)
    if len(table_rows) != len(rows) + 1:
        raise ValueError(f"Table {marker!r} has {len(table_rows) - 1} rows; expected {len(rows)}.")
    rebuilt = [header_row(table_rows[0], widths)]
    for row, values in zip(table_rows[1:], rows, strict=True):
        rebuilt.append(body_row(row, values, widths))
    for old, new in zip(table_rows, rebuilt, strict=True):
        table = table.replace(old, new, 1)
    return document[:start] + table + document[end:]


def set_widths(row: str, widths: tuple[int, ...]) -> str:
    cells = iter(widths)
    return re.sub(r'<w:tcW w:w="\d+" w:type="dxa"/>', lambda _: f'<w:tcW w:w="{next(cells)}" w:type="dxa"/>', row)


def with_row_property(row: str, property_xml: str) -> str:
    opening = row.index(">") + 1
    return row[:opening] + f"<w:trPr>{property_xml}</w:trPr>" + row[opening:]


def header_row(row: str, widths: tuple[int, ...]) -> str:
    shaded = with_row_property(set_widths(row, widths), "<w:tblHeader/>").replace(
        "</w:tcPr>", f'<w:shd w:val="clear" w:color="auto" w:fill="{HEADER_FILL}"/></w:tcPr>'
    )
    return shaded.replace("<w:b/><w:bCs/></w:rPr><w:t", f'<w:b/><w:bCs/><w:sz w:val="{TABLE_SIZE}"/></w:rPr><w:t')


def body_row(row: str, values: list[Cell], widths: tuple[int, ...]) -> str:
    cells = re.findall(r"<w:tc>.*?</w:tc>", set_widths(row, widths), re.S)
    if len(cells) != len(values):
        raise ValueError(f"A row has {len(cells)} cells; expected {len(values)}.")
    filled = with_row_property(set_widths(row, widths), "<w:cantSplit/>")
    for index, (cell, value) in enumerate(zip(cells, values, strict=True)):
        filled = filled.replace(cell, with_text(cell, cell_text(value, bold=index == 0)), 1)
    return filled


def cell_text(value: Cell, bold: bool) -> str:
    if isinstance(value, str):
        return run(value, TABLE_SIZE, bold)
    return lines(value, TABLE_SIZE)


def with_text(cell: str, text: str) -> str:
    if "</w:p>" in cell:
        paragraph_end = cell.rindex("</w:p>")
        return cell[:paragraph_end] + text + cell[paragraph_end:]
    empty = re.search(r"<w:p\b[^>]*/>", cell)
    if empty is None:
        raise ValueError("A table cell has no paragraph.")
    opening = empty.group(0)[:-2] + ">"
    return cell[: empty.start()] + opening + text + "</w:p>" + cell[empty.end() :]


def fill_language(document: str) -> str:
    pattern = r'<w:rPr><w:color w:val="FF0000"/></w:rPr><w:t>English preferred</w:t>'
    if not re.search(pattern, document):
        raise ValueError("The language field was not found in the template.")
    return re.sub(pattern, f'<w:rPr><w:sz w:val="{BODY_SIZE}"/></w:rPr><w:t>{LANGUAGE}</w:t>', document)


def build_document(document: str) -> str:
    contents = [
        run(TEAM, BODY_SIZE),
        lines(TOOLS, BODY_SIZE),
        lines(STRATEGY, BODY_SIZE),
        *(lines(answer, BODY_SIZE) for answer in REFLECTION),
    ]
    filled = fill_controls(document, contents)
    filled = fill_language(filled)
    usage: list[list[Cell]] = [
        [entry.stage, entry.purpose, entry.estimate, entry.actual, entry.validation, entry.outcome]
        for entry in USAGE
    ]
    filled = fill_table(filled, "Purpose of using AI", usage, USAGE_WIDTHS)
    decisions: list[list[Cell]] = [[entry.task, entry.suggestion, entry.action] for entry in DECISIONS]
    return fill_table(filled, "What your team did", decisions, DECISION_WIDTHS)


def build_theme(theme: str) -> str:
    return re.sub(r'<a:latin typeface="Aptos(?: Display)?"', f'<a:latin typeface="{FONT}"', theme)


def main(template: str, output: str) -> None:
    if sum(len(line.replace("\u2022", "").split()) for line in STRATEGY) > 150:
        raise ValueError("The AI strategy is longer than 150 words.")
    with zipfile.ZipFile(template) as source, zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "word/document.xml":
                data = build_document(data.decode("utf-8")).encode("utf-8")
            elif item.filename == "word/theme/theme1.xml":
                data = build_theme(data.decode("utf-8")).encode("utf-8")
            target.writestr(item, data)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
