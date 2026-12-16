import json
import re
import io
import time
import shutil
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from PIL import Image, ImageOps


# ==========================================
# CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parent
OUTPUT_ROOT = ROOT.parent / "applyjo-pexels-images"

DOWNLOAD_WORKERS = 10
DOWNLOAD_TIMEOUT = 20
MAX_ATTEMPTS = 3

IMAGES_PER_NICHE = 5
IMAGE_WIDTH = 960
IMAGE_HEIGHT = 540
IMAGE_QUALITY = 82

MANIFEST_PATH = ROOT / "niches.json"
CREDITS_PATH = OUTPUT_ROOT / "credits.json"

OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

manifest = json.loads(MANIFEST_PATH.read_text())

credits = (
    json.loads(CREDITS_PATH.read_text())
    if CREDITS_PATH.exists()
    else {}
)

credits_lock = threading.Lock()
print_lock = threading.Lock()
thread_local = threading.local()

start_time = time.time()


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def log(message):
    with print_lock:
        print(message, flush=True)


def get_session():
    if not hasattr(thread_local, "session"):
        session = requests.Session()

        session.headers.update({
            "User-Agent": "ApplyJo Image Library Builder"
        })

        thread_local.session = session

    return thread_local.session


def save_credits():
    temp_path = CREDITS_PATH.with_suffix(".tmp")

    temp_path.write_text(
        json.dumps(credits, indent=2)
    )

    temp_path.replace(CREDITS_PATH)


def extract_urls(file):
    content = file.read_text()

    return re.findall(
        r"Direct image URL:\s*(https://images\.pexels\.com/[^\s<>)]+)",
        content
    )


def get_photo_id(url):
    match = re.search(r"/photos/(\d+)/", url)
    return match.group(1) if match else None


def valid_image(path):
    try:
        with Image.open(path) as image:
            image.load()

            return (
                image.format == "WEBP"
                and image.size == (IMAGE_WIDTH, IMAGE_HEIGHT)
            )

    except Exception:
        return False


# ==========================================
# DOWNLOAD INDIVIDUAL IMAGE
# ==========================================

def download_image(task):
    item, index, url = task

    folder = OUTPUT_ROOT / item["folder"]
    folder.mkdir(parents=True, exist_ok=True)

    target = folder / f"image-{index}.webp"
    relative_path = str(target.relative_to(OUTPUT_ROOT))

    photo_id = get_photo_id(url)

    if not photo_id:
        return "failed", relative_path, "Invalid photo ID"

    with credits_lock:
        existing_credit = credits.get(relative_path, {})

    if (
        target.exists()
        and valid_image(target)
        and existing_credit.get("id") == photo_id
        and existing_credit.get("url") == url
    ):
        return "skipped", relative_path, None

    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):

        temp_path = target.with_suffix(".tmp")

        try:
            session = get_session()

            response = session.get(
                url,
                params={
                    "auto": "compress",
                    "cs": "tinysrgb",
                    "w": 1600
                },
                timeout=DOWNLOAD_TIMEOUT
            )

            response.raise_for_status()

            with Image.open(io.BytesIO(response.content)) as image:

                image.load()
                image = ImageOps.exif_transpose(image)

                original_width, original_height = image.size

                if original_width < 640 or original_height < 360:
                    raise ValueError("Source image is too small")

                image = ImageOps.fit(
                    image.convert("RGB"),
                    (IMAGE_WIDTH, IMAGE_HEIGHT),
                    method=Image.Resampling.LANCZOS
                )

                image.save(
                    temp_path,
                    format="WEBP",
                    quality=IMAGE_QUALITY
                )

            if not valid_image(temp_path):
                raise ValueError("Generated WebP is invalid")

            target.parent.mkdir(parents=True, exist_ok=True)
            temp_path.replace(target)

            with credits_lock:
                credits[relative_path] = {
                    "id": photo_id,
                    "source": "Pexels",
                    "industry": item["industry"],
                    "niche": item["niche"],
                    "url": url,
                    "photo_page": (
                        f"https://www.pexels.com/photo/{photo_id}/"
                    ),
                    "license_reference": (
                        "https://www.pexels.com/license/"
                    ),
                    "modifications": (
                        "Cropped, resized and converted to WebP"
                    ),
                    "width": IMAGE_WIDTH,
                    "height": IMAGE_HEIGHT
                }

                save_credits()

            return "downloaded", relative_path, None

        except Exception as error:
            last_error = str(error)

            if temp_path.exists():
                temp_path.unlink()

            log(
                f"Retry {attempt}/{MAX_ATTEMPTS}: "
                f"{relative_path} - {error}"
            )

            if attempt < MAX_ATTEMPTS:
                time.sleep(attempt * 2)

    return "failed", relative_path, last_error


# ==========================================
# BUILD DOWNLOAD QUEUE
# ==========================================

tasks = []
invalid_niches = []
used_photo_ids = {}
duplicates = []

print("=" * 65)
print("APPLYJO PEXELS IMAGE DOWNLOADER")
print("=" * 65)

