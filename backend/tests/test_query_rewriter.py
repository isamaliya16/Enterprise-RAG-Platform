import pytest

from app.services import query_rewriter


@pytest.mark.parametrize("response", ["", " \t\n ", '""', '"   "'])
def test_empty_rewrite_falls_back_to_original_question(monkeypatch, response):
    monkeypatch.setattr(query_rewriter, "generate_response", lambda prompt: response)

    assert query_rewriter.rewrite_query("  Annual leave policy?  ") == "Annual leave policy?"
