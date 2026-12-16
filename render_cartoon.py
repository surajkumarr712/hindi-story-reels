"""Render an original five-second cartoon as a vertical H.264 MP4.

Requires Pillow and imageio-ffmpeg. Run with Python from any directory.
"""

import argparse
from array import array
from math import cos, pi, sin
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory
import wave

from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageDraw, ImageFilter


WIDTH, HEIGHT = 540, 960
SCALE, FPS, DURATION = 2, 30, 5
SIZE = WIDTH * SCALE, HEIGHT * SCALE
TAU = 2 * pi


def mix(start, end, amount):
    return start + (end - start) * amount


def smooth(start, end, value):
    amount = max(0, min(1, (value - start) / (end - start)))
    return amount * amount * (3 - 2 * amount)


def bezier(points, steps=24):
    a, b, c, d = points
    return [
        tuple(
            (1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i]
            + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i]
            for i in range(2)
        )
        for t in (step / steps for step in range(steps + 1))
    ]


class Canvas:
    def __init__(self, image, scale=SCALE):
        self.draw = ImageDraw.Draw(image)
        self.scale = scale

    def scaled(self, values):
        return tuple(round(value * self.scale) for value in values)

    def oval(self, x, y, rx, ry, color, edge=None, width=1):
        bounds = self.scaled((x - rx, y - ry, x + rx, y + ry))
        self.draw.ellipse(bounds, fill=color, outline=edge, width=max(1, round(width * self.scale)))

    def box(self, bounds, radius, color, edge=None, width=1):
        self.draw.rounded_rectangle(
            self.scaled(bounds), round(radius * self.scale), fill=color,
            outline=edge, width=max(1, round(width * self.scale)),
        )

    def polygon(self, points, color):
        self.draw.polygon([self.scaled(point) for point in points], fill=color)

    def line(self, points, color, width=1):
        self.draw.line(
            [self.scaled(point) for point in points], fill=color,
            width=max(1, round(width * self.scale)), joint="curve",
        )

    def curve(self, points, color, width=1):
        self.line(bezier(points), color, width)


def hill(canvas, first, second, color):
    ridge = bezier(first) + bezier(second)
    canvas.polygon(ridge + [(WIDTH, HEIGHT), (0, HEIGHT)], color)


def blade(canvas, x, y, height, lean, width, color):
    tip = x + lean, y - height
    left = bezier([(x - width, y), (x + lean * .07, y - height * .55),
                   (x + lean * .58, y - height * .78), tip], 12)
    right = bezier([tip, (x + lean * .49 + width, y - height * .63),
                    (x + width * 2, y - height * .36), (x + width, y)], 12)
    canvas.polygon(left + right, color)


def fern(canvas, x, y, height, lean, color):
    stem = bezier([(x, y), (x - lean * .15, y - height * .5),
                   (x + lean * .55, y - height * .9), (x + lean, y - height)])
    canvas.line(stem, color, 1.6)
    for index in (4, 7, 10, 13, 16, 19, 22):
        leaf_x, leaf_y = stem[index]
        reach = height * .22 * (1 - index / 28)
        for direction in (-1, 1):
            tip = leaf_x + direction * reach + lean * .12, leaf_y - reach * .7
            rim = bezier([(leaf_x, leaf_y), (leaf_x + direction * reach * .25, leaf_y - reach * .65),
                          (tip[0], tip[1] - 2), tip], 8)
            canvas.polygon(rim + [(leaf_x + direction * reach * .5, leaf_y - reach * .15)], color)


def sparkle(canvas, x, y, size, color):
    canvas.polygon([(x, y-size), (x+size*.19, y-size*.22), (x+size*.68, y),
                    (x+size*.19, y+size*.22), (x, y+size), (x-size*.19, y+size*.22),
                    (x-size*.68, y), (x-size*.19, y-size*.22)], color)


