# Notes Generation Agent

Generate **detailed, printable PDF study notes** for AI, ML, and DL — **one topic at a time**, via a clean web UI.

## Quick Start

```bash
pip install -r requirements.txt
```

Create `.env` in the project folder:

```
GEMINI_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=gemini-2.5-flash
```

Launch the UI:

```bash
streamlit run app.py
```

Open the URL shown in the terminal (usually `http://localhost:8501`).

## How to Use

1. Enter a **topic name** (e.g. `Gradient Descent`, `CNNs`, `K-Means`)
2. Add optional **keywords** and **reference links** (Colab URLs are hints only)
3. Click **Generate Notes**
4. Choose:
   - **View Document** — read the formatted notes in the browser
   - **Download PDF** — get a print-ready PDF for that topic

Nothing is saved to disk — PDFs are generated in memory and downloaded directly.

## Features

- One topic → one detailed PDF
- LLM-generated content (definitions, intuition, code, applications)
- Syntax-highlighted Python code blocks
- Clean printable layout (A4, structured sections)
- Reference links used as optional hints, not copied verbatim

## Project Structure

```
├── app.py                      # Streamlit web UI (main entry point)
├── src/
│   ├── agent/topic_service.py  # In-memory generation pipeline
│   ├── content/topic_generator.py
│   ├── render/html_renderer.py # Beautiful HTML for preview
│   └── render/pdf_renderer.py  # HTML → PDF bytes
└── requirements.txt
```

## Legacy CLI

The old batch CLI still exists but the web UI is recommended:

```bash
python main.py generate -t "Neural Networks"
```
