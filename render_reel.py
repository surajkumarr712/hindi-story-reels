# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = [
#   "imageio-ffmpeg>=0.6,<0.7",
#   "kokoro-onnx>=0.6.1,<0.7",
#   "numpy>=2.2,<3",
#   "pillow>=11,<13",
# ]
# ///
"""Turn a Hindi story JSON file into one or more 9:16 illustrated reels."""

import argparse
import platform
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe

from reels.art import SIZE, illustrated_frames
from reels.media import ROOT, Narrator
from reels.rig import CHISEL_IMPACT, CHISEL_PERIOD
from reels.story import picture_cuts, read_parts

RATE = 48000
FPS = 30
SAMPLES_PER_FRAME = RATE // FPS


@dataclass
class Cue:
    start: int
    end: int
    text: str


@dataclass
class Timing:
    frames: int
    cues: list[Cue]


@dataclass
class Shot:
    start: int
    end: int
    picture: dict


def ffmpeg_command(*args):
    return [get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin",
            "-y", *map(str, args)]


def ffmpeg(*args, **options):
    return subprocess.run(ffmpeg_command(*args), check=True, **options)


def prepare_voice(path):
    decoded = ffmpeg("-i", path, "-af", "highpass=f=75", "-ac", "1", "-ar", RATE,
                     "-f", "f32le", "-", stdout=subprocess.PIPE).stdout
    voice = np.frombuffer(decoded, dtype="<f4")
    block = RATE // 100
    blocks = voice[:len(voice) // block * block].reshape(-1, block)
    if not blocks.size or not np.isfinite(voice).all():
        raise ValueError("The narrator produced an empty or invalid take.")
    rms = np.sqrt(np.mean(blocks ** 2, axis=1))
    speaking = np.flatnonzero(rms > max(.001, rms.max() * .022))
    if not speaking.size:
        raise ValueError("The narrator returned a silent take.")
    first = max(0, (speaking[0] - 5) * block)
    last = min(len(voice), (speaking[-1] + 9) * block)
    speech = voice[first:last].copy()
    active_rms = np.sqrt(np.mean(rms[speaking] ** 2))
    speech *= min(.75 / np.max(np.abs(speech)), .123 / active_rms)
    fade_length = min(block, len(speech) // 2)
    fade = np.linspace(0, 1, fade_length, dtype=np.float32)
    speech[:fade_length] *= fade
    speech[-fade_length:] *= fade[::-1]
    return speech


def music(length):
    track = np.zeros(length, dtype=np.float32)
    # Original quiet, plucked accompaniment with a repeating four-chord progression.
    progression = ((50, 57, 64, 65), (46, 53, 60, 64), (53, 60, 67, 69), (48, 55, 62, 64))
    beat = .69
    for bar, start in enumerate(range(0, length, round(beat * RATE * 4))):
        chord = progression[bar % len(progression)]
        for offset, pitch in zip((0, 1, 2.5, 3), chord):
            beginning = start + round(offset * beat * RATE)
            duration = min(round(3.25 * RATE), length - beginning)
            if duration <= 0:
                continue
            t = np.arange(duration, dtype=np.float32) / RATE
            frequency = 440 * 2 ** ((pitch - 69) / 12)
            phase = 2 * np.pi * frequency * t
            envelope = (1 - np.exp(-t * 25)) * np.exp(-t * 2.5)
            note = np.sin(phase) + .21 * np.sin(phase * 2.002) + .10 * np.sin(phase * 3.01)
            track[beginning:beginning + duration] += .018 * note * envelope
    fade = min(RATE, length // 2)
    track[:fade] *= np.linspace(0, 1, fade)
    track[-fade:] *= np.linspace(1, 0, fade)
    return track


def picture_timeline(scenes, timings):
    start = 0
    for scene, timing in zip(scenes, timings, strict=True):
        cuts = [
            (start if line == 1 else round(timing.cues[line - 1].start / SAMPLES_PER_FRAME), picture)
            for line, picture in picture_cuts(scene)
        ]
        end = start + timing.frames
        ends = [frame for frame, _ in cuts[1:]] + [end]
        for (first, picture), last in zip(cuts, ends, strict=True):
            yield Shot(first, last, picture)
        start = end


def add_stone_taps(audio, shots):
    t = np.arange(round(.16 * RATE), dtype=np.float32) / RATE
    rng = np.random.default_rng(15)
    ring = np.sin(2 * np.pi * 870 * t) + .5 * np.sin(2 * np.pi * 1410 * t)
    tap = (.036 * ring + .024 * rng.normal(size=len(t))) * np.exp(-t * 47)
    for shot in shots:
        if not any(actor["pose"] == "chisel" for actor in shot.picture["cast"]):
            continue
        first = shot.start * SAMPLES_PER_FRAME + round(CHISEL_IMPACT * RATE)
        end = shot.end * SAMPLES_PER_FRAME
        for impact in range(first, end, round(CHISEL_PERIOD * RATE)):
            length = min(len(tap), end - impact)
            audio[impact:impact + length] += tap[:length]


def make_soundtrack(scenes, narrator, output, with_music):
    timings = []
    all_takes = []
    start = 0
    for index, scene in enumerate(scenes, 1):
        print(f"Narration {index}/{len(scenes)}", flush=True)
        position = start + round(RATE * (.28 if index == 1 else .14))
        cues = []
        for line in scene["lines"]:
            audio = prepare_voice(narrator.take(line))
            end = position + len(audio)
            all_takes.append((position, audio))
            cues.append(Cue(position, end, line))
            position = end + round(.08 * RATE)
        hold = max(.65, scene.get("hold", .35)) if index == len(scenes) else scene.get("hold", .35)
        scene_end = position + round(hold * RATE)
        frames = (scene_end - start + SAMPLES_PER_FRAME - 1) // SAMPLES_PER_FRAME
        timings.append(Timing(frames, cues))
        start += frames * SAMPLES_PER_FRAME
    audio = music(start) if with_music else np.zeros(start, dtype=np.float32)
    shots = list(picture_timeline(scenes, timings))
    if with_music:
        add_stone_taps(audio, shots)
    for offset, speech in all_takes:
        audio[offset:offset + len(speech)] += speech
    pcm = (np.clip(audio, -.97, .97) * 32767).astype("<i2")
    with wave.open(str(output), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        stream.writeframes(pcm.tobytes())
    return timings, shots


def ass_time(samples):
    count = round(samples * 100 / RATE)
    minutes, remainder = divmod(count, 6000)
    hours, minutes = divmod(minutes, 60)
    seconds, hundredths = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{hundredths:02d}"


def write_captions(path, title, timings, font):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,{font},86,&H00D9F4FF,&H00D9F4FF,&H00242B22,&H78242B22,-1,0,0,0,100,100,0,0,1,4,2,8,100,100,277,1
Style: Hindi,{font},62,&H00F1FAFF,&H00F1FAFF,&H001B221C,&H001B221C,-1,0,0,0,100,100,0,0,1,5,1,2,100,120,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []

    def add(style, start, end, text):
        escaped = text.strip().translate(str.maketrans({"\\": "＼", "{": "｛", "}": "｝"}))
        events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{style},,0,0,0,,{escaped}")

    add("Title", 0, min(round(3.3 * RATE), timings[0].frames * SAMPLES_PER_FRAME), title)
    for timing in timings:
        for cue in timing.cues:
            add("Hindi", cue.start, cue.end, cue.text)
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def motion_clip(source, output, frames, shot, index, preview):
    # Work on an oversampled plate so the slow move does not visibly step.
    progress = f"on/{max(frames - 1, 1)}"
    moves = {
        "wide": f"1.11-0.075*({progress})",
        "medium": f"1.03+0.12*({progress})",
        "close": f"1.04+0.065*({progress})",
    }
    sweep = f"0.37+0.26*({progress})" if index % 2 else f"0.63-0.26*({progress})"
    dimensions = "1080:1920" if preview else "1620:2880"
    video_size = "540x960" if preview else "1080x1920"
    filters = (
        f"scale={dimensions}:force_original_aspect_ratio=increase:flags=bilinear:"
        f"out_color_matrix=bt709:out_range=tv,crop={dimensions},format=yuv420p,"
        f"zoompan=z='{moves[shot]}':x='(iw-iw/zoom)*({sweep})':y='(ih-ih/zoom)*0.55':"
        f"d=1:s={video_size}:fps={FPS},setsar=1"
    )
    encoding = ["-vf", filters, "-an", "-frames:v", frames, "-c:v", "libx264",
                "-threads", "4", "-preset", "ultrafast", "-crf", "15",
                "-pix_fmt", "yuv420p", output]
    command = ffmpeg_command(
        "-filter_threads", "2",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{SIZE[0]}x{SIZE[1]}",
        "-framerate", str(FPS), "-i", "-", *encoding,
    )
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        try:
            with process.stdin:
                for image in source:
                    process.stdin.write(image.tobytes())
        except BrokenPipeError as error:
            raise RuntimeError(f"Could not animate scene {index}.") from error
        if process.wait():
            raise RuntimeError(f"Could not animate scene {index}.")


def render(story, destination, args, narrator=None):
    font = args.font or (
        "Devanagari Sangam MN" if platform.system() == "Darwin" else "Noto Sans Devanagari"
    )
    if any(char in font for char in ",\r\n"):
        raise ValueError("--font must be a font family name without commas or newlines.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    scenes = story["scenes"]
    characters = {person["id"]: person for person in story["characters"]}
    with TemporaryDirectory(prefix=".reel-", dir=destination.parent) as scratch:
        work = Path(scratch).resolve()
        if narrator is None:
            narrator = Narrator()
        print(f"Voice: {narrator.label}", flush=True)
        soundtrack = work / "soundtrack.wav"
        timings, shots = make_soundtrack(scenes, narrator, soundtrack, with_music=not args.no_music)
        duration = sum(item.frames for item in timings) / FPS
        print(f"Runtime: {duration:.1f}s", flush=True)
        for index, shot in enumerate(shots, 1):
            print(f"Animating shot {index}/{len(shots)}", flush=True)
            clip = work / f"scene-{index:02}.mp4"
            count = shot.end - shot.start
            frames = illustrated_frames(shot.picture, characters, count, FPS)
            motion_clip(frames, clip, count, shot.picture["shot"], index, args.preview)
        manifest = work / "scenes.txt"
        manifest.write_text(
            "".join(f"file scene-{index:02}.mp4\n" for index in range(1, len(shots) + 1)),
            encoding="utf-8",
        )
        write_captions(work / "captions.ass", story["title"], timings, font)
        print("Encoding the reel", flush=True)
        ffmpeg("-filter_threads", "2", "-f", "concat", "-safe", "1", "-i", manifest,
               "-i", soundtrack, "-vf", "ass=captions.ass", "-c:v", "libx264", "-threads", "4",
               "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-metadata:s:a:0", "language=hin",
               "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
               "-metadata", f"title={story['title']}", "reel.mp4", cwd=work)
        (work / "reel.mp4").replace(destination)
    print(f"Saved {destination}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", nargs="?", type=Path, default=ROOT / "story.json")
    parser.add_argument("-o", "--output", type=Path, help="Write a single reel to this MP4 path")
    parser.add_argument("--part", type=int, help="Render only this part number, starting at 1")
    parser.add_argument("--check", action="store_true", help="Validate the whole file without rendering")
    parser.add_argument("--preview", action="store_true", help="Render faster at 540 × 960 with the same voice")
    parser.add_argument("--no-music", action="store_true", help="Export narration without music or sound effects")
    parser.add_argument("--font", help="Override the installed Hindi caption font family")
    args = parser.parse_args()
    try:
        parts = read_parts(args.story)
        total = len(parts)
        selected = list(enumerate(parts, 1))
        if args.part is not None:
            if not 1 <= args.part <= total:
                raise ValueError(f"--part must be between 1 and {total}.")
            selected = [selected[args.part - 1]]
        if args.check:
            if total == 1:
                story = parts[0]
                print(f"Valid story: {story['title']} ({len(story['scenes'])} scenes)")
            else:
                print(f"Valid series: {total} parts")
                for index, story in selected:
                    print(f"  Part {index}: {story['title']} ({len(story['scenes'])} scenes)")
            return 0
        if args.output and len(selected) > 1:
            raise ValueError("--output needs a single reel. Choose a part with --part.")
        suffix = "-preview" if args.preview else ""
        outputs = [
            (args.output or ROOT / "output" / (story["slug"] + suffix + ".mp4")).resolve()
            for _, story in selected
        ]
        if any(output.suffix.lower() != ".mp4" for output in outputs):
            raise ValueError("The output path must end in .mp4.")
        if args.story.resolve() in outputs:
            raise ValueError("The story and output must be different files.")
        if len(set(outputs)) != len(outputs):
            raise ValueError("Each part needs a different output file.")

        narrator = Narrator()
        for (index, story), output in zip(selected, outputs, strict=True):
            if total > 1:
                print(f"Part {index}/{total}: {story['title']}", flush=True)
            render(story, output, args, narrator=narrator)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Reel error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
