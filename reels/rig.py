"""Grounded 2D character poses and the illustrated character sprites."""

from dataclasses import dataclass
from math import cos, exp, hypot, pi, sin, sqrt, tau

from PIL import Image, ImageColor, ImageOps

from render_cartoon import Canvas, bezier

ANCHOR_X = 160
GROUND_Y = 310
ANKLE_Y = GROUND_Y - 8
CHISEL_PERIOD = 1.28
CHISEL_IMPACT = .68
STANCE = .62
STRIDE = 38
WALK_TRAVEL_PER_CYCLE = STRIDE / STANCE


def shade(color, tint, amount):
    color = ImageColor.getrgb(color) if isinstance(color, str) else color
    tint = ImageColor.getrgb(tint) if isinstance(tint, str) else tint
    return tuple(round(a + (b - a) * amount) for a, b in zip(color, tint))


@dataclass(frozen=True)
class Leg:
    hip: tuple[float, float]
    knee: tuple[float, float]
    ankle: tuple[float, float]


def posed_leg(hip, ankle, upper=65, lower=68):
    """Solve the two connected bones with the knee facing toward the toe."""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    distance = hypot(dx, dy)
    ux, uy = dx / distance, dy / distance
    distance = min(distance, upper + lower)
    along = (upper * upper - lower * lower + distance * distance) / (2 * distance)
    bend = sqrt(max(0, upper * upper - along * along))
    knee = (hip[0] + ux * along + uy * bend, hip[1] + uy * along - ux * bend)
    return Leg(hip, knee, (hip[0] + ux * distance, hip[1] + uy * distance))


def step_ankle(phase):
    """The stance foot moves back at the same rate the figure moves forward."""
    phase %= 1
    if phase < STANCE:
        return STRIDE * (.5 - phase / STANCE), ANKLE_Y
    swing = (phase - STANCE) / (1 - STANCE)
    glide = swing * swing * (3 - 2 * swing)
    return STRIDE * (glide - .5), ANKLE_Y - 19 * sin(pi * swing) ** 2


def leg_pose(pose, phase, half_hip):
    x = ANCHOR_X
    if pose == "sit":
        hip = 263
        return hip, (
            Leg((x - 14, hip), (x - 40, 288), (x + 10, ANKLE_Y)),
            Leg((x + 14, hip), (x + 43, 287), (x - 9, ANKLE_Y)),
        )
    if pose == "kneel":
        hip = 231
        return hip, (
            Leg((x - 12, hip), (x - 12, 301), (x - 62, ANKLE_Y)),
            Leg((x + 12, hip), (x + 49, 251), (x + 42, ANKLE_Y)),
        )
    if pose == "walk":
        feet = (step_ankle(phase + .5), step_ankle(phase))
        reach = max(abs(dx) for dx, _ in feet)
        # Set the pelvis height from the stride so the loaded leg stays extended.
        hip = ANKLE_Y - sqrt(132.5 ** 2 - reach * reach)
        legs = []
        for side, (dx, y) in zip((-1, 1), feet):
            root = x + side * 8
            legs.append(posed_leg((root, hip), (root + dx, y)))
        return hip, tuple(legs)

    # Standing uses nearly vertical bones, with a wider solid base for chiseling.
    hip = 170
    spread = 10 if pose == "chisel" else 3
    legs = []
    for side in (-1, 1):
        root = x + side * half_hip
        ankle = (root + side * spread, ANKLE_Y)
        knee = (root + side * spread * .46, 235)
        legs.append(Leg((root, hip), knee, ankle))
    return hip, tuple(legs)


def silhouette(art, curves, fill, edge=None, width=1):
    boundary = [point for curve in curves for point in bezier(curve, 12)]
    art.polygon(boundary, fill)
    if edge is not None:
        art.line([*boundary, boundary[0]], edge, width)


def tapered_limb(art, a, b, start_radius, end_radius, color, ink):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    points = [(a[0] + nx * start_radius, a[1] + ny * start_radius),
              (b[0] + nx * end_radius, b[1] + ny * end_radius),
              (b[0] - nx * end_radius, b[1] - ny * end_radius),
              (a[0] - nx * start_radius, a[1] - ny * start_radius)]
    art.polygon(points, color)
    art.line(points[:2], ink, 1.2)
    art.line(points[2:], ink, 1.2)


