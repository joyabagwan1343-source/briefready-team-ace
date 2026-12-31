from schemas import AnalysisResponse, DependencyLink


def rank_decisions(result: AnalysisResponse):

    links = []

    for decision in result.decisions:

        source = next(
            (
                r for r in result.requirements
                if r.text == decision.reason
                and r.status != "confirmed"
            ),
            None
        )

        if not source:
            continue

        for item in result.requirements:

            if item.status != "confirmed":
                continue

            if item.kind not in ["deliverable", "feature"]:
                continue

            reason = None

            if source.kind == "timeline":
                reason = "Delivery deadline affects work scheduling."

            elif source.text == "Page list" and "website" in item.text.lower():
                reason = "Page selection determines website scope."

            elif source.kind == "responsibility" and item.kind == "deliverable":
                reason = "Asset ownership may affect delivery."

            elif source.source_quote and source.source_quote == item.source_quote:
                reason = "Both requirements originate from the same statement."

            if reason:
                links.append(
                    DependencyLink(
                        decision_id=decision.id,
                        requirement_id=item.id,
                        reason=reason,
                        approved=False
                    )
                )

    result.links = links

    def impact(decision):
        return len({
            link.requirement_id
            for link in links
            if link.decision_id == decision.id
        })

    result.decisions.sort(
        key=impact,
        reverse=True
    )

    return result