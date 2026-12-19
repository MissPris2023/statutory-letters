"""Candidate routing only. Never authorises a legal claim or payment."""
def assess(facts):
    def result(route, reason, references=()):
        return dict(route=route,reason=reason,references=list(references),approval="pending",releaseAllowed=False)
    if facts.get("jurisdiction")!="England":
        return result("unsupported","English framework only; clarify jurisdiction")
    if facts.get("maintainedPlan") is not True:
        return result("clarify","Confirm maintained EHC plan")
    if facts.get("specifiedProvision") is not True:
        return result("clarify","Confirm provision specified in current plan")
    if facts.get("notDelivered") is not True:
        return result("clarify","Confirm actual non-delivery")
    kind=facts.get("provisionKind")
    if kind not in ("education","health"):
        return result("clarify","Distinguish education and healthcare provision")
    if facts.get("alternativeArrangements") is not False:
        return result("review","Assess section 42(5) exception; do not assert breach",("42(5)",))
    if kind=="education":
        return result("candidate","Review local authority duty and exceptions",("42(2)","42(5)"))
    return result("candidate","Identify responsible commissioning body and review exceptions",("42(3)","42(5)"))
