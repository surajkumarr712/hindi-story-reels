"""Illustrate a storyboard using reusable, original cartoon artwork."""

from functools import lru_cache
from math import sin
from random import Random

from PIL import Image, ImageDraw, ImageFilter

from render_cartoon import Canvas
from reels.rig import (ANCHOR_X, CHISEL_IMPACT, CHISEL_PERIOD, GROUND_Y,
                       WALK_TRAVEL_PER_CYCLE, actor_image, shade)

WIDTH, HEIGHT = 540, 960
SIZE = WIDTH * 2, HEIGHT * 2
PALETTES = {
    # Sky, horizon, light, distant vegetation, water, earth, foliage, ink.
    "dawn": ("#385678", "#EBB384", "#FFDE9E", "#667D6B", "#667F8B", "#9B7456", "#526B50", "#202D35"),
    "day": ("#486F79", "#DADEAF", "#FFF0BA", "#78937C", "#6F9D98", "#A88A5D", "#4D7255", "#213D3A"),
    "dusk": ("#494667", "#DD987D", "#FFC886", "#776979", "#677483", "#8D6358", "#4D6057", "#29283C"),
    "night": ("#192743", "#677385", "#DCE1B4", "#414E66", "#395970", "#555362", "#334D4E", "#1A2638"),
}


def gradient(art, start, end, y0, y1):
    for y in range(y0, y1):
        art.draw.rectangle(art.scaled((0, y, WIDTH, y + 1)),
                           fill=shade(start, end, (y - y0) / (y1 - y0)))


def tree(art, rng, x, y, size, trunk, leaves):
    art.polygon([(x - size * .08, y), (x - size * .03, y - size * .75),
                 (x + size * .04, y - size * .82), (x + size * .08, y)], trunk)
    for side in (-1, 1):
        art.line([(x, y - size * .42), (x + side * size * .22, y - size * .73)],
                 trunk, size * .035)
    for _ in range(13):
        cx = x + rng.uniform(-.42, .42) * size
        cy = y - rng.uniform(.56, 1.02) * size
        rx = rng.uniform(.12, .34) * size
        color = shade(leaves, rng.choice(("#FBDC9E", "#0C2530")), rng.uniform(0, .27))
        art.oval(cx, cy, rx, rx * rng.uniform(.56, .88), color)


def blades(art, rng, ground, ink, count, start):
    for _ in range(count):
        x, y = rng.uniform(0, WIDTH), rng.uniform(start, HEIGHT)
        length = rng.uniform(5, 15) * (1 + (y - start) / 420)
        color = shade(ground, ink, rng.uniform(.12, .55))
        for angle in (-.7, .2, .88):
            art.curve([(x, y), (x, y - length * .4), (x + angle * length / 2, y - length * .8),
                       (x + angle * length, y - length)], color, 1.15)


