import os
import sys
import cv2
import numpy as np
import requests
import cloudinary
import cloudinary.api
from insightface.app import FaceAnalysis

import cloudinary_config  # noqa: F401 - configures Cloudinary on import

DEFAULT_THRESHOLD = 0.45


def load_face_analyzer() -> FaceAnalysis:
    """Initialize and return the InsightFace analyzer."""
    analyzer = FaceAnalysis(
        name="buffalo_l",
        allowed_modules=["detection", "recognition"],
        providers=["CPUExecutionProvider"],
    )
    analyzer.prepare(ctx_id=-1)
    return analyzer


def fetch_event_photos(event_name: str) -> list[dict]:
    """Fetch all uploaded photos for an event from Cloudinary."""
    photos = []
    next_cursor = None

    while True:
        kwargs = {
            "type": "upload",
            "prefix": event_name,
            "max_results": 100,
        }
        if next_cursor:
            kwargs["next_cursor"] = next_cursor

        resources = cloudinary.api.resources(**kwargs)
        photos.extend(resources.get("resources", []))
        next_cursor = resources.get("next_cursor")
        if not next_cursor:
            break

    return photos


def find_matching_photos(
    event_name: str,
    selfie_path: str,
    threshold: float = DEFAULT_THRESHOLD,
    analyzer: FaceAnalysis | None = None,
) -> tuple[list[str], str | None]:
    """
    Match faces in Cloudinary event photos against the given selfie.

    Returns (matched_urls, error_message).
    """
    if not event_name:
        return [], "Event name is required."

    if not selfie_path or not os.path.exists(selfie_path):
        return [], "Selfie file not found. Please upload a selfie first."

    selfie_img = cv2.imread(selfie_path)
    if selfie_img is None:
        return [], "Cannot load selfie image. Please upload a valid JPG or PNG."

    if analyzer is None:
        analyzer = load_face_analyzer()

    selfie_faces = analyzer.get(selfie_img)
    if not selfie_faces:
        return [], "No face detected in the selfie. Please upload a clear front-facing selfie."

    selfie_embedding = selfie_faces[0].embedding
    selfie_norm = np.linalg.norm(selfie_embedding)
    if selfie_norm == 0:
        return [], "Could not extract valid face features from the selfie."

    try:
        photos = fetch_event_photos(event_name)
    except Exception as exc:
        return [], f"Failed to fetch event photos from Cloudinary: {exc}"

    if not photos:
        return [], f"No event photos found in Cloudinary for event '{event_name}'."

    matched_photos = []

    for photo in photos:
        image_url = photo.get("secure_url")
        if not image_url:
            continue

        try:
            response = requests.get(image_url, timeout=15)
            response.raise_for_status()
        except requests.RequestException:
            continue

        image_array = np.asarray(bytearray(response.content), dtype=np.uint8)
        img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if img is None:
            continue

        faces = analyzer.get(img)
        for face in faces:
            face_norm = np.linalg.norm(face.embedding)
            if face_norm == 0:
                continue

            similarity = float(
                np.dot(selfie_embedding, face.embedding) / (selfie_norm * face_norm)
            )
            if similarity >= threshold:
                if image_url not in matched_photos:
                    matched_photos.append(image_url)
                break

    return matched_photos, None


def main():
    if len(sys.argv) < 2:
        print("Usage: python face_match.py <event_name> [selfie_path] [threshold]")
        sys.exit(1)

    event_name = sys.argv[1]
    if len(sys.argv) >= 3:
        selfie_path = sys.argv[2]
    else:
        if not os.path.isdir("selfies") or not os.listdir("selfies"):
            print("No selfie found")
            sys.exit(1)
        files = sorted(
            (os.path.join("selfies", f) for f in os.listdir("selfies")),
            key=os.path.getmtime,
            reverse=True,
        )
        selfie_path = files[0]

    threshold = float(sys.argv[3]) if len(sys.argv) >= 4 else DEFAULT_THRESHOLD

    matched_photos, error = find_matching_photos(
        event_name=event_name,
        selfie_path=selfie_path,
        threshold=threshold,
    )

    if error:
        print(error)
        with open("matched.txt", "w") as f:
            f.write("")
        sys.exit(1)

    print(f"Matched Photos: {len(matched_photos)}")
    with open("matched.txt", "w") as f:
        for photo in matched_photos:
            f.write(photo + "\n")
    print("Program Finished")


if __name__ == "__main__":
    main()