def make_background():
    rng = Random(145)
    stops = [(0, (15, 24, 50)), (250, (34, 53, 80)),
             (480, (73, 103, 112)), (670, (58, 86, 91)), (960, (17, 38, 49))]
    image = Image.new("RGB", (WIDTH, HEIGHT))
    pixels = bytearray()
    for y in range(HEIGHT):
        for index in range(len(stops) - 1):
            start_y, start = stops[index]
            end_y, end = stops[index + 1]
            if y <= end_y:
                break
        base = [mix(a, b, (y - start_y) / (end_y - start_y)) for a, b in zip(start, end)]
        for x in range(WIDTH):
            moon = max(0, 1 - (((x - 384) / 215) ** 2 + ((y - 257) / 310) ** 2) ** .5)
            edge = ((x - WIDTH / 2) / (WIDTH / 2)) ** 2
            grain = rng.gauss(0, 1.35)
            pixels.extend(round(channel + glow * moon - edge * 4 + grain)
                          for channel, glow in zip(base, (27, 23, 12)))
    image.frombytes(bytes(pixels))
    image = image.resize(SIZE, Image.Resampling.BICUBIC)
    sky = Canvas(image)

    for _ in range(135):
        x, y = rng.uniform(20, 520), rng.uniform(65, 508)
        if (x - 389) ** 2 + (y - 259) ** 2 < 64 ** 2:
            continue
        radius = rng.uniform(.3, 1.55)
        color = rng.choice(("#7B939E", "#99A9A8", "#CAC8AD", "#647C92"))
        sky.oval(x, y, radius, radius, color)
    for x, y, size in [(132, 172, 7), (238, 301, 4), (480, 154, 6), (73, 282, 4), (302, 126, 3)]:
        sparkle(sky, x, y, size, "#DBD5AA")

    moon = Image.new("RGBA", SIZE)
    Canvas(moon).oval(389, 259, 49, 49, (249, 222, 166, 110))
    moon_mask = moon.getchannel("A").filter(ImageFilter.GaussianBlur(36))
    image.paste((249, 222, 166), (0, 0, *SIZE), mask=moon_mask)
    sky.oval(389, 259, 42, 42, "#E0B987")
    sky.oval(397, 249, 37, 37, "#F2D7A5")
    for x, y, rx, ry in [(378, 248, 6, 5), (401, 240, 9, 7), (388, 279, 5, 4),
                         (364, 267, 4, 6), (408, 266, 3, 4), (398, 284, 7, 3)]:
        sky.oval(x, y, rx, ry, "#E7C79C")
    sky.curve([(350, 269), (367, 268), (409, 269), (444, 268)], "#D2B994", .8)
    sky.curve([(358, 278), (377, 277), (423, 278), (456, 277)], "#B0A391", .8)

    hill(sky, [(-20, 500), (63, 430), (155, 472), (246, 525)],
         [(246, 525), (397, 596), (461, 443), (560, 491)], "#516C7D")
    hill(sky, [(-20, 537), (112, 482), (152, 543), (262, 564)],
         [(262, 564), (365, 583), (452, 485), (560, 523)], "#3C596B")
    hill(sky, [(-20, 573), (95, 551), (169, 489), (245, 554)],
         [(245, 554), (343, 623), (482, 547), (560, 563)], "#304F61")

    for _ in range(88):
        x = rng.uniform(-5, 545)
        y = 595 + 10 * sin(x / 50) + rng.uniform(-3, 11)
        height = rng.uniform(12, 63)
        width = height * rng.uniform(.13, .24)
        color = rng.choice(("#2F4E5B", "#2A4856", "#2D4B58"))
        sky.polygon([(x-width, y), (x-width*.65, y-height*.28), (x-width*.73, y-height*.26),
                     (x-width*.42, y-height*.53), (x-width*.52, y-height*.51), (x, y-height),
                     (x+width*.53, y-height*.48), (x+width*.4, y-height*.5), (x+width, y)], color)
    hill(sky, [(-20, 605), (115, 552), (178, 621), (277, 615)],
         [(277, 615), (370, 617), (469, 583), (560, 601)], "#284B56")
    hill(sky, [(-20, 651), (100, 606), (113, 642), (239, 646)],
         [(239, 646), (363, 655), (500, 603), (560, 630)], "#26464E")
    hill(sky, [(-20, 771), (94, 719), (141, 713), (264, 714)],
         [(264, 714), (405, 728), (468, 689), (570, 746)], "#294B50")
    hill(sky, [(-20, 802), (148, 795), (173, 733), (294, 746)],
         [(294, 746), (404, 745), (496, 795), (560, 790)], "#345452")
    hill(sky, [(-20, 857), (117, 842), (197, 778), (305, 787)],
         [(305, 787), (404, 798), (479, 826), (560, 811)], "#2C4B49")
    hill(sky, [(-20, 895), (100, 896), (221, 823), (327, 834)],
         [(327, 834), (396, 840), (457, 865), (560, 850)], "#203A41")

    for _ in range(290):
        y = rng.uniform(633, 944)
        x = rng.uniform(0, 540)
        size = rng.uniform(.7, 3.8) * (.55 + (y-630)/340)
        if rng.random() < .62:
            sky.oval(x, y, size, max(.4, size*.35), rng.choice(("#3D5D54", "#345350", "#28484A", "#476258")))
        else:
            sky.line([(x, y), (x+size, y-2.4*size)], rng.choice(("#4C6659", "#37544E", "#385951")), .6)
    for x, y, rx in [(74, 769, 20), (100, 791, 7), (407, 761, 10), (461, 817, 21), (114, 871, 17)]:
        sky.oval(x, y+3, rx+3, rx*.3, "#213F44")
        sky.polygon([(x-rx, y), (x-rx*.6, y-rx*.45), (x+rx*.4, y-rx*.54), (x+rx, y)], "#4B615E")
        sky.line([(x-rx*.55, y-rx*.39), (x+rx*.32, y-rx*.49)], "#688075", .8)
    return image


