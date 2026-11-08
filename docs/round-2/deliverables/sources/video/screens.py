"""Takes the User Journey screenshots from the caption-free recording, at the moment each narration line plays.

Each screen is cut to the part of the 1440x900 frame the journey talks about, in a 2.2 to 1 shape, so the text
stays readable at the size the PDF prints it.
Run: python screens.py <screens folder>
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# screen file: (start of this narration line, seconds after it, crop x, y, width in frame pixels)
MOMENTS = {
    "overview.png": ("The supplier confirms the mixer", 2.0, (60, 250, 900)),
    "task.png": ("The coordinator sees why", 2.0, (60, 120, 900)),
    "plan.png": ("The split is already filled in", 1.5, (60, 100, 1060)),
    "checklist.png": ("The customer gets a text", 1.0, (60, 150, 900)),
    "email.png": ("Every answer is checked", -1.5, (445, 170, 900)),
    "checks.png": ("Every answer is checked", 1.5, (470, 330, 900)),
    "flagged.png": ("Order 1006 is now flagged", 1.0, (60, 170, 900)),
    "lookup.png": ("The same task list in every country", -3.0, (60, 90, 900)),
    "norway.png": ("Norway uses its own setting", 1.5, (60, 140, 900)),
    "kpis.png": ("This table shows why", 1.5, (60, 150, 1000)),
}
SHAPE = 2.2


def main(target: Path) -> None:
    cues = json.loads((HERE / "MVP-raw cues.json").read_text(encoding="utf-8"))["cues"]
    for name, (opening, offset, (x, y, width)) in MOMENTS.items():
        height = round(width / SHAPE)
        [cue] = [cue for cue in cues if cue["text"].startswith(opening)]
        at = cue["start"] + offset
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(HERE / "MVP-raw.mp4"), "-frames:v", "1",
             "-vf", f"crop={width}:{height}:{x}:{y}", str(target / name)],
            check=True,
        )
        print(f"{name}: {at:.1f} s")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
