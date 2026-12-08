"""Roger's reduced class-project entry point. No Node, AI actions, or account access."""

from pathlib import Path

import streamlit as st

from src.server.document_preview import SUPPORTED, preview
from roger_ui import apply_design, header
from roger_ui.courses import dashboard
from roger_ui.practice import tools
from src.python.reading_notes import (
    MAX_NOTE_CHARACTERS,
    MAX_NOTEBOOK_READINGS,
    export_notes,
    open_reading,
)

ASSETS = Path(__file__).resolve().parent / "public" / "assets"


def save_note(reading, widget_key):
    st.session_state.reading_notes[reading["id"]] = {
        "name": reading["name"],
        "text": st.session_state[widget_key],
    }


def notes_download():
    if any(entry["text"].strip() for entry in st.session_state.reading_notes.values()):
        st.download_button(
            "Download notes",
            data=export_notes(st.session_state.reading_notes),
            file_name="roger-reading-notes.txt",
            mime="text/plain",
            on_click="ignore",
            type="primary",
        )


@st.fragment
def notebook(reading):
    with st.container(key="roger_notebook"):
        st.subheader("Your notes")
        notes = st.session_state.reading_notes
        full = reading["id"] not in notes and len(notes) >= MAX_NOTEBOOK_READINGS
        if full:
            st.warning("This session holds notes for eight readings. Download them first.")
        widget_key = f"notes_{reading['id']}"
        st.text_area(
            "Write in your own words",
            value=notes.get(reading["id"], {}).get("text", ""),
            key=widget_key,
            height=400,
            max_chars=MAX_NOTE_CHARACTERS,
            disabled=full,
            on_change=save_note,
            args=(reading, widget_key),
        )
        st.caption("Notes stay in this session. Download them before closing the page.")
        notes_download()


def main():
    st.set_page_config(
        page_title="Roger",
        page_icon=str(ASSETS / "roger-peek.png"),
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    apply_design()
    header(ASSETS / "roger-peek.png")
    st.session_state.setdefault("reading_notes", {})
    if st.session_state.pop("open_reader", False):
        st.session_state.workspace = "Reader"
        st.session_state.upload_generation = st.session_state.get("upload_generation", 0) + 1
    workspace = st.radio(
        "Workspace",
        ["Courses", "Reader", "Study"],
        horizontal=True,
        key="workspace",
        label_visibility="collapsed",
    )
    if workspace == "Study":
        from roger_ui.studio import studio

        studio()
        return
    if workspace == "Courses":
        dashboard()
        return
    uploaded = st.file_uploader(
        "Open a course document",
        type=[ext[1:] for ext in SUPPORTED],
        key=f"upload-{st.session_state.get('upload_generation', 0)}",
    )
    source = (
        (uploaded.name, uploaded.getvalue()) if uploaded else st.session_state.get("course_reading")
    )
    if source is None:
        st.info("Choose a reading to begin.")
        notes_download()
    else:
        try:
            if uploaded and Path(uploaded.name).suffix.lower() not in (".pdf", ".txt"):
                previous = st.session_state.get("office_preview")
                if not previous or previous[0] != uploaded.file_id:
                    previous = (uploaded.file_id, preview(*source))
                    st.session_state.office_preview = previous
                source = previous[1]
            reading = open_reading(*source)
        except ValueError as error:
            st.error(str(error))
            notes_download()
        else:
            st.session_state.last_study_reading = source
            document, note_column = st.columns([2, 1], gap="large")
            with document:
                with st.container(key="roger_reading"):
                    st.subheader("Reading")
                    st.text(reading["name"])
                    if reading["kind"] == "pdf":
                        st.pdf(source[1], height=650, alt=reading["name"], key=reading["id"])
                    else:
                        st.text(reading["text"])
            with note_column:
                notebook(reading)
            tools(reading, source[1])


if __name__ == "__main__":
    main()
