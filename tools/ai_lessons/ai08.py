LESSON = {
    'crumb': 'AI8, Phase 3: RAG, a code guide',
    'summary': 'Turn text into vectors, measure how close two texts are, search a small collection, then store and filter the same data in a vector database.',
    'lede': [
        'An embedding turns a piece of text into a list of numbers. Texts with similar meaning get numbers that point in similar directions.',
        'Search becomes arithmetic: embed the question, find the stored vectors closest to it, return those texts.',
        'You will do the arithmetic by hand first, offline, then move to a vector store that handles storage and filters.',
    ],
    'flow_title': 'Search by meaning, in four steps',
    'flow': [
        ('1. Embed the documents', 'Once, when they are added. Each text becomes a vector.'),
        ('2. Store the vectors', 'Keep the text, the vector, and metadata such as the topic.'),
        ('3. Embed the question', 'The same embedding model, so the vectors are comparable.'),
        ('4. Find the closest', 'Cosine similarity, or a store’s equivalent, returns the top matches.'),
    ],
    'concepts': [
        ('What an embedding is', [
            ('p', 'An embedding model maps text to a fixed-length list of numbers. The length depends on the model, often a few hundred to a few thousand values.'),
            ('ul', [
                'Two texts about the same thing land close together, even if they share no words.',
                'Only compare vectors from the same model. Vectors from two models mean nothing to each other.',
                'The model is a choice: quality, cost, speed and whether it runs locally all differ.',
            ]),
            ('p', 'Every search in this lesson ranks by one of these two measures. Know which one your store uses before you read a score.'),
            ('cols', [
                ('Cosine similarity', [
                    'Compares direction, ignoring length',
                    'From -1 (opposite) to 1 (same direction)',
                    'The usual choice for text embeddings',
                ]),
                ('Euclidean distance', [
                    'Compares straight-line distance between points',
                    'Lower means closer, which is the reverse of similarity',
                    'Some stores default to it, so check which one you get',
                ]),
            ]),
            ('p', 'Use cosine unless your store documents otherwise, and do not compare scores across stores that use different measures.'),
        ]),
        ('What a vector store adds, and where to keep it', [
            ('ul', [
                'Persistence: the vectors are saved, not recomputed every run.',
                'Fast search over many vectors, through an index rather than a full scan.',
                'Metadata filters, such as "only shipping notes", applied with the search.',
            ]),
            ('cols', [
                ('Chroma', [
                    'Local and simple: the right choice for learning and small projects',
                    'Used in Step 3 of this lesson',
                ]),
                ('pgvector', [
                    'An extension for Postgres you may already run',
                    'Good when the vectors sit next to your other tables',
                ]),
                ('Qdrant', [
                    'A dedicated server, built for filters and scale',
                    'Worth it when search is a core product feature',
                ]),
            ]),
            ('p', 'The concepts above are the same in each store. Only the setup, the filter syntax and the scaling change.'),
        ]),
    ],
    'build_intro': 'Steps 1 and 2 are offline arithmetic with vectors you write by hand. Steps 3 to 5 use Chroma with those same vectors, so they run offline after `pip install chromadb`. Chroma can also turn text into vectors itself with a model it downloads on first use. This lesson avoids that, so every run gives the same result.',
    'steps': [
        {
            'title': 'Step 1: Cosine similarity by hand',
            'do': 'Create `vectors.py`. Write cosine similarity yourself, then check it against three cases you can predict: identical direction, perpendicular, and same direction with a different length.',
            'code': '''import math

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)

# self-checks
assert abs(cosine([1, 0], [1, 0]) - 1) < 1e-9      # same direction
assert abs(cosine([1, 0], [0, 1])) < 1e-9          # perpendicular: no similarity
assert cosine([1, 1], [2, 2]) > 0.999              # length does not matter
print("cosine checks passed")''',
            'expect': '`cosine checks passed`. Length is ignored, which is why cosine suits text: a long paragraph and a short one can still match.',
            'checks': [
                'Predict the result of `cosine([1, 2], [2, 1])` before you run it. Then run it.',
                'Explain why the three checks are chosen as they are, and what a failing one would tell you.',
            ],
        },
        {
            'title': 'Step 2: Search a small collection',
            'do': 'Add three short documents with hand-written vectors. The first dimension is about money, the second about shipping, the third about accounts. Search with a question vector and print the best matches.',
            'code': '''DOCS = {
    "Refunds take 5 business days.": [0.9, 0.1, 0.0],
    "Shipping is free over 50 dollars.": [0.1, 0.9, 0.1],
    "Reset your password from the login page.": [0.0, 0.2, 0.9],
}

def search(query_vec, docs, k=2):
    ranked = sorted(docs.items(), key=lambda kv: cosine(query_vec, kv[1]), reverse=True)
    return [(text, round(cosine(query_vec, vec), 3)) for text, vec in ranked[:k]]

print(search([0.85, 0.2, 0.05], DOCS))''',
            'expect': 'The refund sentence first, with a score near 0.99, then shipping with a score near 0.34.',
            'checks': [
                'Search with `[0.0, 0.1, 0.95]`. Which document wins, and does it match your intuition?',
                'Explain why a brute-force search like this stops being acceptable at millions of vectors.',
            ],
        },
        {
            'title': 'Step 3: The same search in Chroma',
            'do': 'Create `chroma_search.py`. Chroma stores the documents with their vectors and answers a query by distance. The collection uses cosine space, so the distance is one minus the cosine similarity, and lower means closer. The vectors are passed in, so the run is offline. In a real system an embedding model computes them.',
            'code': '''import chromadb

client = chromadb.Client()                       # in memory, for learning
notes = client.get_or_create_collection("support-notes", metadata={"hnsw:space": "cosine"})
notes.add(
    ids=["n1", "n2", "n3"],
    documents=[
        "Refunds take 5 business days.",
        "Shipping is free over 50 dollars.",
        "Reset your password from the login page.",
    ],
    embeddings=[[0.9, 0.1, 0.0], [0.1, 0.9, 0.1], [0.0, 0.2, 0.9]],
    metadatas=[{"topic": "billing"}, {"topic": "shipping"}, {"topic": "account"}],
)

# the question "how long do money returns take", as a vector
hits = notes.query(query_embeddings=[[0.85, 0.2, 0.05]], n_results=2)
print(hits["documents"][0])
print([round(d, 3) for d in hits["distances"][0]])''',
            'expect': 'The refund sentence first, then shipping. The distances are about 0.009 and 0.661: one minus the similarity, so lower means closer.',
            'checks': [
                'Run it twice. The output is the same, because the vectors are fixed.',
                'Remove `"hnsw:space": "cosine"` and run again. The collection then uses its default Euclidean distance: the numbers change, and the order here stays the same. Explain why the distance type must match the one you reasoned about.',
            ],
        },
        {
            'title': 'Step 4: Filter by metadata',
            'do': 'Add a filter, so the search only considers one topic. This is how a support bot answers a shipping question without reading refund policy.',
            'code': '''shipping_only = notes.query(
    query_embeddings=[[0.85, 0.2, 0.05]],
    n_results=2,
    where={"topic": "shipping"},
)
print(shipping_only["documents"][0])
assert all(m["topic"] == "shipping" for m in shipping_only["metadatas"][0])
print("filter check passed")''',
            'expect': 'Only the shipping sentence, even though the best match overall is a refund. Then `filter check passed`.',
            'checks': [
                'Name one case where a filter must not be used: a question that spans topics. What should the code do instead?',
            ],
        },
        {
            'title': 'Step 5: Break it: a question with no answer',
            'do': 'Ask something the collection cannot answer. Look at the distances, not just the top result. A store always returns its closest matches, even when none is close.',
            'code': '''off_topic = notes.query(query_embeddings=[[0.2, 0.2, 0.2]], n_results=3)   # "what is the weather in Lisbon", as a vector
for doc, dist in zip(off_topic["documents"][0], off_topic["distances"][0]):
    print(round(dist, 3), doc)

THRESHOLD = 0.2  # placeholder: tune this on your own questions, per model and per store
kept = [d for d, dist in zip(off_topic["documents"][0], off_topic["distances"][0]) if dist < THRESHOLD]
print("kept after threshold:", kept)''',
            'expect': 'Three documents, all at distances of about 0.3 to 0.36. None is below the threshold of 0.2, so kept is an empty list. The store returned its closest matches anyway.',
            'checks': [
                'Print the distances for three real questions and three off-topic ones. Choose a threshold that separates them, and write down what you chose.',
                'Explain why a threshold that works for one embedding model may fail for another.',
            ],
        },
        {
            'title': 'Step 6: Choose a store for a real project',
            'do': 'No code. Write a short decision for your own project, using the answers below as prompts. Keep it to five lines.',
            'code': None,
            'expect': 'A decision you can defend: which store, which embedding model, which metadata, and what you will measure first.',
            'checks': [
                'How many vectors will you store, and will they grow?',
                'Do you already run Postgres? If yes, pgvector may save a service.',
                'Do you need filters on several fields at once, and at what scale?',
                'Will the data stay on your machine, or must it run where your users are?',
            ],
        },
    ],
    'done': [
        'You can explain cosine similarity, and why it ignores the length of a vector.',
        'You have searched by meaning in Chroma, with a question that shares no words with the answer.',
        'You have applied a metadata filter, and know when not to use one.',
        'You can say what a similarity threshold does, and why it must be tuned.',
    ],
    'cheat': [
        ('Results are unrelated to the question', 'The embedding model may not suit the text, or the query was embedded with a different model'),
        ('A relevant document is never returned', 'The chunk may be too long or too short (AI9), or the wording may need query rewriting (AI11)'),
        ('The filter returns nothing', 'The metadata value does not match exactly. Print the stored metadata first'),
        ('Scores look fine, but answers are wrong', 'Distances rank documents; they do not check facts. Evaluate answers too (AI20)'),
        ('The store is slow at scale', 'Add an index, or move from a local store to pgvector or a server store'),
    ],
    'quiz': [
        ('Why does the query need the same embedding model as the documents?', 'Each model places text in its own space. Vectors from different models cannot be compared, so the results would be meaningless.'),
        ('Why can a semantic search find a refund sentence for a question about "money returns"?', 'The embeddings place both texts close together in meaning-space, even though they share no words. That is the point of an embedding.'),
        ('What does a metadata filter do that a similarity score cannot?', 'It restricts the candidates by an exact field, such as topic or date. A score ranks by closeness, but cannot exclude a whole category.'),
        ('Why is a threshold on distance not a guarantee of a correct answer?', 'It only tells you the match is close. A close chunk can still be the wrong fact, so the answer needs its own checks.'),
    ],
    'sources': 'Sources: the cosine similarity definition; the Chroma documentation for collections, add, query and where filters; the pgvector and Qdrant documentation for the store choices. Check current Chroma method names before you run step 3.',
}