def landscape(art, rng, setting, colors):
    sky, horizon, sun, distant, water, earth, leaves, ink = colors
    gradient(art, sky, horizon, 0, 640)
    art.oval(384, 332, 46, 46, shade(horizon, sun, .40))
    art.oval(384, 332, 33, 33, sun)
    for _ in range(22):
        x, y = rng.uniform(-60, WIDTH), rng.uniform(160, 440)
        width = rng.uniform(14, 74)
        art.oval(x, y, width, rng.uniform(1, 6), shade(shade(sky, horizon, y / 640), sun, .20))
    for ridge_y, drop, color in ((485, 93, shade(distant, horizon, .35)),
                                 (523, 70, distant)):
        ridge = [(x, ridge_y - rng.uniform(.14, 1) * drop) for x in range(-40, 610, 75)]
        art.polygon([*ridge, (WIDTH, 657), (0, 657)], color)
    if setting == "riverbank":
        gradient(art, water, shade(water, ink, .35), 525, 745)
        for _ in range(52):
            x, y = rng.uniform(0, WIDTH), rng.uniform(527, 730)
            art.line([(x, y), (x + rng.uniform(8, 68), y)], shade(water, sun, rng.uniform(.1, .51)))
        art.polygon([(0, 715), (90, 685), (185, 650), (310, 626), (540, 642),
                     (540, 960), (0, 960)], earth)
        art.line([(0, 715), (90, 685), (185, 650), (310, 626), (540, 642)],
                 shade(earth, sun, .46), 3)
    else:
        field = shade(earth, leaves, .65)
        gradient(art, field, shade(field, ink, .52), 539, HEIGHT)
        if setting == "forest":
            for y, count, size in ((540, 12, 158), (583, 9, 245), (685, 5, 324)):
                for i in range(count):
                    x = i * WIDTH / (count - 1) + rng.uniform(-38, 38)
                    tree(art, rng, x, y + rng.uniform(-18, 18), size * rng.uniform(.81, 1.22),
                         shade(earth, ink, .65), shade(leaves, ink, (y - 520) / 430))
        else:
            for x in (68, 433, 518):
                tree(art, rng, x, 559, rng.uniform(80, 141), ink, distant)
        earth = field
    blades(art, rng, earth, ink, 155 if setting == "forest" else 100,
           650 if setting == "riverbank" else 566)
    for _ in range(18):
        x, y = rng.uniform(0, WIDTH), rng.uniform(705, HEIGHT)
        art.oval(x, y, rng.uniform(2, 8), rng.uniform(1, 2), shade(earth, sun, .30))


def architecture(art, rng, setting, colors):
    sky, horizon, sun, distant, water, earth, leaves, ink = colors
    gradient(art, sky, horizon, 0, 650)
    if setting == "room":
        gradient(art, shade(sky, ink, .34), shade(earth, horizon, .3), 0, 632)
        art.box((52, 270, 285, 565), 5, shade(ink, earth, .26))
        art.box((63, 281, 274, 550), 2, shade(horizon, sun, .38))
        art.line([(170, 281), (170, 550)], earth, 7)
        art.line([(63, 411), (274, 411)], earth, 7)
        gradient(art, shade(earth, ink, .16), shade(earth, ink, .64), 632, HEIGHT)
        art.polygon([(293, 632), (470, 632), (540, 900), (325, 820)], shade(earth, sun, .14))
        for y in range(642, HEIGHT, 42):
            art.line([(0, y), (540, y + (y - 640) * .06)], shade(earth, ink, .2), 2)
        art.box((370, 416, 540, 617), 7, shade(earth, ink, .45))
        art.box((380, 432, 534, 500), 3, shade(earth, ink, .17))
        art.line([(440, 468), (476, 468)], sun, 3)
        return
    x = -55
    while x < WIDTH:
        width, top = rng.randint(72, 145), rng.randint(325, 490)
        wall = shade(distant, earth, rng.uniform(.14, .68))
        art.box((x, top, x + width, 666), 2, wall)
        art.polygon([(x - 9, top + 4), (x + width * .42, top - 35),
                     (x + width + 8, top + 4)], shade(wall, ink, .6))
        for wx in range(x + 12, x + width - 20, 35):
            art.box((wx, top + 34, wx + 19, top + 66), 2, shade(wall, ink, .61))
            art.line([(wx + 9, top + 34), (wx + 9, top + 66)], shade(wall, sun, .24))
        art.box((x + 22, 562, x + width - 16, 667), 5, shade(wall, ink, .42))
        x += width + rng.randint(4, 16)
    gradient(art, shade(earth, ink, .35), ink, 666, HEIGHT)
    if setting == "station":
        carriage = shade(water, ink, .25)
        art.box((-30, 439, 524, 658), 31, carriage, ink, 3)
        art.box((-14, 578, 520, 592), 3, shade(sun, earth, .42))
        for x in range(5, 490, 85):
            art.box((x, 475, x + 59, 544), 7, shade(carriage, ink, .7))
            art.line([(x + 7, 486), (x + 40, 486)], shade(water, sun, .52), 2)
        art.line([(0, 665), (540, 699)], sun, 5)
    else:
        art.line([(0, 686), (540, 651)], shade(earth, sun, .36), 6)
        for x in range(60, WIDTH, 150):
            art.line([(x, 684), (x, 438), (x + 25, 433)], ink, 4)
            art.oval(x + 26, 437, 12, 5, sun)


