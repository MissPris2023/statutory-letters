"""Staging-only evidence gate. No customer release or payment authorisation."""
from send_applicability import assess
from extract import extract
from hashlib import sha256

SOURCE="https://www.legislation.gov.uk/ukpga/2014/6/section/42"

def evaluate(facts, raw):
    route=assess(facts)
    result=dict(route=route,releaseAllowed=False,approval="pending",evidence=None)
    if route["route"]!="candidate":
        return result
    try:
        parsed=extract(raw,SOURCE)
        required={ref.split("(")[1].rstrip(")") for ref in route["references"]}
        if not required.issubset(set(parsed["subsections"])):
            raise ValueError("required subsection missing")
        if parsed["rawDigest"]!=sha256(raw).hexdigest():
            raise ValueError("digest mismatch")
        result["evidence"]=dict(source=SOURCE,digest=parsed["rawDigest"],references=route["references"],scope=parsed["scopeObservations"],documentEffects=parsed["documentEffects"])
        result["state"]="awaiting_legal_review"
    except Exception:
        result["state"]="source_unverified"
    return result