def make_foreground():
    rng = Random(263)
    image = Image.new("RGBA", SIZE)
    art = Canvas(image)
    for x, y, height, lean in [(36, 855, 144, -48), (17, 914, 136, 49), (65, 912, 102, -19),
                               (503, 859, 159, 44), (521, 936, 158, -62), (470, 901, 100, 21),
                               (91, 964, 92, 34), (435, 963, 119, 21)]:
        fern(art, x, y, height, lean, rng.choice(("#284D4C", "#2E5550", "#3A5B53")))
    for _ in range(92):
        x = rng.uniform(-14, 554)
        edge = abs(x-270)/270
        y = rng.uniform(866, 985) - edge * rng.uniform(0, 91)
        h = rng.uniform(15, 64) + edge * rng.uniform(8, 84)
        blade(art, x, y, h, rng.uniform(-53, 53), rng.uniform(.9, 3.6),
              rng.choice(("#17363E", "#244347", "#2B4C49", "#35564E")))
    for x, y, h, sway in [(39, 848, 57, -9), (69, 878, 68, 11), (485, 857, 71, -13),
                          (463, 880, 49, -9), (91, 927, 48, -11), (508, 795, 40, -9)]:
        art.curve([(x, y), (x+3, y-h*.35), (x+sway+9, y-h*.6), (x+sway, y-h)], "#537468", 1.5)
        for i in range(5):
            angle = i * TAU / 5
            art.oval(x+sway+cos(angle)*3.4, y-h+sin(angle)*3.6, 2.3, 2.6, "#DB9A79")
        art.oval(x+sway, y-h, 1.5, 1.6, "#F1C47C")
    return image


def limb(art, points, width=14):
    art.curve(points, "#152F3B", width+5)
    art.curve(points, "#526971", width)
    art.curve([(x-1.7, y-2.5) for x, y in points], "#8DA09B", width*.20)


