import re
from schemas import Requirement, Decision, AnalysisResponse

DELIVERABLES = r"website|web app|mobile app|landing page|dashboard|logo|poster|brochure|video|animation|presentation"
FEATURES = r"contact form|registration form|registration|online order(?:ing|s)?|payment system|shopping cart|login system|booking system|schedule|blog|gallery|admin panel|newsletter|search functionality|responsive design"
SCOPE = re.compile(rf"\b({FEATURES}|{DELIVERABLES})\b", re.I)
INTENT = r"\b(build|create|make|develop|design|need|want|include|require|add|produce|edit|should|must|with)\b"
HEDGE = r"\b(maybe|possibly|optional|ideally|might|probably|if|unless|later|provided that)\b"
RELATIVE = r"\b(quickly|soon|asap|urgent|tomorrow|next\s+\w+|this week|this month)\b"
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE = re.compile(rf"\b(?:by|before|on)\s+(?:\d{{1,2}}\s+{MONTH}(?:\s+\d{{4}})?|{MONTH}\s+\d{{1,2}}(?:,?\s+\d{{4}})?|\d{{4}}-\d{{2}}-\d{{2}})\b", re.I)
OWNER = r"\b(?:we|i|client|our team|you|developer|designer|agency)\s+(?:will|must|shall)\s+(?:provide|send|supply|share)\b|\bis responsible for\b"
COUNT = re.compile(r"\b\d+\s*-?\s*(?:pages?|screens?)\b", re.I)
DESIGN = r"\b(modern|simple|beautiful|professional|premium|clean)\b"
STOP = set("a an the our my your new modern simple beautiful professional premium clean build create make develop design need want include require add produce edit should must with and or to for of is be this that".split())

def analyze_request(request: str) -> AnalysisResponse:
    requirements = []
    decisions = []
    seen = set()

    def add(text, status, kind, quote=None, question=None, condition=None):
        key = (text.casefold(), status, kind, quote)
        if key in seen:
            return
        seen.add(key)
        requirements.append(Requirement(
            id=f"R{len(requirements)+1}",
            text=text, status=status, kind=kind,
            source_quote=quote, condition=condition,
            evidence_verified=bool(quote and quote in request),
            review_required=True
        ))
        if question and not any(d.question == question for d in decisions):
            decisions.append(Decision(
                id=f"D{len(decisions)+1}", question=question, reason=text
            ))

    for part in re.split(r"(?<=[.!?])\s+|[\n;]+", request):
        clause = part.strip()
        if not clause:
            continue

        if re.search(HEDGE, clause, re.I) or clause.endswith("?"):
            kind = "timeline" if re.search(r"\b(launch|deadline|deliver)\b", clause, re.I) else "other"
            add(clause, "unclear", kind, clause,
                f"Could you confirm this condition or request: {clause}",
                condition=clause if re.search(r"\b(if|unless|provided that)\b", clause, re.I) else None)
            continue

        if re.match(r"^(no\b|do not\b|don't\b|exclude\b|must not\b)", clause, re.I):
            add(clause, "confirmed", "exclusion", clause)
            continue

        if re.search(r"\b(not|without|no)\b|n't\b", clause, re.I):
            add(clause, "unclear", "constraint", clause,
                "Which features are included, and which are excluded?")
            continue

        if re.search(OWNER, clause, re.I):
            add(clause, "confirmed", "responsibility", clause)
            continue

        found = False
        matches = list(SCOPE.finditer(clause))
        explicit = bool(re.search(INTENT, clause, re.I))
        for match in matches:
            word = match.group()
            if not explicit and clause.rstrip(".").strip().lower() != word.lower():
                continue

            kind = "feature" if re.fullmatch(FEATURES, word, re.I) else "deliverable"
            text = word
            if kind == "deliverable" and word.lower() in ("website", "web app", "mobile app", "logo", "poster", "video"):
                previous = re.search(r"([\w-]+)\s+$", clause[:match.start()])
                if previous and previous.group(1).lower() not in STOP:
                    text = previous.group(1) + " " + word
            add(text[0].upper() + text[1:], "confirmed", kind, clause)
            found = True

        for match in COUNT.finditer(clause):
            approximate = bool(re.search(r"\b(about|around|approximately|roughly|up to)\s*$", clause[:match.start()], re.I))
            add(match.group(), "unclear" if approximate else "confirmed",
                "constraint", clause,
                "What is the exact number of pages or screens?" if approximate else None)
            found = True

        for match in re.finditer(DESIGN, clause, re.I):
            add("Design: " + match.group(), "unclear", "constraint", clause,
                "Can you share a design reference?")
            found = True

        if re.search(RELATIVE, clause, re.I):
            add("Delivery timeline", "unclear", "timeline", clause,
                "What is the exact delivery date?")
            found = True
        elif DATE.search(clause):
            add(DATE.search(clause).group(), "confirmed", "timeline", clause)
            found = True

        if not found:
            add(clause, "unclear", "other", clause,
                f"Please clarify this requirement: {clause}")

    if re.search(r"\bwebsite\b", request, re.I):
        if not re.search(r"\b(?:home|about|contact|menu|services|products|gallery|faq)\s+pages?\b|\bpages?\s*:", request, re.I):
            add("Page list", "missing", "feature",
                question="Which specific pages are required?")
        if not any(r.kind == "feature" and r.status != "missing" for r in requirements):
            add("Required functionality", "missing", "feature",
                question="Which functions must the website support?")

    if not any(r.kind == "timeline" for r in requirements):
        add("Delivery deadline", "missing", "timeline",
            question="When should the project be delivered?")

    if not any(r.kind == "responsibility" for r in requirements):
        add("Content ownership", "missing", "responsibility",
            question="Who supplies content and project assets?")

    if not re.search(r"\b(acceptance criteria|definition of done|done when|success criteria)\b", request, re.I):
        add("Acceptance criteria", "missing", "acceptance_criteria",
            question="How will the client decide that the work is complete?")

    return AnalysisResponse(
        original_request=request,
        requirements=requirements,
        decisions=decisions,
        links=[]
    )
