import io
import os
import streamlit as st
from PIL import Image
import cloudinary.uploader

import cloudinary_config  # noqa: F401 - configures Cloudinary on import
from generate_qr import create_event_qr

APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "https://aievent-9r4td9pqyvrc4z59kf7imy.streamlit.app",
)

st.set_page_config(page_title="AI Event Photo Finder", page_icon="📸")
st.title("📸 AI Event Photo Finder")

query_event = st.query_params.get("event", "").strip()

if query_event == "":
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
    from guest_ui import render_guest_view

    render_guest_view(query_event)
