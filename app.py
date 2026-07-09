"""
Notes Generation Agent — Web UI

Run:  streamlit run app.py
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
from dotenv import load_dotenv

# Load .env file using absolute path relative to this file
PROJECT_ROOT = Path(__file__).parent.resolve()
load_dotenv(dotenv_path=PROJECT_ROOT / ".env")

from src.agent.topic_service import TopicNotesService
from src.models.schemas import Domain

st.set_page_config(
    page_title="AI/ML/DL Notes Generator",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 0.25rem;
    }
    .sub-header {
        color: #64748b;
        font-size: 1rem;
        margin-bottom: 2rem;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #2563eb, #7c3aed);
        color: white;
        border: none;
        padding: 0.6rem 2rem;
        font-weight: 600;
        border-radius: 8px;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown('<p class="main-header">📘 AI / ML / DL Notes Generator</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Enter a topic to generate detailed, printable study notes — one topic, one PDF.</p>',
    unsafe_allow_html=True,
)

if "service" not in st.session_state:
    st.session_state.service = TopicNotesService()

if not st.session_state.service.generator.is_available:
    st.warning(
        "Gemini API key not found. Create a `.env` file with `GEMINI_API_KEY=your-key` "
        "in the project folder, then refresh this page."
    )

if "generated" not in st.session_state:
    st.session_state.generated = None

col1, col2 = st.columns([2, 1])

with col1:
    topic = st.text_input(
        "Topic Name *",
        placeholder="e.g. Gradient Descent, Neural Networks, K-Means Clustering",
    )
    keywords_raw = st.text_input(
        "Keywords",
        placeholder="e.g. optimization, loss function, learning rate (comma-separated)",
    )

with col2:
    domain = st.selectbox(
        "Domain",
        ["Auto-detect", "AI", "ML", "DL", "General"],
    )

reference_links_raw = st.text_area(
    "Reference Links (optional)",
    placeholder="Paste Colab or any reference URLs, one per line.\nUsed as hints only — content comes from AI knowledge.",
    height=100,
)

generate = st.button("✨ Generate Notes", type="primary")

if generate:
    if not topic.strip():
        st.error("Please enter a topic name.")
    else:
        keywords = TopicNotesService.parse_keywords(keywords_raw)
        links = TopicNotesService.parse_links(reference_links_raw)
        domain_hint = None if domain == "Auto-detect" else Domain(domain)

        with st.spinner(f"Generating detailed notes for **{topic.strip()}**… This may take 30–60 seconds."):
            try:
                result = st.session_state.service.generate(
                    topic=topic.strip(),
                    keywords=keywords,
                    reference_links=links,
                    domain_hint=domain_hint,
                )
                st.session_state.generated = result
            except Exception as exc:
                st.session_state.generated = None
                st.error(f"Generation failed: {exc}")

if st.session_state.generated:
    result = st.session_state.generated
    notes = result.notes

    st.success(f"Notes ready for **{notes.topic}** [{notes.domain.value}]")

    tab_view, tab_download = st.tabs(["📄 View Document", "⬇️ Download PDF"])

    with tab_view:
        st.markdown("Preview of your printable notes:")
        components.html(result.html, height=720, scrolling=True)

    with tab_download:
        st.markdown("Download a print-ready PDF for this topic.")
        st.download_button(
            label=f"Download {result.filename}",
            data=result.pdf_bytes,
            file_name=result.filename,
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
        st.caption(f"PDF size: {len(result.pdf_bytes) / 1024:.1f} KB · Nothing saved to disk.")

    with st.expander("Document outline"):
        st.markdown(f"**Overview:** {notes.overview[:200]}…")
        if notes.key_concepts:
            st.markdown("**Key concepts:** " + ", ".join(c.title for c in notes.key_concepts))
        if notes.code_examples:
            st.markdown(f"**Code examples:** {len(notes.code_examples)}")
        if notes.reference_links:
            st.markdown("**References:**")
            for link in notes.reference_links:
                st.markdown(f"- {link}")