def robot(art, t, fly):
    wake = smooth(.55, 1.46, t)
    power = smooth(2.52, 2.76, t)
    wave = smooth(2.85, 3.20, t) * (1-smooth(4.16, 4.65, t))
    bounce = 7 * sin(pi * smooth(2.65, 3.19, t))
    bob = 1.2 * sin(t * 3.5) - bounce
    body_y = 654 + bob
    head_x = 242 + 8 * wake + 2.5*sin(t*2) * wake
    head_y = 582 - 15*wake + bob + 2.5*sin(t*3)
    art.oval(250, 747, 101, 15, "#203D43")
    art.oval(252, 745, 79, 9, "#1A353D")

    for x, foot_x in [(219, 208), (279, 285)]:
        limb(art, [(x, body_y+48), (x+2, body_y+69),
                   (foot_x, 714), (foot_x, 726)], 16)
        art.box((foot_x-21, 718, foot_x+24, 739), 9, "#243F4A", "#152E38", 2)
        art.box((foot_x-19, 717, foot_x+23, 732), 7, "#CD815F", "#603F43", 1.5)
        art.line([(foot_x-12, 721), (foot_x+6, 721)], "#F5AE7D", 1.5)

    limb(art, [(200, body_y+16), (178, body_y+19), (174, body_y+34), (176, body_y+45)], 12)
    art.oval(176, body_y+46, 12, 11, "#D28F65", "#593F45", 2)
    art.curve([(170, body_y+45), (173, body_y+40), (178, body_y+40), (182, body_y+42)], "#F4B77F", 1.8)

    hand_x = 324 + wave * (12 + 8 * sin(t * 16))
    hand_y = body_y + 42 - wave * (86 + 4 * cos(t * 16))
    limb(art, [(295, body_y+16), (321, body_y+21-wave*10),
               (hand_x-10, hand_y+24*wave), (hand_x, hand_y)], 13)
    art.oval(hand_x, hand_y, 12.5, 11, "#D88D62", "#593F45", 2)
    art.curve([(hand_x-6, hand_y+1), (hand_x-8, hand_y-6),
               (hand_x+2, hand_y-8), (hand_x+7, hand_y-4)], "#F6C48A", 2)
    if wave > .74:
        art.curve([(hand_x+16, hand_y+2), (hand_x+22, hand_y-3),
                   (hand_x+22, hand_y-12), (hand_x+18, hand_y-17)], "#A2A998", 1.1)

    art.box((192, body_y-6, 306, body_y+62), 21, "#A6574C", "#573E47", 2.5)
    art.box((190, body_y-9, 291, body_y+57), 20, "#D58C62", "#61434A", 2)
    art.box((195, body_y-4, 285, body_y+46), 15, "#E4A16E")
    art.curve([(204, body_y+43), (221, body_y+48), (258, body_y+48),
               (275, body_y+43)], "#EDAB78", 1.5)
    art.box((209, body_y+7, 270, body_y+37), 9, "#7B584F", "#C47A61", 2)
    art.box((212, body_y+10, 267, body_y+34), 7, "#243A48")
    for index in range(3):
        x = 223 + index*12
        end = body_y+27
        bar = 3 + power * (6 + 5 * sin(t*6 + index*.9)**2)
        art.box((x, end-bar, x+5, end), 2, ("#71D9BC" if power > .5 else "#516B66"))
    art.oval(256, body_y+19, 2.1, 2.1, "#F1D28D" if power > .5 else "#8B8069")
    for x in (200, 280):
        art.oval(x, body_y+36, 2.3, 2.3, "#9A6456")
    limb(art, [(246, body_y-8), (246, body_y-14), (head_x, head_y+53), (head_x, head_y+44)], 17)

    x, y = head_x, head_y
    antenna_x, antenna_y = x + 11 + 5*sin(t*3) * wake, y - 76
    art.curve([(x+1, y-43), (x+12, y-52), (antenna_x-6, y-67), (antenna_x, antenna_y)],
              "#233F4B", 6)
    art.curve([(x, y-43), (x+11, y-53), (antenna_x-7, y-66), (antenna_x-1, antenna_y)],
              "#8C9C8F", 2)
    art.oval(antenna_x, antenna_y, 7.8, 7.8, "#3C424C", "#233C49", 2)
    art.oval(antenna_x-1, antenna_y-1, 5.8, 5.8, "#FCE5A3" if power > .45 else "#C48065")

    art.box((x-77, y-14, x-55, y+27), 8, "#BD795C", "#62464A", 2)
    art.box((x+60, y-17, x+83, y+24), 8, "#A35D54", "#5E424B", 2)
    art.line([(x+76, y-10), (x+76, y+16)], "#E0976B", 1.5)
    art.box((x-68, y-45, x+75, y+53), 27, "#A75C53", "#5A414A", 2.7)
    art.box((x-68, y-46, x+65, y+48), 25, "#E8A46D", "#77504C", 2)
    art.curve([(x-53, y-37), (x-38, y-43), (x+34, y-43), (x+48, y-37)], "#FAD39A", 2)
    art.box((x-57, y-30, x+53, y+34), 18, "#B56E56")
    art.box((x-54, y-28, x+51, y+31), 17, "#243B4A", "#5B484D", 2)
    art.box((x-49, y-23, x+46, y+26), 14, "#2D4752")
    art.line([(x-35, y-21), (x+27, y-21)], "#42606A", 1.1)

    eye_x = min(6, max(-4, (fly[0]-x)/34)) * wake
    eye_y = min(3, max(-7, (fly[1]-y)/18)) * wake
    blink = max(1-smooth(0, .115, abs(t-at)) for at in (1.95, 4.3))
    eye_height = max(1.2, (2 + 8*wake + power) * (1-.94*blink))
    for side in (-1, 1):
        px = x + side*19 + eye_x
        py = y - 3 + eye_y
        if eye_height > 4:
            art.oval(px, py, 7.7, eye_height+1.7, "#416A6C")
        art.oval(px, py, 5.4, eye_height, "#AEFFE0")
        if eye_height > 4:
            art.oval(px-1, py-eye_height*.32, 2, 2.9, "#E8FFE6")
        art.oval(x+side*36, y+10, 5, 2, "#AD7774" if power > .5 else "#665B64")
    art.curve([(x-7, y+17), (x-2, y+16+8*power),
               (x+3, y+16+8*power), (x+8, y+17)], "#9FE0C1", 1.7)
    return antenna_x, antenna_y


