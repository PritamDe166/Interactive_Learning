import pytest
from hybrid import rrf, keyword_rank, hybrid_search

DOCS = {"sku.md": "SKU-4471 has a special refund exception.",
        "refund.md": "Refunds take 5 working days.",
        "damaged.md": "Damaged items are replaced.",
        "kerala.md": "Shipping to Kerala takes 4 days."}

def test_rrf_scores_match_the_formula():
    scores = dict(rrf([["a", "b"], ["b", "a"]], k=60))
    assert scores["a"] == pytest.approx(1/61 + 1/62) and scores["a"] == pytest.approx(scores["b"])

def test_a_document_in_both_lists_beats_one_in_a_single_list():
    top = rrf([["a", "b"], ["b", "c"]], k=60)[0][0]
    assert top == "b"

def test_keyword_ranking_catches_exact_codes():
    assert keyword_rank("SKU-4471 refund", DOCS)[0] == "sku.md"

def test_hybrid_keeps_the_exact_match_the_vectors_missed():
    vectors = ["refund.md", "damaged.md", "kerala.md", "sku.md"]      # embeddings ranked the code last
    assert "sku.md" in hybrid_search("SKU-4471 refund", DOCS, vectors, top=2)
