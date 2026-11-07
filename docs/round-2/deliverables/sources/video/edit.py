"""Builds the MVP edit in the open FilmCraft app through its control bridge, then exports MVP.mp4.

Input (this folder): MVP-raw.mp4 (narrated, no captions), MVP-raw.srt and "MVP-raw cues.json", from the recorder
(apps/web/demo/record.ts with DEMO_CAPTIONS=off DEMO_NARRATION=on DEMO_VIDEO_NAME=MVP-raw).
Output (this folder): MVP.mp4 with burned-in captions, chapter labels and fades, MVP.srt, and "Lookout MVP.fcproj".
Run: python edit.py   (FilmCraft open, its control server on 127.0.0.1:47900, FILMCRAFT_CONTROL_TOKEN set)
"""

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = r"C:\Program Files\ArtCraft\FilmCraft\filmcraft-cli.exe"
BRIDGE = ["--bridge", "127.0.0.1:47900"]
TICKS_PER_SECOND = 254016000000
WIDTH, HEIGHT, FPS = 1440, 900, 25
CHAPTER_SECONDS = 4.0
FADE_FRAMES = 12
# Chapter label: a blue tag at the top right, under the app's header bar.
LABEL_PROPS = {
    "font": "Roboto",
    "font_style": "Medium",
    "size": 24,
    "align": "right",
    "fill_color": "#ffffff",
    "background": True,
    "background_color": "#1d4ed8",
    "background_opacity": 100,
    "background_size": 12,
    "position": [1396, 96],
}
CAPTION_STYLE = {
    "font": "Roboto",
    "fontStyle": "Regular",
    "size": 30,
    "color": "#ffffff",
    "background": True,
    "backgroundColor": "#080808c8",
    "align": "center",
    "anchor": "bottom",
    "margin": 0.1,
}


def run(command: str, **params: object) -> dict:
    result = subprocess.run(
        [CLI, *BRIDGE, "exec", command, json.dumps(params)], capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        sys.exit(f"{command} failed: {result.stderr.strip() or result.stdout.strip()}")
    output = result.stdout.strip()
    print(f"{command}: {' '.join(output.split())[:160]}")
    return json.loads(output) if output.startswith("{") else {}


def ticks(seconds: float) -> int:
    frame = round(seconds * FPS)
    return frame * TICKS_PER_SECOND // FPS


def main() -> None:
    raw = HERE / "MVP-raw.mp4"
    sheet = json.loads((HERE / "MVP-raw cues.json").read_text(encoding="utf-8"))

    run("file.newProject", name="Lookout MVP")
    [item] = run("file.import", paths=[str(raw)])["items"]
    run("file.newSequence", name="Lookout MVP", width=WIDTH, height=HEIGHT, fps=FPS)
    clip, sound = run("timeline.place", item=item, track="V1", audioTrack="A1", seconds=0)["clips"]

    # Fade up from black at the start and down to black at the end. The narration starts on the first frame, so
    # only its end fades.
    for edge in ("in", "out"):
        run("sequence.applyVideoTransition", clip=clip, effect="cross_dissolve", frames=FADE_FRAMES, edge=edge)
    run("sequence.applyAudioTransition", clip=sound, effect="constant_power", frames=FADE_FRAMES, edge="out")

    captions = run("captions.import", path=str(HERE / "MVP-raw.srt"), name="English", language="en")
    run("captions.setStyle", track=captions["track"], **CAPTION_STYLE)

    # A chapter label for each part of the story; the closing card has its own title.
    for number, chapter in enumerate(sheet["chapters"], start=1):
        if chapter["title"].startswith("What changed"):
            continue
        label = run(
            "graphics.newText",
            text=f"{number}  {chapter['title']}",
            position=LABEL_PROPS["position"],
            size=LABEL_PROPS["size"],
            seconds=CHAPTER_SECONDS,
            time=ticks(chapter["start"]),
        )
        run("graphics.set", clip=label["clip"], layer=label["layer"], props=LABEL_PROPS)
        run("sequence.applyVideoTransition", clip=label["clip"], effect="cross_dissolve", frames=6, edge="in")
        run("sequence.applyVideoTransition", clip=label["clip"], effect="cross_dissolve", frames=6, edge="out")

    run("file.saveAs", path=str(HERE / "Lookout MVP.fcproj"))
    run(
        "file.exportMedia",
        path=str(HERE / "MVP.mp4"),
        format="h264",
        h264Profile="high",
        bitrateMode="crf",
        # Screen recordings compress well and the narration is speech: about 13 MB, small enough to email.
        crf=27,
        audioCodec="aac",
        settings={"audio": {"bitrate_kbps": 80}},
        burnCaptions=True,
        captionSidecar="srt",
        loudnessLufs=-16,
        range="entire",
        wait=True,
    )


if __name__ == "__main__":
    main()