FLIGHT = [
    (0, (485, 448)), (.52, (401, 420)), (1.06, (344, 510)), (1.55, (363, 554)),
    (1.95, (320, 531)), (2.27, (298, 485)), (2.56, (269, 485)), (2.74, (262, 483)),
    (3.03, (314, 468)), (3.48, (375, 503)), (3.96, (394, 552)), (4.39, (376, 522)),
    (5, (397, 506)),
]


def flight(t):
    for (start, a), (end, b) in zip(FLIGHT, FLIGHT[1:]):
        if t <= end:
            amount = smooth(start, end, t)
            flutter = sin(t*21) * (1 - smooth(2.40, 2.58, t) + smooth(2.76, 3, t))
            return mix(a[0], b[0], amount) + flutter*2, mix(a[1], b[1], amount) + flutter*3
    return FLIGHT[-1][1]


def add_glow(frame, lights):
    bloom = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(bloom)
    for x, y, radius, color in lights:
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
    bloom = bloom.filter(ImageFilter.GaussianBlur(13)).resize(SIZE, Image.Resampling.BILINEAR)
    frame.alpha_composite(bloom)


def render_frame(background, foreground, t):
    frame = background.convert("RGBA")
    art = Canvas(frame)
    fx, fy = flight(t)
    ax, ay = robot(art, t, (fx, fy))
    power = smooth(2.52, 2.77, t)
    flash = smooth(2.46, 2.57, t) * (1-smooth(2.64, 2.96, t))
    pulse = .8 + .2*sin(t*15)
    lights = [(fx, fy, 21 + 10 * flash, (255, 204, 91, round(110*pulse)))]
    if power > 0 or flash > 0:
        lights.append((ax, ay, 17+19*flash, (255, 213, 117, round(120*max(power, flash)))))
    add_glow(frame, lights)
    particles = Image.new("RGBA", SIZE)
    sparks = Canvas(particles)
    for index in range(1, 14):
        age = index * .035
        if t < age:
            continue
        x, y = flight(t-age)
        falloff = 1-index/15
        sparks.oval(x+sin(index*2.7)*age*13, y+age*19, .45+2.3*falloff,
                    .45+2.3*falloff, (255, 222, 130, round(176*falloff)))
    if flash > .025:
        for index in range(9):
            angle = index * TAU/9 + .4
            distance = (t-2.46)*108
            sparkle(sparks, ax+cos(angle)*distance, ay+sin(angle)*distance,
                    2+5*flash, (255, 230, 156, round(240*flash)))
    for index, (x, y) in enumerate(((111, 653), (432, 636), (452, 714), (86, 593), (139, 731))):
        opacity = round(22 + 112 * (.5 + .5*sin(t*2.2+index*2.1))**3)
        sparks.oval(x+sin(t+index)*6, y+cos(t*1.5+index)*8, 1.4, 1.4, (248, 219, 128, opacity))
    for side in (-1, 1):
        wing = 3 + 3.5 * abs(sin(t*100))
        sparks.oval(fx+side*4.4, fy-2, wing, 2.0, (255, 244, 195, 136))
    sparks.oval(fx, fy, 5+pulse, 4+pulse, (255, 204, 95, 255))
    sparks.oval(fx-.6, fy-.7, 3.15, 2.6, (255, 250, 194, 255))
    if power > .7:
        sparks.oval(ax-1, ay-1, 3.7, 3.7, (255, 239, 181, 255))
    frame.alpha_composite(particles)
    frame.alpha_composite(foreground)
    return frame.convert("RGB")


