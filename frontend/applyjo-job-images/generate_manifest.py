
import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

NICHES_PATH = BASE_DIR / "niches.json"
MANIFEST_PATH = BASE_DIR / "manifest.json"


def generate_manifest():

    with NICHES_PATH.open("r", encoding="utf-8") as file:
        niches = json.load(file)

    manifest = {}

    missing_niches = []
    incomplete_niches = []

    total_images = 0

    for item in niches:

        niche = item["niche"]
        folder = item["folder"]

        images_path = BASE_DIR / folder / "images.md"

        if not images_path.is_file():

            missing_niches.append(niche)

            print(f"MISSING: {niche}")

            continue

        content = images_path.read_text(encoding="utf-8")

        urls = re.findall(
            r"Direct image URL:\s*(https://images\.pexels\.com/[^\s]+)",
            content
        )

        # Remove duplicate URLs.
        urls = list(dict.fromkeys(urls))

        # Optimize image size for the job card.
        urls = [
            url.split("?")[0]
            + "?auto=compress&cs=tinysrgb&w=1200"
            for url in urls
        ]

        if not urls:

            missing_niches.append(niche)

            print(f"NO IMAGES: {niche}")

            continue

        if len(urls) != 5:

            incomplete_niches.append(niche)

        manifest[niche] = urls

        total_images += len(urls)

        print(f"COMPLETE: {niche} — {len(urls)} images")

    with MANIFEST_PATH.open("w", encoding="utf-8") as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 60)
    print("MANIFEST GENERATION COMPLETE")
    print("=" * 60)

    print(f"Total niches:       {len(niches)}")
    print(f"Included niches:    {len(manifest)}")
    print(f"Total images:       {total_images}")
    print(f"Missing niches:     {len(missing_niches)}")
    print(f"Incomplete niches:  {len(incomplete_niches)}")

    if missing_niches:

        print("\nMissing niches:")

        for niche in missing_niches:
            print(f"  - {niche}")

    if incomplete_niches:

        print("\nNiches without exactly five images:")

        for niche in incomplete_niches:
            print(f"  - {niche}")

    print(f"\nManifest saved to: {MANIFEST_PATH}")


if __name__ == "__main__":

    generate_manifest()
