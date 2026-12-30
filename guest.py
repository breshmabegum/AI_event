import hashlib
import os
from io import BytesIO
import requests
import streamlit as st
from PIL import Image

from face_match import DEFAULT_THRESHOLD, find_matching_photos, load_face_analyzer

st.set_page_config(page_title="AI Event Photo Finder", page_icon="📸")
st.title("📸 AI Event Photo Finder")


@st.cache_resource
def get_face_analyzer():
    return load_face_analyzer()


event_name = st.query_params.get("event", "").strip()

if not event_name:
    st.error("Event not found. Please scan a valid event QR code or pass ?event=<name> in the URL.")
    st.stop()

st.write("Event:", event_name)
st.header("🤳 Guest Selfie Upload")

selfie = st.file_uploader(
    "Upload Your Selfie",
    type=["jpg", "jpeg", "png"],
    key="selfie",
)

threshold = st.slider(
    "Face Match Sensitivity (lower = more matches, higher = stricter)",
    min_value=0.25,
    max_value=0.75,
    value=DEFAULT_THRESHOLD,
    step=0.05,
)

if selfie is not None:
    selfie_bytes = selfie.getvalue()
    selfie_hash = hashlib.md5(selfie_bytes).hexdigest()
    os.makedirs("selfies", exist_ok=True)
    selfie_path = os.path.join("selfies", selfie.name)
    with open(selfie_path, "wb") as f:
        f.write(selfie_bytes)

    st.image(selfie_bytes, caption="Your Selfie", width=200)

    refresh_clicked = st.button("🔄 Check for New Photos")
    if refresh_clicked:
        st.session_state.pop("last_match_key", None)

    cache_key = (event_name, selfie_hash, threshold)
    if st.session_state.get("last_match_key") != cache_key:
        with st.spinner("Finding your photos automatically..."):
            analyzer = get_face_analyzer()
            matched_photos, error = find_matching_photos(
                event_name=event_name,
                selfie_path=selfie_path,
                threshold=threshold,
                analyzer=analyzer,
            )

        st.session_state["last_match_key"] = cache_key
        st.session_state["match_error"] = error
        st.session_state["matched_images"] = []

        if matched_photos:
            loaded_images = []
            for photo_url in matched_photos:
                try:
                    resp = requests.get(photo_url, timeout=15)
                    resp.raise_for_status()
                    loaded_images.append((photo_url, resp.content))
                except requests.RequestException:
                    loaded_images.append((photo_url, None))
            st.session_state["matched_images"] = loaded_images

    if st.session_state.get("match_error"):
        st.error(st.session_state["match_error"])
    elif st.session_state.get("matched_images"):
        matched_images = st.session_state["matched_images"]
        st.success(f"Found {len(matched_images)} Matched Photo(s)")
        for idx, (photo_url, img_bytes) in enumerate(matched_images):
            if img_bytes:
                image = Image.open(BytesIO(img_bytes))
                st.image(image, caption="Matched Photo", use_container_width=True)
                st.download_button(
                    label="Download Photo",
                    data=img_bytes,
                    file_name=os.path.basename(photo_url) or f"matched_photo_{idx + 1}.jpg",
                    mime="image/jpeg",
                    key=f"dl_{idx}_{photo_url}",
                )
            else:
                st.error(f"Could not load image: {photo_url}")
    else:
        st.warning("No matching photos found. Try lowering the sensitivity slider.")
