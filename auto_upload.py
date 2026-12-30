import io
import json
import os
import sys
import time
from PIL import Image
import cloudinary.uploader

import cloudinary_config  # noqa: F401 - configures Cloudinary on import

SUPPORTED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
POLL_INTERVAL_SECONDS = 3


def load_uploaded_log(log_path: str) -> set[str]:
    """Load the set of already-uploaded file paths."""
    if os.path.exists(log_path):
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except (json.JSONDecodeError, OSError):
            return set()
    return set()


def save_uploaded_log(log_path: str, uploaded_files: set[str]) -> None:
    """Persist the set of uploaded file paths."""
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(sorted(uploaded_files), f, indent=2)


def upload_photo(file_path: str, event_name: str) -> str:
    """Convert photo to RGB JPEG and upload to Cloudinary under event_name folder."""
    image = Image.open(file_path).convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85, optimize=True)
    buffer.seek(0)
    result = cloudinary.uploader.upload(buffer, folder=event_name)
    return result["secure_url"]


def watch_and_upload(event_name: str, watch_folder: str) -> None:
    """Continuously watch watch_folder and upload new camera photos to Cloudinary."""
    os.makedirs(watch_folder, exist_ok=True)
    log_path = os.path.join(watch_folder, f".uploaded_{event_name}.json")
    uploaded_files = load_uploaded_log(log_path)

    print(f"Watching folder: {os.path.abspath(watch_folder)}")
    print(f"Target Cloudinary event folder: {event_name}")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            for entry in sorted(os.listdir(watch_folder)):
                if entry.startswith("."):
                    continue
                if not entry.lower().endswith(SUPPORTED_EXTENSIONS):
                    continue

                full_path = os.path.join(watch_folder, entry)
                if not os.path.isfile(full_path) or full_path in uploaded_files:
                    continue

                # Brief wait so camera/tether transfer finishes writing the file
                time.sleep(0.5)
                try:
                    url = upload_photo(full_path, event_name)
                    uploaded_files.add(full_path)
                    save_uploaded_log(log_path, uploaded_files)
                    print(f"[UPLOADED] {entry} -> {url}")
                except Exception as exc:
                    print(f"[RETRY LATER] {entry}: {exc}")

            time.sleep(POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nAuto-upload stopped.")


def main():
    if len(sys.argv) < 3:
        print("Usage: python auto_upload.py <event_name> <camera_folder_path>")
        print("Example: python auto_upload.py wedding C:\\Users\\Reshma\\Pictures\\EventCamera")
        sys.exit(1)

    event_name = sys.argv[1].strip()
    watch_folder = sys.argv[2].strip()
    if not event_name:
        print("Error: event_name cannot be empty.")
        sys.exit(1)

    watch_and_upload(event_name, watch_folder)


if __name__ == "__main__":
    main()