def foot(art, ankle, color, ink, backward=False):
    x, y = ankle
    direction = -1 if backward else 1
    shape = [(x - 5 * direction, y - 4), (x + 4 * direction, y - 4),
             (x + 12 * direction, y + 2), (x + 17 * direction, y + 4),
             (x + 16 * direction, y + 8), (x - 7 * direction, y + 8),
             (x - 8 * direction, y + 3)]
    art.polygon(shape, color)
    art.line([*shape, shape[0]], ink, 1.2)
    art.line([(x - 5 * direction, y + 7), (x + 15 * direction, y + 7)], ink, 2)
    art.line([(x + 4 * direction, y - 2), (x + 9 * direction, y + 5)], ink, 1.9)


def draw_leg(art, leg, wide, cloth, light, sandal, ink, backward=False):
    tapered_limb(art, leg.hip, leg.knee, wide, wide * .73, cloth, ink)
    art.oval(*leg.knee, wide * .72, wide * .71, cloth)
    tapered_limb(art, leg.knee, leg.ankle, wide * .72, wide * .46, cloth, ink)
    sx = leg.knee[0] * .6 + leg.ankle[0] * .4
    sy = leg.knee[1] * .6 + leg.ankle[1] * .4
    art.line([(leg.hip[0] + 4, leg.hip[1] + 8),
              (leg.knee[0] + 3, leg.knee[1]), (sx + 2, sy)], light, 1.4)
    foot(art, leg.ankle, sandal, ink, backward)


def draped_skirt(art, x, hip, legs, pose, cloth, accent, ink):
    seated = pose == "sit"
    kneeling = pose == "kneel"
    if seated:
        hem = [(x - 50, 297), (x - 33, 305), (x + 26, 306), (x + 49, 298)]
    elif kneeling:
        hem = [(x - 56, 296), (x - 25, 303), (x + 23, 288), (x + 53, 274)]
    else:
        back, front = sorted((leg.ankle for leg in legs))
        hem = [(back[0] - 11, back[1] - 7), (x - 9, max(back[1], front[1]) - 4),
               (x + 10, max(back[1], front[1]) - 4), (front[0] + 13, front[1] - 8)]
    left, right = (x - 23, hip - 8), (x + 24, hip - 9)
    silhouette(art, [
        (left, (x - 23, hip + 18), (hem[0][0] + 6, hem[0][1] - 24), hem[0]),
        (hem[0], hem[1], hem[2], hem[3]),
        (hem[3], (hem[3][0] - 14, hem[3][1] - 31), (x + 25, hip + 23), right),
        (right, (x + 11, hip - 14), (x - 11, hip - 11), left),
    ], cloth, ink, 1.1)
    art.curve((hem[0], hem[1], hem[2], hem[3]), accent, 3.5)
    for offset in (-13, -3, 8, 17):
        end = (x + offset * (1.4 if seated else 1.1), hem[1][1] - 7)
        art.curve(((x + offset * .46, hip + 1), (x + offset, hip + 19),
                   (end[0] - 5, end[1] - 10), end), shade(cloth, ink, .29), 1.4)


def book(art, x, y, accent, ink, opened):
    if opened:
        art.polygon([(x - 18, y - 10), (x, y - 5), (x + 18, y - 10),
                     (x + 19, y + 7), (x, y + 12), (x - 19, y + 7)], ink)
        art.polygon([(x - 16, y - 10), (x, y - 5), (x + 17, y - 10),
                     (x + 17, y + 5), (x, y + 10), (x - 16, y + 5)], "#F0DBAE")
        art.line([(x, y - 5), (x, y + 9)], shade(accent, ink, .35), 1)
        for i in (0, 4):
            art.line([(x - 13, y - 4 + i), (x - 3, y - 1 + i)], "#BC9B70", .8)
            art.line([(x + 3, y - 1 + i), (x + 13, y - 4 + i)], "#BC9B70", .8)
    else:
        art.polygon([(x - 11, y - 15), (x + 9, y - 17), (x + 13, y + 12),
                     (x - 9, y + 16)], ink)
        art.polygon([(x - 9, y - 13), (x + 7, y - 15), (x + 11, y + 10),
                     (x - 7, y + 14)], accent)
        art.line([(x - 6, y + 13), (x + 10, y + 10)], "#F0DBAE", 2)


