#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageOps


PROJECT_ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = PROJECT_ROOT / "roku" / "atomic" / "images"
MASTER_IMAGE = IMAGES_DIR / "channel-poster-custom.png"

REQUESTED_TARGETS = [
    "channel-poster_fhd.jpg",
    "channel-poster_hd.jpg",
    "channel-poster_sd.jpg",
    "splash-screen_fhd.jpg",
    "splash-screen_hd.jpg",
    "splash-screen_sd.jpg",
]


def resolve_target(images_dir: Path, requested_name: str) -> Path:
    requested_path = images_dir / requested_name
    if requested_path.is_file():
        return requested_path

    if requested_path.suffix.lower() == ".jpg":
        png_fallback = requested_path.with_suffix(".png")
        if png_fallback.is_file():
            return png_fallback

    raise FileNotFoundError(
        f"Missing target image for '{requested_name}'. Expected '{requested_path.name}'"
        f" or '{requested_path.with_suffix('.png').name}'."
    )


def fit_cover(source: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    return ImageOps.fit(
        source,
        target_size,
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )


def prepare_for_output(image: Image.Image, suffix: str) -> Image.Image:
    if suffix.lower() in {".jpg", ".jpeg"} and image.mode != "RGB":
        return image.convert("RGB")
    return image


def save_image(image: Image.Image, output_path: Path) -> None:
    image = prepare_for_output(image, output_path.suffix)

    if output_path.suffix.lower() in {".jpg", ".jpeg"}:
        image.save(output_path, quality=92, optimize=True, progressive=True)
    elif output_path.suffix.lower() == ".png":
        image.save(output_path, optimize=True)
    else:
        image.save(output_path)


def main() -> int:
    if not MASTER_IMAGE.is_file():
        print(f"ERROR: Master image not found: {MASTER_IMAGE}", file=sys.stderr)
        return 1

    try:
        with Image.open(MASTER_IMAGE) as source:
            source = ImageOps.exif_transpose(source)

            for requested_name in REQUESTED_TARGETS:
                target_path = resolve_target(IMAGES_DIR, requested_name)

                with Image.open(target_path) as target_ref:
                    target_size = target_ref.size

                derived = fit_cover(source, target_size)
                save_image(derived, target_path)
                print(f"Updated {target_path.name} -> {target_size[0]}x{target_size[1]}")

    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())