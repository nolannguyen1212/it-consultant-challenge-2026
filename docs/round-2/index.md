# Round 2: Build-a-thon

Everything for Round 2 in one place. The solution these documents build on is `../solution.md`.

## Reading order

1. [Brief](brief.md): what the organisers ask for, the deliverables and how they are assessed.
2. [Plan](plan.md): goal, scope, scenario, demo video storyboard, decisions and assumptions.
3. [High-level design](../design/hld.md): system context, architecture, markets, time, data, AI design, trade-offs.
4. [Low-level design](../design/lld/index.md): every module in detail, precise enough to build it.

## Folders

| Folder | Content |
|---|---|
| `./` | Brief and plan |
| `deliverables/` | What is submitted to the organisers, and the sources they are made from |

## Deliverables

Names and limits follow the brief.

| Deliverable | File | Status |
|---|---|---|
| MVP video | `deliverables/mvp.mp4`, with `mvp.srt` and `mvp-transcript.md` | Recorded with `make video`, narrated and captioned; see [Demo video](plan.md#demo-video) |
| User Journey | `deliverables/user-journey.pdf`, from `deliverables/sources/user-journey.html` | Rendered with `make pdf` |
| System Context Diagram | `deliverables/system-context-diagram.pdf`, from `deliverables/sources/system-context.html` | Rendered with `make pdf` |
| AI Journal | `deliverables/ai-journal.pdf`, the organiser template `deliverables/sources/journal/template.docx` filled in by `journal/fill.py` | Rendered with `make pdf` |

## Running the MVP

Everything runs in Docker from the repository root:

| Command | Does |
|---|---|
| `make up` | Starts the API, the simulator and the web app on http://localhost:5173 |
| `make reset` | Deletes the data; the next start replays the demo week |
| `make check` | Lint, type check and tests of every app |
| `make video` | Records the demo video into `deliverables/` |
| `make pdf` | Renders the User Journey and System Context Diagram (fails above 2 pages each), fills the AI Journal template and saves all three as PDF |
| `make diagrams` | Renders the D2 diagrams in `docs/diagrams/` to the dark-theme SVG files the documents show |