for item in manifest:

    source_file = ROOT / item["folder"] / "images.md"

    if not source_file.exists():
        invalid_niches.append(
            f"{item['niche']}: missing images.md"
        )
        continue

    urls = extract_urls(source_file)

    if len(urls) != IMAGES_PER_NICHE:
        invalid_niches.append(
            f"{item['niche']}: {len(urls)}/5 URLs"
        )
        continue

    output_folder = OUTPUT_ROOT / item["folder"]
    output_folder.mkdir(parents=True, exist_ok=True)

    shutil.copy2(
        source_file,
        output_folder / "images.md"
    )

    for index, url in enumerate(urls, start=1):

        photo_id = get_photo_id(url)

        if photo_id in used_photo_ids:
            duplicates.append({
                "photo_id": photo_id,
                "first_niche": used_photo_ids[photo_id],
                "second_niche": item["niche"]
            })

        used_photo_ids[photo_id] = item["niche"]

        tasks.append((item, index, url))


# ==========================================
# VERIFY REFERENCES BEFORE DOWNLOADING
# ==========================================

expected_images = len(manifest) * IMAGES_PER_NICHE

print(f"Industries: {len(set(i['industry'] for i in manifest))}")
print(f"Niches: {len(manifest)}")
print(f"Expected images: {expected_images}")
print(f"Image references: {len(tasks)}")
print(f"Unique photo IDs: {len(used_photo_ids)}")
print(f"Duplicate references: {len(duplicates)}")
print(f"Download workers: {DOWNLOAD_WORKERS}")
print(f"Output folder: {OUTPUT_ROOT}")

if invalid_niches:
    print("\nINVALID NICHES:")

    for problem in invalid_niches:
        print(problem)

    raise SystemExit(
        "\nFix the missing references before downloading."
    )

if duplicates:
    print("\nDUPLICATE PHOTO REFERENCES:")

    for duplicate in duplicates:
        print(duplicate)

shutil.copy2(
    MANIFEST_PATH,
    OUTPUT_ROOT / "niches.json"
)

print("\nStarting downloads...\n")


# ==========================================
# CONCURRENT DOWNLOADS
# ==========================================

downloaded = 0
skipped = 0
failed = 0
completed = 0

failures = []

with ThreadPoolExecutor(
    max_workers=DOWNLOAD_WORKERS
) as executor:

    futures = [
        executor.submit(download_image, task)
        for task in tasks
    ]

    for future in as_completed(futures):

        status, path, error = future.result()

        completed += 1

        if status == "downloaded":
            downloaded += 1

        elif status == "skipped":
            skipped += 1

        else:
            failed += 1

            failures.append({
                "path": path,
                "error": error
            })

        log(
            f"[{completed}/{len(tasks)}] "
            f"{status.upper()}: {path}"
        )


# ==========================================
# FINAL VERIFICATION
# ==========================================

verified_images = 0
completed_niches = 0
missing_images = []

for item in manifest:

    folder = OUTPUT_ROOT / item["folder"]
    urls = extract_urls(ROOT / item["folder"] / "images.md")
    niche_count = 0

    for index, url in enumerate(urls, start=1):

        target = folder / f"image-{index}.webp"
        relative_path = str(target.relative_to(OUTPUT_ROOT))

        credit = credits.get(relative_path, {})

        if (
            target.exists()
            and valid_image(target)
            and credit.get("id") == get_photo_id(url)
            and credit.get("url") == url
        ):
            verified_images += 1
            niche_count += 1

        else:
            missing_images.append(relative_path)

    if niche_count == IMAGES_PER_NICHE:
        completed_niches += 1


report = {
    "expected_images": expected_images,
    "verified_images": verified_images,
    "completed_niches": completed_niches,
    "total_niches": len(manifest),
    "downloaded": downloaded,
    "skipped": skipped,
    "failed": failed,
    "duplicates": duplicates,
    "failures": failures,
    "missing_images": missing_images,
    "execution_time_seconds": round(
        time.time() - start_time, 2
    )
}

(OUTPUT_ROOT / "download_report.json").write_text(
    json.dumps(report, indent=2)
)

print("\n" + "=" * 65)
print("FINAL RESULTS")
print("=" * 65)

print(f"New downloads: {downloaded}")
print(f"Already downloaded: {skipped}")
print(f"Failed downloads: {failed}")
print(f"Verified images: {verified_images}/{expected_images}")
print(f"Completed niches: {completed_niches}/{len(manifest)}")
print(f"Source records: {len(credits)}")
print(f"Duplicate references: {len(duplicates)}")
print(f"Execution time: {time.time() - start_time:.2f} seconds")

if verified_images == expected_images:
    print("\nALL IMAGES DOWNLOADED AND TECHNICALLY VERIFIED!")
else:
    print("\nSome images are missing or invalid.")

    for path in missing_images:
        print(f"MISSING: {path}")

print(f"\nOutput: {OUTPUT_ROOT}")
print("=" * 65)