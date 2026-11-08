# Round 2: Build-a-thon

Everything for Round 2 in one place. The solution these documents build on is `../solution.md`.

## Reading order

1. [Brief](in/brief.md): what the organisers ask for, the deliverables and how they are assessed.
2. [Plan](plan.md): goal, scope, scenario, demo video storyboard, decisions and assumptions.
3. [High-level design](../design/hld.md): system context, architecture, markets, time, data, AI design, trade-offs.
4. [Low-level design](../design/lld/index.md): every module in detail, precise enough to build it.

## Folders

| Folder | Content |
|---|---|
| `./` | Brief and plan |
| `in/` | What the organisers gave: the brief and the AI Journal template |
| `out/` | What is submitted to the organisers |
| `sources/` | What the submitted files are made from |

## Deliverables

Names and limits follow the brief.

| Deliverable | File | Status |
|---|---|---|
| MVP video | `out/mvp.mp4`, with `mvp.srt` and `mvp-transcript.md` | Recorded with `make video`, narrated and captioned; see [Demo video](plan.md#demo-video) |
| User Journey | `out/user-journey.pdf`, from `sources/user-journey.html` | Rendered with `make pdf` |
| System Context Diagram | `out/system-context-diagram.pdf`, from `sources/system-context.html` | Rendered with `make pdf` |
| AI Journal | `out/ai-journal.pdf`, from `sources/ai-journal.html`; fields, sections and questions follow `in/ai-journal-template.docx` | Rendered with `make pdf` |

## Running the MVP

Everything runs in Docker from the repository root:

| Command | Does |
|---|---|
| `make up` | Starts the API, the simulator and the web app on http://localhost:5173 |
| `make reset` | Deletes the data; the next start replays the demo week |
| `make check` | Lint, type check and tests of every app |
| `make video` | Records the demo video into `out/` |
| `make pdf` | Renders the User Journey, System Context Diagram and AI Journal as PDF; fails if the User Journey or the diagram is above 2 pages |
| `make diagrams` | Renders the D2 diagrams in `docs/diagrams/` to the dark-theme SVG files the documents show |
