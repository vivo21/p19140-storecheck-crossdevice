"""Generate synthetic StoreCheck color-block media and three width variants.

Original artwork created for this task. No photographs or third-party images.
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


MEDIA = Path(__file__).resolve().parents[1] / "app" / "static" / "media"
SOURCE = MEDIA / "source"
VARIANTS = MEDIA / "variants"
WIDTHS = (320, 640, 1080)
SIZE = (1440, 1080)

SCENES = {
    "fire": ((191, 67, 45), (246, 183, 82), (43, 51, 60)),
    "cold": ((35, 111, 148), (142, 207, 214), (245, 245, 236)),
    "shelf": ((93, 73, 131), (230, 176, 121), (53, 73, 79)),
    "checkout": ((29, 96, 88), (240, 196, 120), (38, 55, 68)),
    "warehouse": ((54, 70, 83), (162, 180, 151), (220, 180, 112)),
}


def colorize_noise(size: tuple[int, int], seed: int, amplitude: int = 34) -> Image.Image:
    rng = random.Random(seed)
    pixels = bytearray()
    for _ in range(size[0] * size[1]):
        base = 128 + rng.randint(-amplitude, amplitude)
        pixels.extend((base, base, base))
    return Image.frombytes("RGB", size, bytes(pixels))


def make_scene(name: str, colors: tuple[tuple[int, int, int], ...], seed: int) -> Image.Image:
    background, accent, dark = colors
    rng = random.Random(seed)
    image = Image.new("RGB", SIZE, background)
    draw = ImageDraw.Draw(image, "RGBA")

    # Broad color blocks and a diagonal band.
    for index in range(13):
        x0 = rng.randint(-120, SIZE[0] - 140)
        y0 = rng.randint(180, SIZE[1] - 160)
        w = rng.randint(140, 430)
        h = rng.randint(100, 360)
        fill = accent if index % 2 else dark
        alpha = rng.randint(45, 130)
        draw.rectangle((x0, y0, x0 + w, y0 + h), fill=(*fill, alpha))
    draw.polygon(
        [(0, SIZE[1]), (0, SIZE[1] - 330), (SIZE[0], SIZE[1] - 170), (SIZE[0], SIZE[1])],
        fill=(*dark, 220),
    )
    draw.polygon(
        [(0, 0), (SIZE[0], 0), (SIZE[0], 190), (0, 320)],
        fill=(*accent, 105),
    )
    # A simple geometric focal object per scene.
    if name == "fire":
        draw.rounded_rectangle((560, 360, 880, 830), radius=60, fill=(162, 42, 34, 235))
        draw.rectangle((650, 250, 790, 380), fill=(48, 54, 58, 255))
        draw.rectangle((690, 300, 750, 350), fill=(232, 141, 56, 255))
    elif name == "cold":
        draw.rounded_rectangle((360, 230, 1080, 840), radius=26, fill=(222, 238, 239, 240))
        draw.rectangle((720, 230, 1080, 840), fill=(99, 165, 177, 225))
        draw.line((360, 535, 1080, 535), fill=(249, 250, 246, 235), width=18)
        draw.rectangle((590, 480, 617, 680), fill=(42, 84, 102, 255))
    elif name == "shelf":
        for row in range(3):
            y = 300 + row * 180
            draw.rectangle((220, y, 1220, y + 24), fill=(52, 62, 68, 255))
            for col in range(9):
                x = 250 + col * 105
                draw.rounded_rectangle((x, y - 100, x + 70, y - 8), radius=8, fill=(*accent, 210))
                draw.rectangle((x + 12, y - 88, x + 58, y - 25), fill=(*dark, 80))
    elif name == "checkout":
        draw.rounded_rectangle((230, 590, 1210, 870), radius=24, fill=(42, 64, 67, 245))
        draw.rounded_rectangle((400, 330, 760, 600), radius=22, fill=(221, 233, 231, 235))
        draw.rectangle((460, 390, 700, 550), fill=(37, 124, 111, 240))
        draw.rectangle((870, 470, 1080, 590), fill=(*accent, 230))
    else:
        for row in range(3):
            for col in range(4):
                x = 240 + col * 240
                y = 310 + row * 200
                tint = accent if (row + col) % 2 else dark
                draw.rectangle((x, y, x + 185, y + 145), fill=(*tint, 205))
                draw.line((x, y, x + 185, y + 145), fill=(245, 239, 211, 90), width=4)
    # Add a repeatable fine grain without using any real photographic material.
    grain = colorize_noise(SIZE, seed, 28).filter(ImageFilter.GaussianBlur(0.35))
    image = Image.blend(image, grain, 0.13)
    return image


def main() -> None:
    SOURCE.mkdir(parents=True, exist_ok=True)
    for index, (name, colors) in enumerate(SCENES.items()):
        source = make_scene(name, colors, 20261224 + index * 17)
        source.save(SOURCE / f"{name}.jpg", "JPEG", quality=92, subsampling=0)
        for width in WIDTHS:
            height = width * 3 // 4
            resized = source.resize((width, height), Image.Resampling.LANCZOS)
            out_dir = VARIANTS / name
            out_dir.mkdir(parents=True, exist_ok=True)
            resized.save(out_dir / f"{width}.jpeg", "JPEG", quality=64, optimize=True, progressive=False)
            resized.save(out_dir / f"{width}.webp", "WEBP", quality=60, method=6)
        print(f"{name}: source={ (SOURCE / f'{name}.jpg').stat().st_size } bytes")


if __name__ == "__main__":
    main()
