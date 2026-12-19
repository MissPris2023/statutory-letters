"""Public staging contract; no production credentials or customer data."""
def preflight(decision):
    # Until authenticated legal approval is integrated, no candidate is sellable.
    route=decision.get("route",{}) if isinstance(decision,dict) else {}
    if not isinstance(route,dict):
        route={}
    code=route.get("route")
    if code=="unsupported":
        return {"status":422,"code":"unsupported_jurisdiction","checkoutAllowed":False}
    if code=="clarify":
        return {"status":422,"code":"clarification_required","checkoutAllowed":False}
    if code=="review":
        return {"status":409,"code":"exception_review_required","checkoutAllowed":False}
    return {"status":503,"code":"legal_verification_pending","checkoutAllowed":False}

def generation_boundary(decision):
    # Never trust a client-provided approval or releaseAllowed flag.
    result=preflight(decision)
    return {**result,"generationAllowed":False,"consumeAllowance":False}