def draw_prop(art, name, x, y, ink, accent, opened=False):
    if name == "book":
        book(art, x, y, accent, ink, opened)
    elif name == "sapling":
        art.line([(x, y + 15), (x - 2, y - 20), (x + 4, y - 38)], "#47604A", 2.5)
        for dx, dy, fill in ((-10, -9, "#6A9157"), (9, -20, "#7BA269"), (-6, -30, "#9CAA62")):
            art.oval(x + dx, y + dy, 9, 4, fill, "#4F754E")
        art.oval(x, y + 16, 8, 3, "#6D4D39")
    elif name in ("phone", "camera", "bag", "cup"):
        w, h = {"phone": (7, 12), "camera": (13, 9), "bag": (14, 17), "cup": (9, 10)}[name]
        art.box((x - w, y - h, x + w, y + h), 3, shade(accent, ink, .38), ink, 1.4)
        if name == "camera":
            art.oval(x, y, 6, 6, "#768C93", ink, 1.4)
        elif name == "cup":
            art.oval(x, y - h + 1, w, 2.5, "#604438", ink)
            art.curve(((x + w, y - 4), (x + w + 8, y - 6),
                       (x + w + 8, y + 6), (x + w, y + 5)), ink, 1.8)
        elif name == "bag":
            art.curve(((x - 8, y - h), (x - 7, y - h - 11),
                       (x + 7, y - h - 11), (x + 8, y - h)), ink, 2)


def face(art, x, y, character, expression, blink, ink, skin, skin_shadow):
    hair = character["hair_color"]
    style = character["hair"]
    if style in ("bun", "long"):
        art.oval(x - 21, y + (10 if style == "bun" else 22), 14,
                 13 if style == "bun" else 30, hair, ink, 1.2)
    if style != "bald":
        art.oval(x, y - 5, 26, 28, hair, ink, 1)
    cheek = shade(skin, "#EDB382", .21)
    silhouette(art, [
        ((x - 22, y - 7), (x - 21, y - 30), (x + 11, y - 34), (x + 23, y - 14)),
        ((x + 23, y - 14), (x + 25, y + 1), (x + 22, y + 17), (x + 12, y + 24)),
        ((x + 12, y + 24), (x + 5, y + 32), (x - 17, y + 23), (x - 22, y + 7)),
        ((x - 22, y + 7), (x - 24, y + 3), (x - 23, y - 3), (x - 22, y - 7)),
    ], skin, ink, 1.25)
    art.oval(x - 21, y + 3, 4.7, 7.5, skin, ink, 1)
    art.curve(((x - 23, y + 2), (x - 19, y - 1), (x - 18, y + 3), (x - 20, y + 7)),
              skin_shadow, 1)
    art.curve(((x - 15, y + 14), (x - 9, y + 24), (x + 1, y + 26), (x + 9, y + 23)),
              skin_shadow, 2)
    if style != "bald":
        art.polygon([(x - 23, y + 1), (x - 25, y - 16), (x - 13, y - 28),
                     (x + 4, y - 30), (x + 19, y - 24), (x + 24, y - 12),
                     (x + 14, y - 15), (x + 7, y - 21), (x - 6, y - 15), (x - 17, y - 5)], hair)
        for offset in (-4, 0, 4):
            art.curve(((x - 20, y - 12 + offset), (x - 11, y - 23 + offset),
                       (x - 1, y - 25 + offset), (x + 8, y - 24 + offset)),
                      shade(hair, "#AF9478", .30), .85)
        if style == "waves":
            for dx, dy in ((-17, -25), (-7, -30), (5, -30), (16, -24)):
                art.oval(x + dx, y + dy, 7, 6, hair)
    if character.get("wardrobe") == "sari":
        art.oval(x + 8, y - 11, 1.8, 1.8, "#9F4540")
        art.oval(x - 21, y + 9, 2.2, 2.4, "#D5AD61")
    left, right = {"neutral": (-9, -10), "happy": (-8, -10),
                   "worried": (-8, -12), "sad": (-6, -10)}[expression]
    for dx in (-6, 15):
        a, b = (left, right) if dx < 0 else (right, left)
        art.line([(x + dx - 4, y + a), (x + dx + 4, y + b)], ink, 1.1)
        eye = [(x + dx - 4, y), (x + dx + 4, y)]
        if blink:
            art.line(eye, ink, 1.1)
        else:
            art.oval(x + dx, y, 4, 2.5, "#F0D8B9")
            art.oval(x + dx + 1, y, 1.8, 2.2, ink)
            art.line([(eye[0][0], y - 1), (eye[1][0], y - 1)], ink, .85)
    art.oval(x - 10, y + 9, 6, 3, cheek)
    art.line([(x + 8, y + 1), (x + 11, y + 9), (x + 7, y + 10)], skin_shadow, 1.15)
    lip = {"neutral": 17, "happy": 20, "worried": 16, "sad": 13}[expression]
    art.curve(((x + 2, y + 16), (x + 7, y + lip),
               (x + 11, y + lip), (x + 16, y + 15)), shade(ink, skin, .24), 1.25)