def wood_frame(art, bounds, wood, dark, lit):
    left, top, right, bottom = bounds
    art.box(bounds, 3, dark)
    art.box((left + 4, top + 3, right - 4, bottom - 4), 2, wood)
    art.line([(left + 5, bottom - 5), (left + 5, top + 4), (right - 5, top + 4)], lit, 1.4)


def classroom(art, rng, colors):
    sky, horizon, sun, _, _, earth, _, ink = colors
    warm = shade("#B48861", horizon, .23)
    deep = shade("#293D3D", sky, .20)
    timber = shade("#634439", ink, .16)
    edge = shade(timber, ink, .54)
    trim = shade(timber, sun, .42)
    floor = shade("#917660", earth, .29)
    gradient(art, deep, warm, 0, 656)
    for _ in range(600):
        x, y = rng.uniform(0, WIDTH), rng.uniform(95, 655)
        wall = shade(deep, warm, y / 655)
        art.line([(x, y), (x + rng.uniform(1, 16), y + rng.uniform(-2, 2))],
                 shade(wall, rng.choice((sun, ink)), rng.uniform(.02, .13)), rng.uniform(.5, 1.4))
    for y in (182, 262):
        art.polygon([(0, y + 22), (540, y - 20), (540, y - 3), (0, y + 46)], edge)
        art.line([(0, y + 45), (540, y - 1)], shade(timber, warm, .45), 2)
    art.polygon([(0, 631), (540, 597), (540, 641), (0, 672)], shade(warm, deep, .43))
    art.line([(0, 637), (540, 604)], shade(warm, sun, .35), 2)
    gradient(art, floor, shade(floor, ink, .61), 653, HEIGHT)
    for foot in (-700, -300, -30, 174, 377, 520, 720, 1000):
        top = 300 + (foot - 300) * (653 - 582) / (990 - 582)
        art.line([(top, 653), (foot, 990)], shade(floor, ink, .31), 2.5)
    for row in (660, 682, 711, 747, 788, 842, 900):
        art.line([(0, row + 21), (540, row - 15)], shade(floor, ink, .36), 2.2)
    art.polygon([(382, 609), (488, 597), (540, 749), (420, 735), (191, 795), (276, 679)],
                shade(floor, sun, .35))
    for offset in (0, 34, 68):
        art.line([(391 + offset, 609), (277 + offset * 2, 780 - offset * .36)],
                 shade(floor, ink, .25), 2)

    # Thick plaster reveals and carved wood make the window read as part of the set.
    art.box((354, 293, 496, 602), 53, shade(warm, deep, .54))
    art.box((365, 304, 486, 590), 42, edge)
    art.box((374, 314, 477, 577), 36, shade(horizon, sun, .64))
    art.polygon([(375, 515), (402, 490), (445, 511), (476, 492),
                 (476, 570), (376, 570)], shade(horizon, "#6E8465", .67))
    for y in (423, 472, 521):
        art.line([(375, y), (476, y)], timber, 4)
    for x in (400, 425, 452):
        art.line([(x, 350), (x, 576)], timber, 4)
    art.box((347, 574, 503, 588), 2, trim, edge, 1.6)
    art.line([(358, 575), (489, 575)], shade(trim, sun, .43), 1.7)

    wood_frame(art, (52, 355, 314, 532), timber, edge, trim)
    art.box((63, 365, 303, 521), 2, "#263C3A")
    for _ in range(190):
        x, y = rng.uniform(68, 296), rng.uniform(371, 516)
        art.line([(x, y), (x + rng.uniform(1, 6), y)],
                 shade("#263C3A", "#ACB4A0", rng.uniform(.03, .18)), .55)
    chalk = "#B8BA98"
    art.polygon([(96, 472), (122, 423), (157, 472)], "#354B46")
    art.line([(96, 472), (122, 423), (157, 472), (96, 472)], chalk, 1.3)
    art.oval(197, 453, 24, 24, "#354B46", chalk, 1.3)
    art.line([(260, 439), (260, 471), (282, 471)], chalk, 1.1)
    art.line([(76, 527), (283, 527)], trim, 2)

    # Woven floor mat beneath the seated pupils.
    art.polygon([(142, 729), (378, 705), (503, 849), (75, 885)], "#4B4940")
    art.polygon([(153, 727), (379, 708), (479, 836), (93, 864)], "#80634E")
    for i in range(1, 16):
        t = i / 16
        left = (153 - 60 * t, 727 + 137 * t)
        right = (379 + 100 * t, 708 + 128 * t)
        art.line([left, right], "#B08C60" if i % 4 else "#D0A471", 1.3 + t)
    art.line([(153, 727), (379, 708), (478, 835), (92, 862), (153, 727)], trim, 2)
    for x in range(96, 480, 7):
        y = 864 - (x - 93) * 28 / 386
        art.line([(x, y - 2), (x - 2, y + 3)], "#A48561", 1.1)
    for x in (15, 531):
        art.box((x - 15, 120, x + 15, 680), 2, edge)
        art.line([(x + 11, 169), (x + 11, 654)], shade(edge, trim, .44), 3)


