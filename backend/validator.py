import re
from schemas import AnalysisResponse


def validate_analysis(result: AnalysisResponse):

    for item in result.requirements:

        if item.status == "missing":
            item.source_quote = None
            item.evidence_verified = False
            continue

        item.evidence_verified = bool(
            item.source_quote
            and item.source_quote.strip()
            and item.source_quote in result.original_request
        )

        if item.status == "confirmed" and not item.evidence_verified:
            item.status = "unclear"

        if item.source_quote and re.search(
            r"\b(maybe|possibly|if|unless|optional)\b",
            item.source_quote,
            re.I
        ):
            item.status = "unclear"

        item.review_required = True

    return result