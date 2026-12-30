import streamlit as st
from guest_ui import render_guest_view

st.set_page_config(page_title="AI Event Photo Finder", page_icon="📸")
st.title("📸 AI Event Photo Finder")

event_name = st.query_params.get("event", "").strip()

if not event_name:
    st.error("Event not found. Please scan a valid event QR code or pass ?event=<name> in the URL.")
    st.stop()

render_guest_view(event_name)