def wada_lane(art, rng, colors):
    sky, horizon, sun, distant, _, earth, _, ink = colors
    gradient(art, sky, shade(horizon, sun, .23), 0, 662)
    art.oval(274, 431, 34, 34, shade(horizon, sun, .62))
    art.oval(274, 431, 23, 23, sun)
    far = shade(distant, earth, .54)
    for x, y in ((185, 516), (227, 499), (263, 529), (301, 506), (339, 523)):
        art.polygon([(x - 28, y + 17), (x, y - 9), (x + 28, y + 17),
                     (x + 24, 656), (x - 25, 656)], far)
        art.box((x - 4, y + 62, x + 6, y + 83), 1, shade(far, ink, .28))
    road = shade("#A68767", earth, .30)
    gradient(art, road, shade(road, ink, .58), 636, HEIGHT)
    art.polygon([(247, 640), (312, 640), (516, 960), (89, 960)], shade(road, sun, .26))
    for line in (-461, -192, 63, 197, 379, 514, 718, 935):
        top = 280 + (line - 280) * (636 - 614) / (966 - 614)
        art.line([(top, 636), (line, 966)], shade(road, ink, .23), 1.5)
    for y in (658, 680, 706, 735, 774, 823, 883, 950):
        art.line([(0, y + 8), (540, y - 8)], shade(road, ink, .28), 2)

    wall = shade("#A85E43", horizon, .30)
    cool_wall = shade("#586C65", horizon, .26)
    wood = shade("#613C31", ink, .18)
    dark = shade(wood, ink, .65)
    lit = shade(wood, sun, .49)
    for mirror, paint in ((False, wall), (True, cool_wall)):
        def points(coords):
            return [(WIDTH - x if mirror else x, y) for x, y in coords]

        art.polygon(points([(0, 162), (206, 464), (236, 642), (0, 799)]), paint)
        art.polygon(points([(0, 155), (209, 459), (208, 481), (0, 205)]), dark)
        art.polygon(points([(0, 263), (203, 491), (211, 515), (0, 311)]),
                    shade(paint, ink, .40))
        art.polygon(points([(0, 718), (232, 628), (236, 647), (0, 799)]),
                    shade(paint, ink, .38))
        for setback in (0, 1, 2):
            x = 32 + setback * 54
            y = 316 + setback * 67
            w, h = 46 - setback * 9, 97 - setback * 15
            art.polygon(points([(x, y), (x + w, y + 25), (x + w, y + h + 14),
                                (x, y + h)]), wood)
            art.line(points([(x + 4, y + h - 1), (x + 4, y + 7), (x + w - 3, y + 25)]), lit, 2)
            for offset in (6, 13, 20, 27):
                art.line(points([(x + offset, y + 13), (x + offset, y + h + 3)]), dark, 1.35)
        art.polygon(points([(15, 481), (94, 525), (101, 700), (15, 742)]), dark)
        art.polygon(points([(21, 499), (87, 537), (89, 699), (21, 725)]), wood)
        for dx in (32, 48, 65, 78):
            art.line(points([(dx, 515), (dx, 717 - (dx - 25) * .32)]), lit, 1.1)
        for _ in range(118):
            x = rng.uniform(0, 203)
            y = rng.uniform(317 + x * 1.03, 756 - x * .52)
            art.line(points([(x, y), (x + rng.uniform(2, 9), y + rng.uniform(-1, 2))]),
                     shade(paint, rng.choice((sun, ink)), rng.uniform(.08, .3)), 1)
    art.polygon([(0, 793), (41, 755), (77, 766), (0, 854)], shade(road, ink, .46))
    art.polygon([(540, 767), (482, 752), (461, 766), (540, 824)], shade(road, ink, .46))


