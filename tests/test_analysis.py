from analyzer import analyze_request
from validator import validate_analysis
from dependency_graph import rank_decisions

def run_analysis(text):
    return rank_decisions(validate_analysis(analyze_request(text)))

def has(result, text, status, kind=None):
    return any(
        text.lower() in r.text.lower() and r.status == status
        and (kind is None or r.kind == kind)
        for r in result.requirements
    )

def test_bakery_context():
    r = run_analysis("I want to build a bakery website.")
    assert has(r, "bakery website", "confirmed", "deliverable")
    assert has(r, "Required functionality", "missing")

def test_vague_design_and_deadline():
    r = run_analysis("Build a modern website quickly.")
    assert has(r, "Design: modern", "unclear")
    assert has(r, "Delivery timeline", "unclear")

def test_explicit_feature():
    r = run_analysis("Build a website. It should have a contact form.")
    assert has(r, "Contact form", "confirmed", "feature")

def test_exclusion():
    r = run_analysis("No payment system.")
    assert has(r, "No payment system", "confirmed", "exclusion")
    assert not has(r, "Payment system", "confirmed", "feature")

def test_exact_page_count():
    r = run_analysis("Build a website with 5 pages.")
    assert has(r, "5 pages", "confirmed", "constraint")

def test_approximate_page_count():
    r = run_analysis("Build a website with about 5 pages.")
    assert has(r, "5 pages", "unclear", "constraint")
    assert not has(r, "5 pages", "confirmed", "constraint")

def test_relative_date():
    r = run_analysis("Create a logo. Deliver by next Friday.")
    assert has(r, "Delivery timeline", "unclear", "timeline")

def test_absolute_date():
    r = run_analysis("Build a website. Launch by 20 January 2027.")
    assert has(r, "20 January 2027", "confirmed", "timeline")

def test_conditional_deadline():
    r = run_analysis("Build an event website. Launch by 20 Jan if we send details by 15 Jan.")
    assert not any(i.kind == "timeline" and i.status == "confirmed" for i in r.requirements)
    assert any(i.condition and i.status == "unclear" for i in r.requirements)

def test_ownership_not_scope():
    r = run_analysis("Create a website. We will send all photos and our logo.")
    assert has(r, "We will send", "confirmed", "responsibility")
    assert not has(r, "logo", "confirmed", "deliverable")

def test_mixed_negation():
    r = run_analysis("Build a website without payments.")
    assert not has(r, "payments", "confirmed", "feature")
    assert has(r, "without payments", "unclear")

def test_dependency_integrity_and_ranking():
    r = run_analysis("Build a modern website quickly. Include a contact form.")
    req_ids = {item.id for item in r.requirements}
    decision_ids = {d.id for d in r.decisions}
    pairs = [(l.decision_id, l.requirement_id) for l in r.links]
    assert len(pairs) == len(set(pairs))
    assert all(d in decision_ids and x in req_ids for d, x in pairs)
    assert all(not l.approved for l in r.links)
    assert all(item.source_quote in r.original_request for item in r.requirements if item.evidence_verified)
    impact = [sum(l.decision_id == d.id for l in r.links) for d in r.decisions]
    assert impact == sorted(impact, reverse=True)
    assert impact[0] == 2
