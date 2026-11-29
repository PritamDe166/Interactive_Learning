from ai_lessons._snip import snip

LESSON = {
    'crumb': 'AI11, Phase 3: RAG, a code guide',
    'summary': 'Improve retrieval: combine keyword and vector search with reciprocal rank fusion, rewrite queries, and return the parent section when a small chunk matches.',
    'lede': [
        'Vector search finds meaning but can miss exact words, such as a product code. Keyword search finds exact words but misses paraphrases.',
        'Hybrid search runs both and merges the two rankings. Many production RAG systems use it.',
        'You will build the merge, test it on a case where one method alone fails, and add query rewriting and parent retrieval.',
    ],
    'flow_title': 'Hybrid retrieval, step by step',
    'flow': [
        ('1. Keyword ranking', 'Score documents by exact shared words, such as SKU-4471.'),
        ('2. Vector ranking', 'Score documents by closeness of meaning (AI8).'),
        ('3. Fuse the rankings', 'Reciprocal rank fusion rewards documents that rank high in either list.'),
        ('4. Rewrite the query', 'Try a few phrasings, then fuse all their results.'),
        ('5. Return the parent', 'Give the model the section around the matched chunk.'),
    ],
    'concepts': [
        ('Why one method is not enough, and what fixes it', [
            ('cols', [
                ('Keyword search', [
                    'Exact: finds SKU-4471, a name or an error code',
                    'Blind to paraphrase: "money back" will not match "refund"',
                ]),
                ('Vector search', [
                    'Meaning: finds "money back" when the text says "refunds"',
                    'Weak on exact codes and rare names, which embeddings blur',
                ]),
            ]),
            ('p', 'Hybrid search keeps both strengths. The hard part is merging two lists whose scores are not comparable, which rank-based fusion solves.'),
            ('ul', [
                '**Reciprocal rank fusion** scores each document by 1 divided by (60 plus its rank) in each list, then adds the results. It uses ranks, so the scales do not matter.',
                '**Query rewriting** asks the model, or a rule, for a few phrasings of the question. Each phrasing searches, and the results are fused.',
                '**Re-ranking** scores the top results again with a stronger model. It is slower, so it runs on a short list only.',
                '**Parent retrieval** matches a small chunk for precision, then returns its larger parent section for context.',
            ]),
        ]),
    ('Re-ranking, HyDE and multi-query', [('ul', ['**BM25** is the standard keyword ranker: it rewards rare words and does not over-reward repeated ones. Use it for the keyword side of hybrid search.', '**Multi-query** asks a model for several phrasings of the question and searches with each; **HyDE** searches with a hypothetical answer, which often uses the documents’ vocabulary.', '**Re-ranking** reads the question and each candidate together, which a vector or keyword score cannot. Dedicated cross-encoder re-rankers do this fast; a chat model can do it too, at a higher cost.'])]),
    ],
    'build_intro': 'Build `retrieval.py` in one file, one step at a time. Every step is offline. The vectors are hand-written, so you can predict the rankings.',
    'steps': [
        {
            'title': 'Step 1: Keyword ranking',
            'do': 'Create `retrieval.py`. Rank documents by how many query words they contain. Exact codes like SKU-4471 count as words.',
            'code': '''import math
import re

DOCS = {
    "d1": "Order SKU-4471 ships from the Lisbon warehouse.",
    "d2": "Returns are processed by our second site in Porto.",
    "d3": "Refunds take 5 business days to reach the original card.",
}
VECTORS = {"d1": [0.2, 0.1, 0.9], "d2": [0.9, 0.1, 0.1], "d3": [0.1, 0.9, 0.0]}

STOP = {"the", "is", "for", "to", "a", "an", "of", "on", "in", "and", "from", "do", "how", "what", "where", "my", "your", "it"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9-]+", text.lower()) if w not in STOP}

def keyword_rank(query, docs=DOCS):
    q = words(query)
    scores = {doc_id: len(q & words(text)) for doc_id, text in docs.items()}
    return [d for d, s in sorted(scores.items(), key=lambda kv: kv[1], reverse=True) if s > 0]

QUERY = "where is the Lisbon warehouse for SKU-4471?"
print("keyword:", keyword_rank(QUERY))
assert keyword_rank(QUERY)[0] == "d1"''',
            'expect': 'Only d1 is returned. It shares the SKU, the warehouse and Lisbon with the query. The other two share no words, so they are not returned.',
            'checks': [
                'Ask "what is the money back policy?". Keyword search returns nothing useful. Explain why, in one sentence.',
            ],
        },
        {
            'title': 'Step 2: Vector ranking',
            'do': 'Add the cosine function from AI8 and rank the same documents by their hand-written vectors. The query vector is the number you choose for meaning.',
            'code': '''def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

def vector_rank(query_vec, vectors=VECTORS):
    scores = {doc_id: cosine(query_vec, v) for doc_id, v in vectors.items()}
    return sorted(scores, key=scores.get, reverse=True)

QUERY_VEC = [0.85, 0.05, 0.2]   # "a Lisbon warehouse", by meaning
print("vector: ", vector_rank(QUERY_VEC))''',
            'expect': 'The vector ranking puts d2 first, the Porto returns document, because the query vector you wrote sits closest to it. d1 is second. A ranking is only as good as the vectors you chose.',
            'checks': [
                'Set the query vector to match d3 instead. Predict the ranking, then run it.',
            ],
        },
        {
            'title': 'Step 3: Fuse the two rankings',
            'do': 'Add reciprocal rank fusion. A document that appears high in either list gets a good fused score. Fusion needs no score scaling, because it uses only the ranks.',
            'code': '''def rrf(rankings, k=60):
    scores = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=scores.get, reverse=True)

fused = rrf([keyword_rank(QUERY), vector_rank(QUERY_VEC)])
print("hybrid: ", fused)
assert fused[0] == "d1"        # strong in both lists, so it wins the fusion
assert set(fused) == {"d1", "d2", "d3"}
print("rrf checks passed")''',
            'expect': 'The hybrid ranking starts with d1: the keyword list has it first, and the vector list has it second. Then d2 and d3. `rrf checks passed`.',
            'checks': [
                'Change `k` to 1 and then to 1000. Explain how the top result changes, or does not, and why.',
                'Explain why RRF needs no score weights, unlike a weighted sum, and say what k still controls.',
            ],
        },
        {
            'title': 'Step 4: Rewrite the query',
            'do': 'Add a simple rewriter that produces phrasings of the question. In production a model writes the rewrites; here a small rule does, so the step runs offline. Fuse the results of all phrasings.',
            'code': '''SYNONYMS = {"money back": ["refunds"], "refund": ["refunds"], "ship": ["shipping", "delivery"]}

def rewrite(query):
    variants = [query]
    lowered = query.lower()
    for phrase, alternatives in SYNONYMS.items():
        if phrase in lowered:
            for alt in alternatives:
                variants.append(lowered.replace(phrase, alt))
    return variants

def search_with_rewrites(query, query_vec):
    rankings = []
    for variant in rewrite(query):
        rankings.append(keyword_rank(variant))
    rankings.append(vector_rank(query_vec))
    return rrf(rankings)

print(rewrite("money back policy"))
print("rewritten hybrid:", search_with_rewrites("money back policy", [0.1, 0.9, 0.0]))''',
            'expect': 'The rewrites include "refunds policy", and the top result is d3, the refund document, which the original words alone would miss.',
            'checks': [
                'Remove the vector ranking from `search_with_rewrites`, then run it again. The keyword rewrites should still find d3. Explain what the vector step adds.',
                'Explain why rewrites can make a search worse. Give one example.',
            ],
        },
        {
            'title': 'Step 5: Parent retrieval',
            'do': 'Store small chunks for matching and their larger parent for the answer. The match is precise; the context the model sees is complete.',
            'code': '''PARENTS = {
    "sec-returns": "Returns: items can be returned within 30 days. Refunds take 5 business days to reach the original card. Store credit is instant.",
}
CHILDREN = {
    "c1": ("Refunds take 5 business days to reach the original card.", "sec-returns"),
    "c2": ("Store credit is instant.", "sec-returns"),
}

def parent_retrieve(query):
    q = words(query)
    best = max(CHILDREN, key=lambda c: len(q & words(CHILDREN[c][0])))
    parent_id = CHILDREN[best][1]
    return CHILDREN[best][0], PARENTS[parent_id]

match, context = parent_retrieve("how long do refunds take")
print("matched:", match)
print("sent to the model:", context)
assert "30 days" in context''',
            'expect': 'The matched sentence is the refund sentence. The text sent to the model is the whole returns section, including the 30-day rule.',
            'checks': [
                'Explain the cost of parent retrieval: what gets bigger, and what the model now reads that it did not before.',
            ],
        },
        {
            'title': 'Step 6: Break it: keyword search only',
            'do': 'Remove the vector ranking and test the two queries below. Then add it back. Write down which queries needed hybrid search.',
            'code': '''queries = [
    "where is the Lisbon warehouse for SKU-4471?",   # exact code: keyword helps
    "what is the money back policy?",                # paraphrase: vectors help
]
for q in queries:
    print(q)
    print("   keyword only:", keyword_rank(q)[:2])''',
            'expect': 'The first query returns d1 only. The paraphrase returns an empty list, so the refund document is missed. That is the case hybrid search and rewriting exist to cover.',
            'checks': [
                'Pick two queries from your own notes: one with an exact name or code, one with a paraphrase. Run both methods on each.',
            ],
        },
    {'title': 'Step 7: BM25, multi-query, HyDE and re-ranking', 'do': 'Put the three upgrades together. BM25 alone finds nothing for “money back”, because the documents say “refunds”. Multi-query and HyDE add phrasings in the documents’ own words, rank fusion merges the results, and a model re-ranks the shortlist. Install your provider package, set its key, and replace `your-model-name`; with no key, swap in the workshop’s `ScriptedModel`. Install `rank_bm25`.', 'code': snip('ai11/bm25_multiquery_rerank.py'), 'expect': '`bm25: []`, then a fused list led by `refunds.md`, then the re-ranked top two. The paraphrase that keyword search missed is found.', 'checks': ['Run `keyword_search("SKU-4471 refund")` and confirm BM25 still wins on exact codes.', 'Count the model calls per question. Decide where you would spend them: rewrites, HyDE or re-ranking.']},
    ],
    'done': [
        'You can explain why keyword and vector search fail on different queries.',
        'Your fused ranking puts documents that score well in both lists at the top.',
        'You have seen query rewriting and parent retrieval work, and can name what each costs.',
        'You can say when re-ranking is worth its extra latency.',
    ],
    'cheat': [
        ('An exact code or name is never found', 'Add keyword search. Vector search alone blurs rare tokens'),
        ('Paraphrased questions find nothing', 'Add vector search, or query rewriting'),
        ('The right chunk is found but the answer is thin', 'Use parent retrieval, so the model reads the surrounding section'),
        ('The top results look right but are in the wrong order', 'Add a re-ranker over the top 20 to 50 candidates, not the whole collection'),
        ('Latency doubled after adding rewrites', 'Each rewrite is another search. Limit the number of rewrites, and run them in parallel'),
    ],
    'quiz': [
        ('Why does reciprocal rank fusion not need score scaling?', 'It uses only each document’s rank in each list. Ranks are comparable across methods even when the raw scores are not.'),
        ('What does a document that ranks 5th in both lists get, compared with one that ranks 1st in one list only?', 'Depends on k. With k at 60, the 5th-in-both document gets two terms of about 1/65 each, so it can beat a single first place. Fusion rewards agreement.'),
        ('Why is parent retrieval useful even though the small chunk matched?', 'The small chunk is precise for matching, but the answer often needs the sentences around it. The parent gives the model that context.'),
        ('Why is re-ranking applied to a short list only?', 'A re-ranker scores each candidate with a model call or a heavier model. Doing that for every document in the collection would be too slow and costly.'),
    ],
    'sources': 'Sources: reciprocal rank fusion as published by Cormack and colleagues (k = 60 is the common default); standard hybrid search and parent-document retrieval practice from RAG guides. The query rewriter here is a rule-based teaching stand-in for a model call.',
}
