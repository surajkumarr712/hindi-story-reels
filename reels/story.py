"""Read and validate the one-file reel format."""

import json
import re
from urllib.parse import urlsplit

SETTINGS = ("riverbank", "forest", "field", "street", "room", "station",
            "village", "ridge", "pass", "classroom", "wada")
LIGHT = ("dawn", "day", "dusk", "night")
SHOTS = ("wide", "medium", "close")
POSES = ("stand", "walk", "kneel", "reach", "sit", "chisel")
PROPS = ("none", "sapling", "book", "bag", "phone", "cup", "camera")
EXPRESSIONS = ("neutral", "happy", "worried", "sad")
HAIR = ("short", "waves", "long", "bun", "bald")
BUILDS = ("child", "slim", "average", "broad")
WARDROBES = ("everyday", "sari", "skirt", "dhoti")
PICTURE_FIELDS = ("setting", "light", "shot", "visual", "cast")


def object_fields(value, where, required, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be an object.")
    missing = set(required) - value.keys()
    extras = value.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"{where} is missing {', '.join(sorted(missing))}.")
    if extras:
        raise ValueError(f"{where} has unknown fields: {', '.join(sorted(extras))}.")


def string(value, where, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{where} must be 1–{limit} characters.")
    if any(ord(char) < 32 for char in value):
        raise ValueError(f"{where} must be on one line.")


def sequence(value, where, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{where} must contain {minimum}–{maximum} items.")


def choice(value, where, choices):
    if value not in choices:
        raise ValueError(f"{where} must be one of {', '.join(choices)}.")


def slug(value, where):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError(f"{where} must use lowercase letters, digits and single hyphens.")
    string(value, where, 64)


def check_picture(picture, where, ids):
    choice(picture["setting"], f"{where}.setting", SETTINGS)
    choice(picture["light"], f"{where}.light", LIGHT)
    choice(picture["shot"], f"{where}.shot", SHOTS)
    string(picture["visual"], f"{where}.visual", 850)
    sequence(picture["cast"], f"{where}.cast", 0, 3)
    present = set()
    for position, actor in enumerate(picture["cast"], 1):
        actor_where = f"{where}.cast item {position}"
        object_fields(actor, actor_where, ("id", "pose"), ("prop", "expression", "x", "facing"))
        slug(actor["id"], f"{actor_where}.id")
        if actor["id"] not in ids or actor["id"] in present:
            raise ValueError(f"{actor_where} must use a declared ID once per picture.")
        present.add(actor["id"])
        choice(actor["pose"], f"{actor_where}.pose", POSES)
        choice(actor.get("prop", "none"), f"{actor_where}.prop", PROPS)
        choice(actor.get("expression", "neutral"), f"{actor_where}.expression", EXPRESSIONS)
        if "facing" in actor:
            choice(actor["facing"], f"{actor_where}.facing", ("left", "right"))
        if "x" in actor and (type(actor["x"]) not in (int, float) or not .15 <= actor["x"] <= .85):
            raise ValueError(f"{actor_where}.x must be a number from 0.15 to 0.85.")


def picture_cuts(scene):
    picture = {key: scene[key] for key in PICTURE_FIELDS}
    yield 1, picture
    for cut in scene.get("cuts", ()):
        picture = {**picture, **{key: cut[key] for key in PICTURE_FIELDS if key in cut}}
        yield cut["line"], picture


def read_document(path):
    raw = path.read_text(encoding="utf-8-sig").strip()
    fenced = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", raw, re.S | re.I)
    return json.loads(fenced[1] if fenced else raw)


def read_story(path):
    return validate_story(read_document(path))


def read_parts(path):
    document = read_document(path)
    if not isinstance(document, dict) or "parts" not in document:
        return [validate_story(document)]

    object_fields(document, "Series", ("parts",))
    parts = document["parts"]
    if not isinstance(parts, list) or not parts:
        raise ValueError("Series.parts must be a nonempty list of stories.")
    slugs = set()
    for index, part in enumerate(parts, 1):
        try:
            validate_story(part)
        except ValueError as error:
            raise ValueError(f"Part {index}. {error}") from error
        name = part["slug"]
        if name in slugs:
            raise ValueError(f"Part {index} repeats the output slug {name}.")
        slugs.add(name)
    return parts


def validate_story(story):
    object_fields(story, "Story", ("title", "slug", "characters", "scenes"), ("sources",))
    string(story["title"], "title", 48)
    slug(story["slug"], "slug")
    characters = story["characters"]
    sequence(characters, "characters", 0, 8)
    ids = set()
    for index, character in enumerate(characters, 1):
        where = f"Character {index}"
        object_fields(character, where, ("id", "description", "skin", "outfit", "accent",
                                         "hair", "hair_color", "build"), ("wardrobe",))
        character_id = character["id"]
        slug(character_id, f"{where}.id")
        if character_id in ids:
            raise ValueError(f"{where} repeats the character ID {character_id}.")
        ids.add(character_id)
        string(character["description"], f"{where}.description", 450)
        for key in ("skin", "outfit", "accent", "hair_color"):
            color = character[key]
            if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValueError(f"{where}.{key} must be a color like #B56F4B.")
        choice(character["hair"], f"{where}.hair", HAIR)
        choice(character["build"], f"{where}.build", BUILDS)
        choice(character.get("wardrobe", "everyday"), f"{where}.wardrobe", WARDROBES)

    sequence(story["scenes"], "scenes", 1, 14)
    for index, scene in enumerate(story["scenes"], 1):
        where = f"Scene {index}"
        object_fields(scene, where, (*PICTURE_FIELDS, "lines"), ("hold", "cuts"))
        sequence(scene["lines"], f"{where}.lines", 1, 4)
        for number, line in enumerate(scene["lines"], 1):
            string(line, f"{where}.lines item {number}", 96)
        cuts = scene.get("cuts", [])
        sequence(cuts, f"{where}.cuts", 0, len(scene["lines"]) - 1)
        previous_line = 1
        for cut in cuts:
            object_fields(cut, f"{where} cut", ("line",), PICTURE_FIELDS)
            line = cut["line"]
            if type(line) is not int or not previous_line < line <= len(scene["lines"]):
                raise ValueError(f"{where}.cuts must use ascending line numbers after line 1.")
            if len(cut) == 1:
                raise ValueError(f"{where} cut at line {line} needs a picture change.")
            previous_line = line
        for line, picture in picture_cuts(scene):
            check_picture(picture, where if line == 1 else f"{where} cut at line {line}", ids)
        hold = scene.get("hold", 0.35)
        if type(hold) not in (int, float) or not 0 <= hold <= 3:
            raise ValueError(f"{where}.hold must be a number from 0 to 3 seconds.")

    sources = story.get("sources", [])
    sequence(sources, "sources", 0, 15)
    for index, source in enumerate(sources, 1):
        string(source, f"Source {index}", 2048)
        url = urlsplit(source)
        if url.scheme not in ("http", "https") or not url.netloc:
            raise ValueError(f"Source {index} must be a full HTTP(S) link.")
    return story
