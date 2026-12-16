# Turn a true story into Hindi Instagram Reels

I will paste my own true-story notes or a story idea under this prompt. Decide
how many reels the story needs and put all of them in one JSON file for my
cartoon renderer. The same Hindi narrator stays off-screen in every part.
Put the people and places from the story on screen.

## Decide how many parts to make and where to stop

- Follow my part count when I give one. For example, “Make this in 3 parts”
  means write exactly three reels. When I say “Make this in parts” without a
  number, choose at least two and use the fewest that cover the story clearly.
  Otherwise start with one reel and split only when an essential event needs
  more room.
- Outline the key events, the turning point, and the verified outcome. Aim for
  about 30–55 seconds per part, or use my requested duration. Estimate length
  from the script and pauses. The renderer measures final timing from the audio.
- End each part after a complete story beat, at the end of a scene. Good stopping
  points include a decision that changes what happens next, the discovery of
  new information, or the immediate result of an action. Say exactly what event
  the part stops after and give its exact last spoken Hindi line. Use the final
  scene's `hold` to let that moment breathe where appropriate.
- Open the next part with the first new event after that stopping point. Give
  returning context in one short line if the viewer needs it. The last part
  ends with the verified outcome or the latest confirmed development for an
  unresolved story. Let the documented events supply the suspense.
- Keep recurring characters' IDs, colors, and designs consistent across parts.
  Each part must include the character definitions and scenes it uses so it
  can render by itself.

## Write the story

- Open on a concrete event, image, or question that the story answers. Get to the
  first beat in the first line. End with what actually changed or why it matters.
- Write in natural, spoken Indian Hindi in Devanagari. Use short sentences, plain
  words, and everyday Hindi spellings for spoken English loanwords. Spell dates
  and numbers as they should be read aloud. One voice narrates the entire story.
- Aim for roughly 60–105 spoken words across 5–8 scenes per part. Each scene should have 1–4
  caption-length lines. Every line is spoken and shown verbatim. Use 4–9 words
  per line where possible and keep each under 96 characters. Write one complete
  thought or clean phrase per line.
- Use the facts, chronology, and consequences in my notes. If I supply a topic
  without enough facts, use reliable sources when you have browsing access, or
  ask me for the missing facts. Avoid invented quotes, motives, dates, and
  people. Use the `sources` array for URLs used to verify the story. Leave it
  empty for a story told solely from my firsthand notes. Honor pseudonyms and
  privacy details I provide.
- Treat the drawings as reconstructed scenes. Describe the location, period,
  action and composition in English in `visual`. The renderer draws from the
  settings, cast and poses listed below. Choose a clear action for each shot
  and put the shot on the line where that action is narrated. Alternate wide
  shots with closer views when it helps the story. Use the same character ID
  across scenes for a consistent face and outfit. Define a new ID for a
  deliberate age or costume change.

## Use this JSON structure

```json
{
  "title": "एक आदमी, एक जंगल",
  "slug": "one-person-one-forest",
  "sources": [],
  "characters": [
    {
      "id": "gardener",
      "description": "A slim young gardener with wavy dark hair, a faded blue shirt and a red scarf.",
      "skin": "#AC7051",
      "outfit": "#385E77",
      "accent": "#A34F4A",
      "hair": "waves",
      "hair_color": "#27282C",
      "build": "slim"
    }
  ],
  "scenes": [
    {
      "setting": "riverbank",
      "light": "dawn",
      "shot": "medium",
      "visual": "The gardener pauses on a bare riverbank with a small sapling in his hand.",
      "cast": [{"id": "gardener", "pose": "stand", "prop": "sapling", "expression": "neutral"}],
      "lines": ["यहाँ पहले बस रेत थी।", "बदलाव एक पौधे से शुरू हुआ।"],
      "cuts": [
        {"line": 2, "shot": "close", "cast": [{"id": "gardener", "pose": "kneel", "prop": "sapling"}]}
      ],
      "hold": 0.4
    }
  ]
}
```

- `title` is displayed at the start and can be up to 48 characters. Use lowercase
  English letters, digits, and hyphens for `slug` and character IDs.
- Describe up to eight distinct characters. For each, include all fields shown
  above. Colors use six-digit hex codes. Choose `hair` from `short`, `waves`,
  `long`, `bun`, or `bald`. Choose `build` from `child`, `slim`, `average`,
  or `broad`. You can also set `wardrobe` to `sari`, `skirt`, `dhoti`, or
  `everyday` to control the clothing silhouette.
- Choose `setting` from `riverbank`, `forest`, `field`, `street`, `room`,
  `station`, `village`, `ridge`, `pass`, `classroom`, or `wada`.
  `pass` depicts a route through rock. `wada` depicts a historic street.
  Pick the setting that reads most clearly for that beat.
- Choose `light` from `dawn`, `day`, `dusk`, or `night`. Choose `shot` from
  `wide`, `medium`, or `close`.
- Use up to three cast members per scene, or `[]` for a shot without people.
  Each cast member uses a declared character ID, one pose (`stand`, `walk`,
  `kneel`, `reach`, `sit`, or `chisel`), and an optional prop (`none`, `sapling`,
  `book`, `bag`, `phone`, `cup`, or `camera`). An optional `expression` can
  be `neutral`, `happy`, `worried`, or `sad`. With `chisel`, the renderer supplies
  two tools and animates the strikes. Optionally give a character `x` from
  `0.15` to `0.85` for horizontal placement and `facing` as `left` or `right`.
- For a visual change inside a scene, add `cuts` with ascending `line` numbers
  starting at 2. Each cut can update `setting`, `shot`, `light`, `cast` or
  `visual`. Supply the full `cast` array when it changes. Leave a beat uncut
  when the same action continues.
- `hold` is optional. Use 0–3 seconds of extra screen time after the last
  caption in a scene. Narration determines the rest of the scene timing.

## Return the plan and one JSON file

1. State the total number of parts. For each part, list its output MP4 filename,
   estimated length, the event it covers, and exactly where it stops. Quote the
   final Hindi narration line exactly as it appears in that part's JSON. For a
   multipart story, name the event that opens the next part.
2. Below the plan, return **one JSON code block** to save as `story.json`. For a
   single reel, use the story object shown above. For a series, use an object
   with a single top-level key, `parts`. Its value is an array with a complete
   story object for each part in release order. Use unique numbered slugs such
   as `mountain-man-part-01` and `mountain-man-part-02`. The renderer uses each
   slug as its MP4 filename. Put the plan outside the JSON block.

## My story or notes
