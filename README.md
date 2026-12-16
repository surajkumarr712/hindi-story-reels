# Hindi story reels

Paste one story JSON file and render a 1080 × 1920 cartoon reel. The same
Hindi narrator speaks off-screen in every episode. Python draws the locations,
characters, poses, and camera moves. Each cut and caption follows the timing of
the spoken line.

## Make a reel

1. Paste [CHATGPT_REEL_PROMPT.md](CHATGPT_REEL_PROMPT.md) into ChatGPT with your
   true story or reporting notes.
2. Copy the JSON code block into [story.json](story.json), or save it under a
   filename of your choice.
3. Run this from the project folder after installing
   [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv run --python 3.13 render_reel.py
```

Each MP4 goes into `output/` with its slug as the filename. The first run
caches about 124 MB of files for **Omega**, the fixed Kokoro Hindi voice.
Subsequent renders can run offline once the dependencies and voice files are
cached. [Kokoro’s Hindi voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md#hindi)

## Make a multipart story

Add “Make this in parts” or “Make this in 3 parts” to your ChatGPT request.
Copy the single JSON code block into `story.json`. It contains a `parts` array
with a complete story object for each reel. The usual render command makes one
MP4 per part in order, using the same voice throughout.

To render only part 2 from that same file, run

```sh
uv run --python 3.13 render_reel.py --part 2
```

## Render the Dashrath Manjhi example

```sh
uv run --python 3.13 render_reel.py episodes/dashrath-manjhi.json
```

The [episode file](episodes/dashrath-manjhi.json) shows how `cuts` change the
picture when a particular line begins. The animation moves from the village
and the detour to Manjhi working at the ridge and the finished passage. The
source links are in its `sources` array.

## Episode controls

- Use `--check` to validate the whole file without rendering.
- Use `--preview` for a 540 × 960 render with the same narrator and cut timing.
- Use `--no-music` for narration on its own. Use `-o output/name.mp4` when
  rendering one reel to pick its filename.
- On systems other than macOS, install Noto Sans Devanagari for captions, or
  pass an installed Hindi font family with `--font`.
- `visual` is a storyboard note. The image on screen comes from the `setting`,
  `shot`, `light`, and `cast` fields. Each entry in `cuts` updates those choices
  on a later line and carries the changes forward through the scene.
