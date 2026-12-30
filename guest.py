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

selfie_path = None
if selfie is not None:
    os.makedirs("selfies", exist_ok=True)
    selfie_path = os.path.join("selfies", selfie.name)
    with open(selfie_path, "wb") as f:
        f.write(selfie.getbuffer())
    st.success("Selfie Uploaded Successfully!")
    st.image(selfie, width=250)

threshold = st.slider(
    "Face Match Sensitivity (lower = more matches, higher = stricter)",
    min_value=0.25,
    max_value=0.75,
    value=DEFAULT_THRESHOLD,
    step=0.05,
)

if st.button("Find My Photos"):
    if not selfie_path:
        st.error("Please upload your selfie first.")
    else:
        with st.spinner("Scanning event photos for your face..."):
            analyzer = get_face_analyzer()
            matched_photos, error = find_matching_photos(
                event_name=event_name,
                selfie_path=selfie_path,
                threshold=threshold,
                analyzer=analyzer,
            )

        if error:
            st.error(error)
            st.session_state["matched_photos"] = []
        elif matched_photos:
            st.session_state["matched_photos"] = matched_photos
        else:
            st.session_state["matched_photos"] = []
            st.warning("No matching photos found. Try lowering the sensitivity slider.")

if "matched_photos" in st.session_state and st.session_state["matched_photos"]:
    st.success(f"Found {len(st.session_state['matched_photos'])} Matched Photo(s)")
    for idx, photo in enumerate(st.session_state["matched_photos"]):
        try:
            response = requests.get(photo, timeout=15)
            response.raise_for_status()
            image = Image.open(BytesIO(response.content))
            st.image(image, caption="Matched Photo", use_container_width=True)
            st.download_button(
                label="Download Photo",
                data=response.content,
                file_name=os.path.basename(photo) or f"matched_photo_{idx + 1}.jpg",
                mime="image/jpeg",
                key=f"dl_{idx}_{photo}",
            )
        except requests.RequestException:
            st.error(f"Could not load image: {photo}")
