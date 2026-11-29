from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI9, Phase 3: RAG, a code guide',
    'summary': 'Load documents, split them into chunks that keep their meaning, attach metadata, and measure what a bad split does to a fact.',
    'lede': [
        'Retrieval can only return what was stored, so the chunks decide the answer quality. Many RAG failures start here.',
        'A chunk that is too big drowns the fact in noise. A chunk that is too small loses the sentence the fact lives in.',
        'You will build three chunkers and a loader, all offline, and check each one against numbers you can predict.',
    ],
    'flow_title': 'From file to searchable chunks',
    'flow': [
        ('1. Load', 'Read the files: text, Markdown, later PDF, Notion or web pages.'),
        ('2. Split', 'Cut each document into chunks, respecting its structure where possible.'),
        ('3. Overlap', 'Repeat a little text between neighbours, so a fact on a boundary survives.'),
        ('4. Tag', 'Attach the source, the chunk number and the heading to every chunk.'),
        ('5. Embed and store', 'Continue with AI8: embed each chunk and store it with its metadata.'),
    ],
    'concepts': [
        ('Three ways to split', [
            ('cols', [
                ('Fixed size', [
                    'Cut every N characters, with an overlap',
                    'Simple and predictable; ignores meaning',
                    'A fact that spans a cut is split across chunks',
                ]),
                ('By paragraph', [
                    'Keep paragraphs whole, and pack them up to a size',
                    'Respects how people wrote the text',
                    'Needs a fallback for paragraphs that are too long',
                ]),
                ('By heading', [
                    'Each section is a chunk, with its heading kept as metadata',
                    'Best for documentation, policies and manuals',
                    'Sections can be very uneven in length',
                ]),
            ]),
        ]),
        ('Overlap, size and metadata', [
            ('ul', [
                'Overlap copies a little text between neighbouring chunks, so a sentence cut in half still appears whole in one of them, if the overlap is longer than the sentence.',
                'Size is a trade-off: small chunks match precisely but lose context, large chunks keep context but dilute the match.',
                'There is no universal size. Measure it on your own questions (AI20 covers how).',
            ]),
            ('p', 'Store the source file, the chunk number and the section heading with every chunk. Those fields let you filter (AI8), cite the source in an answer, and find the document a bad answer came from.'),
        ]),
    ],
    'build_intro': 'Build `ingest.py`, one step at a time. Steps 1 to 5 run offline with a sample folder that the steps create. Step 6 lists the loaders you would use for PDFs and web pages; those need packages you install later.',
    'steps': [
        {
            'title': 'Step 1: A fixed-size splitter with overlap',
            'do': 'Create `ingest.py`. The splitter moves forward by size minus overlap, so every chunk shares its last characters with the next one. The checks use a text of exactly 500 characters, so you can predict the result.',
            'code': '''def chunk_fixed(text, size=200, overlap=40):
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    chunks, start, step = [], 0, size - overlap
    while start < len(text):
        chunks.append(text[start:start + size])
        if start + size >= len(text):
            break
        start += step
    return chunks

# self-checks on a 500-character text
text = "".join(chr(33 + i % 90) for i in range(500))
chunks = chunk_fixed(text, size=200, overlap=40)
assert len(chunks) == 3, len(chunks)
assert chunks[0][-40:] == chunks[1][:40]        # the overlap is really shared
assert "".join(c[:160] for c in chunks[:-1]) + chunks[-1] == text   # nothing is lost
print("fixed-size checks passed:", len(chunks), "chunks")''',
            'expect': '`fixed-size checks passed: 3 chunks`. The first two chunks each start 160 characters after the previous one.',
            'checks': [
                'Set `overlap=0`, then run the checks. Which assertion fails, and why does that show overlap is working?',
                'Predict how many chunks a 1,000-character text gives with size 200 and overlap 40, then run it.',
            ],
        },
        {
            'title': 'Step 2: A paragraph splitter that falls back',
            'do': 'Add `chunk_paragraphs`. It packs whole paragraphs up to a size. A paragraph longer than the size is split with the fixed splitter, so nothing is ever dropped.',
            'code': '''def chunk_paragraphs(text, max_chars=300):
    paras = [p.strip() for p in text.split("\\n\\n") if p.strip()]
    chunks, current = [], ""
    for p in paras:
        if len(p) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(chunk_fixed(p, size=max_chars, overlap=0))
        elif len(current) + len(p) + 2 <= max_chars:
            current = (current + "\\n\\n" + p).strip()
        else:
            if current:
                chunks.append(current)
            current = p
    if current:
        chunks.append(current)
    return chunks

# self-checks
short_paras = "First paragraph.\\n\\nSecond paragraph.\\n\\nThird paragraph."
assert chunk_paragraphs(short_paras, max_chars=300) == ["First paragraph.\\n\\nSecond paragraph.\\n\\nThird paragraph."]
assert len(chunk_paragraphs(short_paras, max_chars=25)) == 3
long_para = "word " * 200
assert "".join(chunk_paragraphs(long_para, max_chars=100)).replace("\\n", "").count("word") == 200
print("paragraph checks passed")''',
            'expect': '`paragraph checks passed`. Short paragraphs pack together, and a long paragraph is split without losing a word.',
            'checks': [
                'Explain why the long-paragraph check counts "word" and not characters.',
                'Lower `max_chars` below the length of one paragraph. Confirm no characters are lost, then find a chunk that cuts a word in half.',
            ],
        },
        {
            'title': 'Step 3: Split by heading, and keep the heading',
            'do': 'Add `chunk_by_heading`. Each top-level heading (a line that starts with `# `) starts a new section, and the heading becomes metadata for every chunk under it. Lines that start with `##` stay in the body.',
            'code': '''def chunk_by_heading(text):
    sections, title, body = [], "intro", []
    for line in text.splitlines():
        if line.startswith("# "):
            if body:
                sections.append((title, "\\n".join(body).strip()))
            title, body = line[2:].strip(), []
        else:
            body.append(line)
    if body:
        sections.append((title, "\\n".join(body).strip()))
    return [{"heading": h, "text": t} for h, t in sections if t]

# self-check
doc = "Intro line.\\n# Refunds\\nRefunds take 5 business days.\\n# Shipping\\nShipping is free over 50 dollars."
parts = chunk_by_heading(doc)
assert [p["heading"] for p in parts] == ["intro", "Refunds", "Shipping"]
assert parts[1]["text"] == "Refunds take 5 business days."
print("heading checks passed:", [p["heading"] for p in parts])''',
            'expect': '`heading checks passed: [\'intro\', \'Refunds\', \'Shipping\']`.',
            'checks': [
                'Add a section with no body text. Confirm it is skipped, and say whether that is the right behaviour for a policy document.',
            ],
        },
        {
            'title': 'Step 4: Load a folder and tag every chunk',
            'do': 'Add `load_docs`. The step first writes a small sample folder, so you have real files to load. Every chunk gets its source file, its chunk number and its heading.',
            'code': '''from pathlib import Path

def load_docs(folder):
    docs = []
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        for heading in chunk_by_heading(text):
            for i, piece in enumerate(chunk_paragraphs(heading["text"], max_chars=300)):
                docs.append({"text": piece, "source": path.name,
                             "heading": heading["heading"], "chunk": i})
    return docs

# create a sample folder to load
sample = Path("sample_docs")
sample.mkdir(exist_ok=True)
(sample / "policy.md").write_text(
    "# Refunds\\nRefunds take 5 business days.\\n\\nRefunds go back to the original card.\\n"
    "# Shipping\\nShipping is free over 50 dollars.\\n",
    encoding="utf-8",
)

docs = load_docs(sample)
for d in docs:
    print(d["source"], d["heading"], d["chunk"], "|", d["text"][:40].replace("\\n", " "))
assert all({"text", "source", "heading", "chunk"} <= d.keys() for d in docs)''',
            'expect': 'Two chunks from `policy.md`, each tagged with its heading. The two refund paragraphs fit in one chunk under the Refunds heading; shipping has its own chunk.',
            'checks': [
                'Add a second file. Confirm the source name changes on its chunks, and nothing from the first file is mixed in.',
                'Explain what the `chunk` number is for when you show a citation to a user.',
            ],
        },
        {
            'title': 'Step 5: Break it: a fact split across two chunks',
            'do': 'Choose a chunk size that cuts a sentence in half, and find the fact in the chunks. Then repeat with overlap, and see whether the fact survives whole in one chunk.',
            'code': '''fact = "Refunds take 5 business days to reach the original card."
text = ("Padding sentence about nothing much. " * 6) + fact + " " + ("More padding. " * 6)

for size, overlap in [(120, 0), (120, 60)]:
    chunks = chunk_fixed(text, size=size, overlap=overlap)
    whole = any(fact in c for c in chunks)
    print(f"size {size}, overlap {overlap}: {len(chunks)} chunks, fact whole in one? {whole}")''',
            'expect': 'With no overlap, the fact is not whole in any chunk (4 chunks, `False`). With overlap 60, the same text gives 6 chunks and the fact is whole in one of them (`True`). The exact result depends on the padding, which is the point of the next check.',
            'checks': [
                'Change the padding until the fact is whole with no overlap. Explain why that result is luck, not design.',
                'Pick a size and overlap for your own documents, and write down how you would test it.',
            ],
        },
        {
            'title': 'Step 6: Loaders for PDF, Notion and web pages',
            'do': 'Nothing here runs offline. Install the loader, then run the code on a PDF you have. Check its output by hand before you embed anything. Start with a PDF, because its text is the hardest to get right.',
            'code': '''# pip install langchain-community pypdf
from langchain_community.document_loaders import PyPDFLoader

pages = PyPDFLoader("handbook.pdf").load()
print(len(pages), "pages")
print(pages[0].metadata)      # source and page number: keep both
print(pages[0].page_content[:200])''',
            'expect': 'The number of pages, metadata with the source and page, and the first 200 characters of text. Check that the text reads in the right order.',
            'checks': [
                'Find one page where the text order is wrong or a table is garbled. Decide whether to fix it, skip it, or flag it in the metadata.',
                'Name the metadata you would keep from a Notion page or a web page, and why.',
            ],
        },
    {'title': 'Step 7: Split where the meaning changes', 'do': '**Semantic chunking** cuts where adjacent sentences stop being similar, instead of at a fixed size. The stand-in embedding here counts words so it runs offline; with the embedding model from AI8 the same code catches paraphrases. Heading-based splitting (step 3) plus parent retrieval (AI11) is the **hierarchical** approach.', 'code': snip('ai09/semantic_chunks.py'), 'expect': 'Three chunks: refunds, shipping, and passwords, each kept whole although the sentences have different lengths.', 'checks': ['Raise the threshold to 0.3 and watch the refund sentences split apart. What does the threshold trade off?', 'Swap `embed` for a real embedding model and compare the cuts on one of your own documents.']},
    ],
    'done': [
        'You can explain the trade-off between chunk size and precision, and between overlap and duplication.',
        'Your splitters pass their self-checks, and none of them loses a character.',
        'Every chunk carries its source, heading and chunk number.',
        'You have seen a fact split across chunks, and know how overlap changes that.',
    ],
    'cheat': [
        ('Answers miss a fact that is in the document', 'The fact may be split across chunks. Check the chunks around it, then add overlap or split by structure'),
        ('Answers are vague and wordy', 'Chunks are too large. Make them smaller, and keep the metadata so the answer can still cite its source'),
        ('Results repeat the same text', 'Overlap is too large, or the same file was loaded twice. Check the sources'),
        ('A PDF gives garbled text', 'Check the loader output by hand first. Garbled text becomes garbled embeddings'),
        ('You cannot tell where an answer came from', 'Missing metadata. Add source, heading and chunk number at ingest time, not later'),
    ],
    'quiz': [
        ('What does overlap protect against?', 'A fact that sits on a chunk boundary. If the overlap is longer than the fact, it appears whole in at least one neighbouring chunk.'),
        ('Why does a paragraph splitter need a fallback?', 'A paragraph longer than the limit cannot fit in one chunk. The fallback splits it, so no text is dropped.'),
        ('Why keep the heading as metadata rather than only in the text?', 'The heading can be used for filters and citations. It also tells the model what the chunk is about.'),
        ('Your answers are wrong, and the right text is in the document. Where do you look first?', 'At the chunks: find the chunk that holds the fact, and check whether the fact was split or buried in a large chunk.'),
    ],
    'sources': 'Sources: the chunking and overlap practice used in standard RAG guides; the LangChain document loader documentation (PyPDFLoader). Check the current loader names and package names before you install them.',
}