def rock_texture(art, rng, outline, rock, sun, ink):
    art.polygon(outline, rock)
    # The outer edge bounds the rock on each scanline. Follow it with layered strata.
    edges = sorted(outline[: -2], key=lambda point: point[1])
    left_wall = outline[-1][0] == 0
    side = -1 if left_wall else 1
    for (x0, y0), (x1, y1) in zip(edges, edges[1:]):
        if y1 <= y0:
            continue
        for _ in range(round((y1 - y0) * .47)):
            y = rng.uniform(y0, y1 - 1)
            x = x0 + (x1 - x0) * (y - y0) / (y1 - y0)
            distance = rng.uniform(4, 350)
            start = x + side * distance
            width = rng.uniform(6, 82)
            end = start + side * width
            color = shade(rock, rng.choice((sun, ink)), rng.uniform(.09, .42))
            art.line([(start, y), ((start + end) / 2, y + rng.uniform(-1, 4)),
                      (end, y + rng.uniform(1, 9))], color, rng.uniform(1, 3.8))
    art.line(outline[:-2], shade(rock, sun, .43), 2)


def rocky_country(art, rng, setting, shot, colors):
    sky, horizon, sun, distant, water, earth, leaves, ink = colors
    gradient(art, sky, horizon, 0, 657)
    art.oval(366, 406, 55, 55, shade(horizon, sun, .34))
    art.oval(366, 406, 41, 41, shade(sun, horizon, .14))
    for _ in range(28):
        x, y = rng.uniform(-65, 600), rng.uniform(196, 468)
        art.oval(x, y, rng.uniform(19, 96), rng.uniform(1, 5.5),
                 shade(shade(sky, horizon, y / 660), sun, .26))
    for top, color in ((509, shade(distant, horizon, .31)), (575, distant)):
        ridge = [(x, top - rng.uniform(8, 79)) for x in range(-5, 577, 26)]
        art.polygon([*ridge, (WIDTH, 755), (0, 755)], color)
    turf = shade(earth, leaves, .64)
    gradient(art, turf, shade(turf, ink, .63), 597, HEIGHT)
    if setting == "village":
        for y, spread, color in ((606, 24, shade(turf, sun, .34)), (637, 40, shade(turf, leaves, .60))):
            for x in range(-30, 540, 90):
                art.polygon([(x, y), (x + 83, y - 15), (x + 139, y + spread),
                             (x + 41, y + spread + 18)], color)
        for x, y, scale in ((53, 631, .75), (98, 646, .84), (160, 627, .62),
                            (386, 630, .82), (427, 657, 1), (497, 634, .76)):
            roof = shade(earth, ink, .53)
            wall = shade(earth, sun, .45)
            art.polygon([(x - 31 * scale, y), (x - 24 * scale, y - 37 * scale),
                         (x + 24 * scale, y - 37 * scale), (x + 31 * scale, y)], wall)
            art.polygon([(x - 37 * scale, y - 34 * scale), (x - 7 * scale, y - 61 * scale),
                         (x + 22 * scale, y - 57 * scale), (x + 38 * scale, y - 33 * scale)], roof)
            art.box((x - 6 * scale, y - 21 * scale, x + 5 * scale, y), 1, ink)
            for _ in range(11):
                dx = rng.uniform(-21, 21) * scale
                dy = rng.uniform(-53, -35) * scale
                art.line([(x + dx, y + dy), (x + dx + 5, y + dy + 9)], shade(roof, sun, .27))
        path = [(220, 960), (247, 819), (328, 727), (300, 652), (335, 615),
                (314, 658), (350, 726), (303, 818), (380, 960)]
        art.polygon(path, shade(earth, sun, .27))
        blades(art, rng, turf, ink, 120, 653)
        return

    road = shade(earth, sun, .21)
    if setting == "pass":
        art.polygon([(259, 600), (293, 600), (335, 748), (497, 960), (54, 960), (219, 747)], road)
        left = [(0, 261), (86, 309), (122, 334), (147, 418), (192, 459), (221, 542),
                (257, 598), (220, 693), (163, 781), (101, 876), (59, 960), (0, 960), (0, 261)]
        right = [(540, 214), (477, 289), (421, 312), (390, 379), (351, 408), (319, 486),
                 (298, 582), (301, 642), (344, 741), (419, 834), (515, 960), (540, 960), (540, 214)]
        rock_texture(art, rng, left, shade(earth, ink, .28), sun, ink)
        rock_texture(art, rng, right, shade(earth, sun, .19), sun, ink)
    else:
        art.polygon([(0, 960), (51, 775), (218, 683), (328, 621), (327, 586),
                     (353, 620), (258, 706), (144, 789), (126, 960)], road)
        if shot == "wide":
            wall = [(540, 366), (473, 369), (453, 398), (413, 409), (384, 451),
                    (346, 457), (312, 515), (294, 581), (352, 633), (392, 727),
                    (428, 799), (482, 960), (540, 960), (540, 366)]
        else:
            wall = [(540, 165), (477, 204), (451, 266), (432, 334), (391, 397),
                    (414, 462), (400, 543), (408, 641), (428, 727), (485, 960),
                    (540, 960), (540, 165)]
        rock_texture(art, rng, wall, shade(earth, ink, .22), sun, ink)
        blades(art, rng, turf, ink, 75, 737)
    for _ in range(82):
        y = rng.uniform(619, 954)
        spread = (y - 615) * .37 if setting == "pass" else 230
        x = rng.uniform(274 - spread, 274 + spread)
        size = rng.uniform(.8, 4.4) * (y - 570) / 250
        art.oval(x, y, size * 1.6, size * .65, shade(earth, ink, rng.uniform(.17, .64)))


