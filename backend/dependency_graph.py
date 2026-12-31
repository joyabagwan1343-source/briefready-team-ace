from schemas import AnalysisResponse, DependencyLink

def rank_decisions(result: AnalysisResponse):
    links = []

    work_items = [
        r for r in result.requirements
        if r.status == "confirmed"
        and r.kind in ("deliverable", "feature")
    ]

    reasons = {}

    for decision in result.decisions:
        if decision.status != "open":
            continue

        source = next((r for r in result.requirements
                       if r.text == decision.reason
                       and r.status != "confirmed"), None)
        if source is None:
            continue

        reasons[decision.id] = source.kind

        for item in work_items:
            reason = None
            if source.kind == "timeline":
                reason = "Delivery timing may affect scheduling of this item."
            elif source.kind == "acceptance_criteria":
                reason = "The definition of done may affect acceptance of this item."
            elif source.text == "Page list" and "website" in item.text.lower():
                reason = "Page selection determines website scope."
            elif source.text == "Required functionality" and item.kind == "deliverable":
                reason = "Required functions determine project scope."
            elif source.kind == "responsibility" and item.kind == "deliverable":
                reason = "Asset availability may affect delivery."
            elif source.source_quote and source.source_quote == item.source_quote:
                reason = "Both items occur in the same source statement."

            if reason:
                links.append(DependencyLink(
                    decision_id=decision.id,
                    requirement_id=item.id,
                    reason=reason,
                    approved=False
                ))

    result.links = links

    def priority(decision):
        affected = {
            link.requirement_id for link in links
            if link.decision_id == decision.id
        }
        tie_break = reasons.get(decision.id) in ("timeline", "responsibility")
        return (len(affected), tie_break)

    result.decisions.sort(key=priority, reverse=True)
    return result
