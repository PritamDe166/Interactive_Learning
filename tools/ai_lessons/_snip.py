"""Load a code snippet from tools/ai_lessons/snippets/ so the page shows exactly the file that was run.

Snippets that call a model use the placeholder "anthropic:your-model-name" (and "anthropic:your-small-model");
tests swap those for a scripted model (see snippets/scripted.py)."""
from pathlib import Path

_DIR = Path(__file__).parent / 'snippets'


def snip(rel: str) -> str:
    return (_DIR / rel).read_text(encoding='utf-8').rstrip('\n')