def illustrated_frames(scene, characters, frames, fps):
    rng = Random(scene["setting"])
    colors = PALETTES[scene["light"]]
    plate = Image.new("RGB", SIZE, colors[0])
    art = Canvas(plate)
    setting = scene["setting"]
    outdoor = setting not in ("room", "station", "street", "classroom", "wada")
    if setting == "classroom":
        classroom(art, rng, colors)
    elif setting == "wada":
        wada_lane(art, rng, colors)
    elif setting in ("village", "ridge", "pass"):
        rocky_country(art, rng, setting, scene["shot"], colors)
    elif outdoor:
        landscape(art, rng, scene["setting"], colors)
    else:
        architecture(art, rng, scene["setting"], colors)
    plate = Image.blend(plate, Image.effect_noise(SIZE, 18).convert("RGB"), .055)
    matte = Image.new("L", (270, 480), 77)
    ImageDraw.Draw(matte).ellipse((11, -42, 259, 440), fill=0)
    matte = matte.filter(ImageFilter.GaussianBlur(40)).resize(SIZE, Image.Resampling.BILINEAR)
    edge_color = Image.new("RGB", SIZE, colors[7])
    cast = scene["cast"]
    count = len(cast)
    base, scale = {"wide": (701, .79), "medium": (733, 1.15), "close": (837, 1.68)}[scene["shot"]]
    if setting in ("classroom", "wada"):
        base, scale = {"wide": (750, .97), "medium": (775, 1.20), "close": (845, 1.88)}[scene["shot"]]
        if scene["shot"] == "close" and cast and all(actor["pose"] == "sit" for actor in cast):
            base -= 49
    spacing = {0: 0, 1: 0, 2: 202, 3: 151}[count]
    if count == 3:
        scale *= .9

    factors = [
        scale * (.73 if characters[actor["id"]]["build"] == "child" else 1)
        for actor in cast
    ]
    positions = [
        actor.get("x", (WIDTH / 2 + (index - (count - 1) / 2) * spacing) / WIDTH) * WIDTH
        for index, actor in enumerate(cast)
    ]
    faces_left = [
        actor.get("facing", "left" if count > 1 and index >= count / 2 else "right") == "left"
        for index, actor in enumerate(cast)
    ]
    dust = [(rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(.35, 1.4)) for _ in range(22)]

    @lru_cache(maxsize=64)
    def sprite_at(index, step, blink, perspective):
        actor = cast[index]
        character = characters[actor["id"]]
        sprite = actor_image(character, actor, faces_left[index], step / 48, blink)
        factor = factors[index] * perspective
        bounds = sprite.getbbox()
        cropped = sprite.crop(bounds)
        sprite = cropped.resize(tuple(round(dim * factor) for dim in cropped.size),
                                Image.Resampling.LANCZOS)
        return sprite, (bounds[0] * factor, bounds[1] * factor)

    birds = shade(colors[0], colors[7], .38)
    for frame in range(frames):
        image = plate.copy()
        art = Canvas(image)
        time = frame / fps
        progress = frame / max(1, frames - 1)
        if outdoor:
            for bird in range(4):
                x = (time * 23 + bird * 23 + 28) % (WIDTH + 20) - 10
                y = 394 + bird * 9 + sin(time * .8 + bird) * 8
                wing = 3 + sin(time * 9 + bird) * 3
                art.line([(x - 6, y - wing), (x, y), (x + 6, y - wing)], birds, 1.2)
        if setting == "classroom":
            for horizontal, vertical, size in dust:
                y = 447 + (vertical + time * .023) % 1 * 310
                x = 429 - (y - 447) * .38 + 93 * horizontal
                art.oval(x, y, size, size * .82, shade(colors[1], colors[2], .42))
        for index, actor in enumerate(cast):
            x = positions[index]
            pose = actor["pose"]
            depth, ground, phase = 1, base, 0
            direction = -1 if faces_left[index] else 1
            if pose == "walk":
                if setting == "pass":
                    depth = round((1 - .33 * progress) * 15) / 15
                    ground -= 65 * progress
                    x += (280 - x) * progress * .42
                    phase = 2.2 * progress
                else:
                    travel = min(128, frames / fps * 47, 2 * (min(x, WIDTH - x) - 47))
                    x += travel * (progress - .5) * direction
                    phase = travel * progress / (factors[index] * WALK_TRAVEL_PER_CYCLE)
            elif pose == "chisel":
                phase = time / CHISEL_PERIOD
            factor = factors[index] * depth
            ground_color = plate.getpixel((round(2 * x), min(SIZE[1] - 1, round(2 * ground))))
            art.oval(x, ground - 1, 42 * factor, 6 * factor, shade(ground_color, colors[7], .24))
            art.oval(x, ground - 1, 30 * factor, 3.5 * factor, shade(ground_color, colors[7], .47))
            step = round(phase * 48) % 48
            blink = (frame + index * 26 + 40) % 112 < 4
            sprite, (crop_x, crop_y) = sprite_at(index, step, blink, depth)
            image.paste(sprite, (round((x - ANCHOR_X * factor) * 2 + crop_x),
                                 round((ground - GROUND_Y * factor) * 2 + crop_y)), sprite)
            if pose == "chisel":
                elapsed = time % CHISEL_PERIOD - CHISEL_IMPACT
                if 0 <= elapsed < .40:
                    for grain in range(11):
                        dx = direction * (96 - elapsed * (28 + grain * 9)) * factor
                        dy = (-149 - (grain % 5) * 17 * elapsed
                              + 186 * elapsed ** 2) * factor
                        art.oval(x + dx, ground + dy, 1.8, 1.3,
                                 shade(colors[2], colors[5], min(.9, elapsed * 2)))
        yield Image.composite(edge_color, image, matte)
