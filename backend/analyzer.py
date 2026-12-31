import re

from schemas import (
    Requirement,
    Decision,
    DependencyLink,
    AnalysisResponse
)


def analyze_request(request: str) -> AnalysisResponse:

    requirements = []
    decisions = []
    links = []

    def add_item(text, status, kind, quote=None, question=None):

        item = Requirement(
            id=f"R{len(requirements) + 1}",
            text=text,
            status=status,
            kind=kind,
            source_quote=quote,
            evidence_verified=bool(quote and quote in request),
            review_required=True
        )

        requirements.append(item)

        if question:
            decisions.append(
                Decision(
                    id=f"D{len(decisions) + 1}",
                    question=question,
                    reason=text
                )
            )

        return item

    clauses = re.split(r"(?<=[.!?])\s+|[\n;]+", request)

    scope_pattern = (
        r"\b(website|web app|mobile app|landing page|"
        r"dashboard|logo|poster|video|contact form|"
        r"registration form|schedule|online ordering|"
        r"payment system|blog|login system)\b"
    )

    for clause in clauses:

        clause = clause.strip()

        if not clause:
            continue

        # Conditional or uncertain statements
        if re.search(
            r"\b(maybe|if|possibly|optional|ideally|later)\b",
            clause,
            re.I
        ) or clause.endswith("?"):

            add_item(
                clause, "unclear", "other", clause,
                f"Could you clarify: {clause}"
            )

            continue

        # Explicit exclusions
        if re.match(
            r"^(no\b|do not\b|don't\b|exclude\b)",
            clause,
            re.I
        ):

            add_item(
                clause, "confirmed", "exclusion", clause
            )

            continue

        # Mixed negation requires review
        if re.search(r"\b(not|without|no)\b", clause, re.I):

            add_item(
                clause, "unclear", "constraint", clause,
                "Please confirm what is included and excluded."
            )

            continue

        found = False

        # Extract recognized deliverables and features
        if re.search(
            r"\b(build|create|make|develop|design|need|"
            r"want|include|have|require|add)\b",
            clause,
            re.I
        ):

            for match in re.finditer(
                scope_pattern, clause, re.I
            ):

                text = match.group()

                kind = (
                    "feature"
                    if "form" in text.lower()
                    else "deliverable"
                )

                add_item(
                    text.capitalize(),
                    "confirmed",
                    kind,
                    clause
                )

                found = True

        # Ambiguous design terms
        for match in re.finditer(
            r"\b(modern|simple|beautiful|professional)\b",
            clause,
            re.I
        ):

            add_item(
                f"Design: {match.group()}",
                "unclear",
                "constraint",
                clause,
                "Can you provide a design reference?"
            )

            found = True

        # Ambiguous timeline
        if re.search(r"\b(quickly|soon|asap|urgent)\b", clause, re.I):

            add_item(
                "Delivery timeline",
                "unclear",
                "timeline",
                clause,
                "What is the exact delivery deadline?"
            )

            found = True

        if not found:
            add_item(
                clause, "unclear", "other", clause,
                f"Please clarify the requirement: {clause}"
            )

    # Identify missing decisions
    if re.search(r"\bwebsite\b", request, re.I):

        if not re.search(r"\bpages?\b", request, re.I):

            add_item(
                "Page list", "missing", "feature",
                question="Which pages are required?"
            )

    if not re.search(
        r"\b(quickly|soon|asap|deadline|urgent|date)\b|"
        r"\bby\s+\d",
        request,
        re.I
    ):

        add_item(
            "Delivery deadline", "missing", "timeline",
            question="When should the project be delivered?"
        )

    if not re.search(
        r"\b(provide|supply|send|responsible)\b",
        request,
        re.I
    ):

        add_item(
            "Content ownership", "missing", "responsibility",
            question="Who will provide the content and project assets?"
        )

    # Generate suggested dependency links
    for decision in decisions:
        for item in requirements:

            if (
                item.status == "confirmed"
                and item.kind == "deliverable"
            ):

                links.append(
                    DependencyLink(
                        decision_id=decision.id,
                        requirement_id=item.id,
                        reason="Potential planning dependency; verify relevance.",
                        approved=False
                    )
                )

    return AnalysisResponse(
        original_request=request,
        requirements=requirements,
        decisions=decisions,
        links=links
    )