import sys
from pathlib import Path

# Ensure project root is on the import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.models.schemas import TopicNotes, ConceptBlock, DetailedBlock, CodeExample, Domain
from src.render.html_renderer import render_topic_html
from src.render.pdf_renderer import html_to_pdf_bytes

notes = TopicNotes(
    topic="Numpy – Arrays & Operations",
    domain=Domain.ML,
    keywords=["numpy", "arrays", "broadcasting", "vectorization"],
    overview="Numpy provides efficient arrays. Here's an example with quotes: “smart” and ‘curly’ quotes.",
    definition="Numpy is a library for numerical computing.",
    intuition="Think of arrays as fast lists.",
    key_concepts=[ConceptBlock(title="Array shapes", explanation="Shapes determine how arrays align." )],
    detailed_sections=[DetailedBlock(heading="Basics", content="Numpy arrays are created with np.array()\nThey preserve types.", bullet_points=["Create arrays", "Indexing", "Slicing"])],
    code_examples=[CodeExample(language="python", code='import numpy as np\narr = np.array([1,2,3])\nprint(arr)', explanation="Simple creation and print")],
    summary="Practice the basics.",
)

html = render_topic_html(notes)
pdf_bytes = html_to_pdf_bytes(html)
with open('test_output/sample_render.pdf', 'wb') as f:
    f.write(pdf_bytes)
print('Wrote test_output/sample_render.pdf', len(pdf_bytes), 'bytes')