def actor_image(character, actor, looking_left, phase, blink):
    image = Image.new("RGBA", (ANCHOR_X * 4, 662))
    art = Canvas(image)
    skin, outfit, accent = (character[key] for key in ("skin", "outfit", "accent"))
    ink = shade(character["hair_color"], "#222B2F", .65)
    skin_shadow = shade(skin, "#5B3A41", .35)
    wardrobe = character.get("wardrobe", "everyday")
    pose = actor["pose"]
    half = {"child": 22, "slim": 25, "average": 29, "broad": 34}[character["build"]]
    hip, legs = leg_pose(pose, phase, half * .57)
    x = ANCHOR_X
    torso = hip - 70
    head = torso - 31
    shift = 5 if pose in ("walk", "chisel") else 0
    base_cloth = outfit if wardrobe in ("sari", "dhoti") else shade(outfit, "#253944", .66)
    for i, leg in enumerate(legs):
        cloth = shade(base_cloth, ink, .26 if i == 0 else .10)
        draw_leg(art, leg, 13 if wardrobe == "dhoti" else 10.5,
                 cloth, shade(cloth, "#E9BA81", .31), skin_shadow, ink,
                 backward=pose == "kneel" and i == 0)
    if wardrobe in ("sari", "skirt"):
        draped_skirt(art, x, hip, legs, pose, shade(outfit, ink, .11), accent, ink)

    shoulder_y = torso + 5
    strike = exp(-((phase - CHISEL_IMPACT / CHISEL_PERIOD) / .15) ** 2)
    swing = sin(tau * phase)
    front_elbow, front_hand = {
        "stand": ((half + 8, 34), (half + 4, 65)),
        "walk": ((half + 7 - 8 * swing, 35), (half + 6 - 20 * swing, 66)),
        "kneel": ((half + 8, 33), (half + 27, 62)),
        "reach": ((half + 15, 31), (half + 42, 20)),
        "sit": ((half + 7, 33), (half + 10, 60)),
        "chisel": ((half + 16, 26 + 12 * strike), (half + 34 - 2 * strike, 9 + 34 * strike)),
    }[pose]
    prop = actor.get("prop", "none")
    open_book = pose in ("sit", "kneel") and prop == "book"
    if prop == "book" and pose in ("stand", "walk"):
        front_elbow, front_hand = (half + 8, 39), (13, 48)
    if open_book:
        front_elbow, front_hand = (half + 6, 43), (23, 63)

    far_elbow = (x - half - 6, torso + 35)
    far_hand = (x - half + 2 + (13 * swing if pose == "walk" else 0), torso + 64)
    if open_book:
        far_elbow, far_hand = (x - half - 5, torso + 44), (x - 8, torso + 63)
    if pose == "chisel":
        far_elbow, far_hand = (x + half + 13, torso + 57), (x + half + 48, torso + 59)
    near_elbow = (x + front_elbow[0], torso + front_elbow[1])
    near_hand = (x + front_hand[0], torso + front_hand[1])

    def draw_arm(shoulder, elbow, hand, far=False):
        sleeve = shade(outfit, ink, .28 if far else .12)
        tone = skin_shadow if far else skin
        tapered_limb(art, shoulder, elbow, 9.5, 7.4, sleeve, ink)
        art.oval(*elbow, 7.1, 7.1, sleeve)
        tapered_limb(art, elbow, hand, 6.7, 4.6, tone, ink)
        art.oval(*hand, 5.4, 5.1, tone, ink, .85)
        art.line([(hand[0] + 1, hand[1] - 1), (hand[0] + 4, hand[1] + 2)], skin_shadow, .7)

    far_shoulder = x - half + 6, shoulder_y
    if pose != "chisel":
        draw_arm(far_shoulder, far_elbow, far_hand, True)

    art.box((x - 8 + shift, head + 17, x + 9 + shift, torso + 10), 6, skin_shadow)
    shoulder_l, shoulder_r = (x - half, shoulder_y), (x + half, shoulder_y + 1)
    waist_r, waist_l = (x + half * .73, hip + 8), (x - half * .75, hip + 8)
    silhouette(art, [
        (shoulder_l, (x - half + 8, torso - 6), (x + half - 8, torso - 9), shoulder_r),
        (shoulder_r, (x + half + 3, torso + 22), (x + half * .64, hip - 17), waist_r),
        (waist_r, (x + 8, hip + 13), (x - 9, hip + 12), waist_l),
        (waist_l, (x - half * .63, hip - 12), (x - half - 3, torso + 18), shoulder_l),
    ], outfit, ink, 1.4)
    art.curve(((x - 10, torso + 4), (x - 7, torso + 14),
               (x + 6, torso + 15), (x + 12, torso + 4)), shade(outfit, ink, .48), 1.2)
    art.curve(((x - half + 5, torso + 14), (x - half + 14, torso + 34),
               (x - half + 8, hip - 11), (x - half + 10, hip + 4)), shade(outfit, "#EFC68E", .25), 2)
    drape_top = (x - half + 5, torso + 2)
    drape_end = (x + half - 6, hip + 5)
    if wardrobe == "sari":
        outer = (drape_top, (x - 20, torso + 28), (x + 4, hip - 2), drape_end)
        inner = (drape_end, (x + 20, hip - 13), (x - 2, torso + 8), (x - 7, torso - 2))
        silhouette(art, [outer, inner], shade(outfit, "#9EAFAF", .27))
        art.curve(outer, accent, 3)
        art.curve(inner, shade(accent, outfit, .37), 1.2)
        art.curve(((x - 17, torso + 10), (x - 13, torso + 25),
                   (x + 4, torso + 39), (x + 15, hip - 6)), shade(outfit, ink, .31), 1)
    else:
        art.polygon([drape_top, (x - half + 14, torso + 2),
                     (x + half - 3, hip - 6), drape_end,
                     (x + half - 13, hip + 6), (x - 10, torso + 24)], accent)
        art.line([(x - half + 8, torso + 7), (x - 7, torso + 29), drape_end],
                 shade(accent, "#FFE1A6", .54), 1.35)
    if pose == "chisel":
        draw_arm((x - 12, shoulder_y + 6), far_elbow, far_hand, True)
    draw_arm((x + half - 6, shoulder_y + 2), near_elbow, near_hand)
    if prop != "none":
        px, py = ((x + 7, torso + 64) if open_book else (near_hand[0] + 7, near_hand[1] - 3))
        draw_prop(art, prop, px, py, ink, accent, open_book)
    if pose == "chisel":
        fx, fy = far_hand
        art.line([(fx - 9, fy - 4), (fx + 17, fy + 2)], "#8B938C", 4.5)
        hx, hy = near_hand
        angle = -1.12 + 2.09 * strike
        head_x, head_y = hx + 24 * cos(angle), hy + 24 * sin(angle)
        art.line([(hx - 4, hy + 2), (head_x, head_y)], "#926F4C", 4.5)
        u, v = 8 * sin(angle), 8 * cos(angle)
        art.line([(head_x - u, head_y + v), (head_x + u, head_y - v)], ink, 9)
        art.line([(head_x - u, head_y + v), (head_x + u, head_y - v)], "#788887", 6)

    face(art, x + shift, head, character, actor.get("expression", "neutral"),
         blink, ink, skin, skin_shadow)
    return ImageOps.mirror(image) if looking_left else image
