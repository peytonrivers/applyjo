
import json
import re
from pathlib import Path
from PIL import Image


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent
PROJECT_DIR = FRONTEND_DIR.parent

TAXONOMY_PATH = PROJECT_DIR / "industries_niches.json"
MANIFEST_PATH = BASE_DIR / "manifest.json"

IMAGE_ROOT = FRONTEND_DIR / "applyjo-pexels-images"

IMAGES_PER_NICHE = 5
IMAGE_WIDTH = 960
IMAGE_HEIGHT = 540


def slug(value):

    return re.sub(
        r"[^a-z0-9]+",
        "-",
        value.lower()
    ).strip("-")


def valid_image(path):

    try:

        with Image.open(path) as image:

            image.load()

            return (
                image.format == "WEBP"
                and image.size == (
                    IMAGE_WIDTH,
                    IMAGE_HEIGHT
                )
            )

    except Exception:

        return False


def generate_manifest():

    taxonomy = json.loads(
        TAXONOMY_PATH.read_text(encoding="utf-8")
    )

    manifest = {}
    invalid_images = []

    total_niches = sum(
        len(niches)
        for niches in taxonomy.values()
    )

    expected_images = total_niches * IMAGES_PER_NICHE

    for number, (industry, niches) in enumerate(
        taxonomy.items(), start=1
    ):

        industry_folder = (
            f"{number:02d}-{slug(industry)}"
        )

        for niche in niches:

            if niche in manifest:
                raise ValueError(f"Duplicate niche: {niche}")

            niche_folder = slug(niche)

            folder = (
                IMAGE_ROOT
                / industry_folder
                / niche_folder
            )

            images = []

            for index in range(
                1, IMAGES_PER_NICHE + 1
            ):

                image_path = folder / f"image-{index}.webp"

                if not valid_image(image_path):

                    invalid_images.append(
                        str(image_path)
                    )

                    continue

                relative_path = (
                    image_path
                    .relative_to(FRONTEND_DIR)
                    .as_posix()
                )

                images.append(relative_path)

            manifest[niche] = images

            print(
                f"{'COMPLETE' if len(images) == 5 else 'INCOMPLETE'}: "
                f"{niche} — {len(images)}/5 images"
            )

    total_images = sum(
        len(images)
        for images in manifest.values()
    )

    if invalid_images or total_images != expected_images:

        print("\nMissing or invalid images:")

        for path in invalid_images:
            print(path)

        raise SystemExit(
            "Manifest generation failed. "
            "Existing manifest preserved."
        )

    temporary = MANIFEST_PATH.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            manifest,
            indent=4,
            ensure_ascii=False
        ) + "\n",
        encoding="utf-8"
    )

    temporary.replace(MANIFEST_PATH)

    print("\n" + "=" * 60)
    print("LOCAL IMAGE MANIFEST COMPLETE")
    print("=" * 60)
    print(f"Industries:       {len(taxonomy)}")
    print(f"Niches:           {len(manifest)}")
    print(f"Local images:     {total_images}")
    print(f"Invalid images:   {len(invalid_images)}")
    print(f"External URLs:    0")
    print(f"Manifest:         {MANIFEST_PATH}")


if __name__ == "__main__":

    generate_manifest()
