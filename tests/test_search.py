from app.db import connect
from app.search import Hit, merge, search, vector_search


def sources(hits):
    return [h.source for h in hits]


def test_vector_search_understands_meaning():
    # The document never says "hot" or "flat".
    with connect() as conn:
        hits = vector_search(conn, "my flat is too hot", "tenant")
    assert hits[0].source == "tenant-guide#ac"


def test_vector_search_respects_roles():
    with connect() as conn:
        hits = vector_search(conn, "how much do we pay CoolFix per visit", "tenant")
    assert hits and not any(h.source.startswith(("finance", "hr", "tech", "policy")) for h in hits)


def test_merge_rewards_agreement():
    a, b, c = Hit("a", ""), Hit("b", ""), Hit("c", "")
    assert merge([[a, b], [b, c]]) == [b, a, c]


def test_exact_error_code():
    assert sources(search("E47", "technician"))[0] == "tech-manual#chiller-e47"


def test_manager_sees_rates_but_tenant_never_does():
    question = "CoolFix rate for an AC visit"
    assert "finance#vendor-rates" in sources(search(question, "manager"))
    assert "finance#vendor-rates" not in sources(search(question, "tenant", limit=10))
