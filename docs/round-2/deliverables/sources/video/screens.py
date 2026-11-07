"""Takes the User Journey screenshots from the caption-free recording, at the moment each narration line plays.

Each screen is the top 1440x740 of the frame (the simulator bar left out), scaled to 1080x555 like the originals.
Run: python screens.py <screens folder>
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# screen file: (start of this narration line, seconds after it)
MOMENTS = {
    "overview.png": ("The supplier confirms the mixer", 2.0),
    "task.png": ("The coordinator sees why", 2.0),
    "plan.png": ("The split is already filled in", 1.5),
    "checklist.png": ("Lookout only reads", 1.0),
    "sms.png": ("The customer gets a text", 1.0),
    "email.png": ("Every answer is checked", -1.5),
    "checks.png": ("Every answer is checked", 1.5),
    "flagged.png": ("Order 1006 is now flagged", 1.0),
    "lookup.png": ("The same task list in every country", -3.0),
    "norway.png": ("Norway uses its own setting", 1.5),
    "kpis.png": ("This table shows why", 1.5),
}


def main(target: Path) -> None:
    cues = json.loads((HERE / "MVP-raw cues.json").read_text(encoding="utf-8"))["cues"]
    for name, (opening, offset) in MOMENTS.items():
        [cue] = [cue for cue in cues if cue["text"].startswith(opening)]
        at = cue["start"] + offset
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(HERE / "MVP-raw.mp4"), "-frames:v", "1",
             "-vf", "crop=1440:740:0:0,scale=1080:555:flags=lanczos", str(target / name)],
            check=True,
        )
        print(f"{name}: {at:.1f} s")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
