import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.topic_service import TopicNotesService

OUT = PROJECT_ROOT / 'output'
OUT.mkdir(exist_ok=True)

service = TopicNotesService()
print('Generator available:', service.generator.is_available)
if not service.generator.is_available:
    print('Generator not available: check GEMINI_API_KEY and network access in .env')
    sys.exit(1)

for topic in ('Numpy', 'Pandas'):
    print('Generating:', topic)
    try:
        result = service.generate(topic=topic, keywords=[], reference_links=[], domain_hint=None)
        path = OUT / result.filename
        with open(path, 'wb') as f:
            f.write(result.pdf_bytes)
        print('Wrote', path, len(result.pdf_bytes), 'bytes')
    except Exception as e:
        print('Failed:', topic, '->', e)
