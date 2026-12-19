"""Staging review gate; never grants production release."""
from datetime import datetime, timezone, timedelta
import re

def review_readiness(evidence, review, now):
    if not isinstance(evidence,dict) or not isinstance(review,dict):
        return "review_required"
    if not re.fullmatch(r"[0-9a-f]{64}",str(evidence.get("digest",""))):
        return "invalid_evidence"
    for field in ("source","digest","references"):
        if not evidence.get(field) or evidence.get(field)!=review.get(field):
            return "review_required"
    if review.get("jurisdiction")!="England":
        return "review_required"
    for field in ("commencementConfirmed","amendmentsReviewed","transitionalRulesReviewed","exceptionsReviewed"):
        if review.get(field) is not True:
            return "review_required"
    if not isinstance(review.get("reviewer"),str) or not review["reviewer"].strip():
        return "review_required"
    try:
        checked=datetime.fromisoformat(evidence["checkedAt"])
        reviewed=datetime.fromisoformat(review["reviewedAt"])
        if not checked.tzinfo or not reviewed.tzinfo or not now.tzinfo:
            return "invalid_date"
        if not reviewed<=checked<=now or now-checked>timedelta(hours=24):
            return "stale_evidence"
    except (KeyError,TypeError,ValueError,AttributeError):
        return "invalid_date"
    return "eligible_for_release_integration_review"
