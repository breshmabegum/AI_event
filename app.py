import io
import os
import requests
import streamlit as st
from PIL import Image
import cloudinary.uploader

import cloudinary_config  # noqa: F401 - configures Cloudinary on import
from face_match import DEFAULT_THRESHOLD, find_matching_photos, load_face_analyzer
from generate_qr import create_event_qr

APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "https://aievent-9r4td9pqyvrc4z59kf7imy.streamlit.app",
)

st.set_page_config(page_title="AI Event Photo Finder", page_icon="📸")
st.title("📸 AI Event Photo Finder")


@st.cache_resource
def get_face_analyzer():
    return load_face_analyzer()


query_event = st.query_params.get("event", "").strip()

if query_event == "":
    # Organizer Mode
    event_name = st.text_input("Enter Event Name").strip()

    uploaded_files = st.file_uploader(
        "Upload Event Photos",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
    )

    if st.button("Upload"):
        if not event_name:
            st.error("Please enter event name")
        elif not uploaded_files:
            st.error("Please upload photos")
        else:
            uploaded_urls = []
            with st.spinner("Uploading photos to Cloudinary..."):
                for file in uploaded_files:
                    image = Image.open(file).convert("RGB")
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=75, optimize=True)
                    buffer.seek(0)

                    result = cloudinary.uploader.upload(buffer, folder=event_name)
                    uploaded_urls.append(result["secure_url"])

            st.session_state["uploaded_urls"] = uploaded_urls
            st.success(f"{len(uploaded_urls)} photo(s) uploaded successfully to Cloudinary!")

    if st.button("Generate QR Code"):
        if not event_name:
            st.error("Please enter event name before generating a QR code")
        else:
            qr_path = create_event_qr(event_name, base_url=APP_BASE_URL)
            st.success("QR Code Generated Successfully!")
            st.write(f"Event Link: `{APP_BASE_URL.rstrip('/')}/?event={event_name}`")
            st.image(qr_path, caption=f"QR Code for {event_name}")

    if "uploaded_urls" in st.session_state and st.session_state["uploaded_urls"]:
        st.subheader("Uploaded Photos")
        for url in st.session_state["uploaded_urls"]:
            st.image(url, width=250)

    if event_name:
        st.info(f"Guest view preview: {APP_BASE_URL.rstrip('/')}/?event={event_name}")
else:
    event_name = query_event
    st.info(f"Event: **{event_name}**")

    # Guest Selfie Section (only shown when scanned via ?event=<name>)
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
            elif matched_photos:
                st.session_state["matched_photos"] = matched_photos
            else:
                st.session_state["matched_photos"] = []
                st.warning("No matching photos found. Try lowering the sensitivity slider.")

    if "matched_photos" in st.session_state and st.session_state["matched_photos"]:
        st.success(f"Found {len(st.session_state['matched_photos'])} Matched Photo(s)")
        for idx, photo in enumerate(st.session_state["matched_photos"]):
            try:
                resp = requests.get(photo, timeout=15)
                resp.raise_for_status()
                st.image(resp.content, caption="Matched Photo", width=300)
                st.download_button(
                    label="Download Photo",
                    data=resp.content,
                    file_name=os.path.basename(photo) or f"matched_photo_{idx + 1}.jpg",
                    mime="image/jpeg",
                    key=f"dl_{idx}_{photo}",
                )
            except requests.RequestException:
                st.image(photo, caption="Matched Photo", width=300)