def write_score(path):
    sample_rate = 48000
    notes = [(0.36, 659.25, .035, 5), (.93, 783.99, .043, 5), (1.48, 880, .039, 4),
             (2.55, 1046.5, .075, 4), (2.67, 1318.51, .057, 4), (2.79, 1567.98, .045, 3),
             (3.25, 783.99, .038, 4), (3.51, 880, .041, 4), (4.12, 1046.5, .037, 3)]
    samples = array("h")
    for index in range(sample_rate*DURATION):
        t = index/sample_rate
        envelope = smooth(0, .35, t) * (1-smooth(4.45, DURATION, t))
        chord = sum(sin(TAU*hz*t + .09*sin(TAU*.5*t)) for hz in (130.81, 196, 261.63, 329.63))
        sample = chord * .009 * envelope
        for start, hz, volume, decay in notes:
            age = t-start
            if 0 <= age < 1.6:
                attack = min(1, age*210)
                sample += volume * attack * (2.71828 ** (-age*decay)) * (
                    sin(TAU*hz*age) + .22*sin(TAU*hz*2.01*age))
        sample *= 4 * (1-smooth(4.8, DURATION, t))
        samples.append(round(max(-1, min(1, sample)) * 32767))
    with wave.open(str(path), "wb") as track:
        track.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        track.writeframes(samples.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=Path(__file__).with_name("a-little-light.mp4"))
    args = parser.parse_args()
    background = make_background()
    foreground = make_foreground()
    with TemporaryDirectory() as temp_dir:
        audio = Path(temp_dir) / "score.wav"
        write_score(audio)
        command = [
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SIZE[0]}x{SIZE[1]}",
            "-r", str(FPS), "-i", "-", "-i", str(audio),
            "-vf", "scale=out_color_matrix=bt709",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
            "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart+write_colr", str(args.output),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for index in range(FPS*DURATION):
                encoder.stdin.write(render_frame(background, foreground, index/FPS).tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("FFmpeg failed to encode the video.")


if __name__ == "__main__":
    main()
