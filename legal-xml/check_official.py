"""Repeatable genuine UK legislative XML compatibility test. NO legal approval."""
import hashlib
import json
import pathlib
import urllib.request
import urllib.error
import time
from datetime import datetime, timezone
from extract import extract
from evidence_gate import evaluate
from defusedxml.ElementTree import fromstring
from xml.etree.ElementTree import tostring, canonicalize

BASE='https://www.legislation.gov.uk/'
SOURCES={
 'ukpga/2014/6':'0ee414f7fc63aa6a5bb48e233288e8a30c6dd1a115175a2d08c972eb9dbfc7b8',
 'ukpga/2014/6/section/42':'9aa716befc5eed9321cc2dd1040f2067484ce6472536efbaa58132ed03c40c1c',
 'ukpga/2014/6/section/37':'e3c662a9612d5c5dc71f4ab901575377443f011d5c2def4266376a608b2a58e8',
 'uksi/2014/1530':'7f10fc97576b0f1a9070db5b8b57fd18fb4fcf34499032ed435d094500686acf',
}
SEMANTIC_BASELINES={
 'ukpga/2014/6':'ff426517464a4238f2c30846a3937c83925649f1522951b30b6258ef61d6e527',
 'ukpga/2014/6/section/42':'795e42cdcbb726910fcc282a62cf1ebf1b5b12c7ae5a70942a6f2d98b5653fb3',
 'ukpga/2014/6/section/37':'8035cfac4f96d984ebef266f8f96c01669af809d85512e8b72837ff5e69f3200',
 'uksi/2014/1530':'9c96b2c9c321505a88e81c6aeac7a736f5548e7ac5a12f08b363721a33a2db1f',
}
out=pathlib.Path('official-xml')
out.mkdir(exist_ok=True)
reports=[]
failures=[]
for path,baseline in SOURCES.items():
    url=BASE+path
    report={'source':url,'retrievedAt':datetime.now(timezone.utc).isoformat(),'parser':'V15','legalApproval':'pending','legalStatus':'unknown'}
    try:
        limit=2_000_000 if '/section/' in path else 10_000_000
        req=urllib.request.Request(url+'/data.xml',headers={'User-Agent':'StatutoryLetters-public-XML-verification/1.0','Accept':'application/xml'})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req,timeout=30) as res:
                    if res.status!=200 or res.url!=url+'/data.xml':
                        raise ValueError('Unexpected status or redirect')
                    if res.headers.get_content_type() not in ('application/xml','text/xml'):
                        raise ValueError('Unexpected content type')
                    raw=res.read(limit+1)
                break
            except (TimeoutError, urllib.error.URLError) as exc:
                if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429,500,502,503,504):
                    raise
                if attempt==2: raise
                print('Transient download failure; retrying',path,'attempt',attempt+2,str(exc))
                time.sleep(1+attempt)
        if not raw or len(raw)>limit: raise ValueError('Bounded download failed')
        parsed=extract(raw,url)
        safe_tree=fromstring(raw,forbid_dtd=True,forbid_entities=True,forbid_external=True)
        canonical_digest=hashlib.sha256(canonicalize(tostring(safe_tree),strip_text=False).encode()).hexdigest()
        if parsed['rawDigest']!=hashlib.sha256(raw).hexdigest():
            raise ValueError('Fingerprint mismatch')
        if parsed.get('approval')!='pending' or parsed.get('status')!='unknown':
            raise ValueError('Illegal approval promotion')
        (out/(path.replace('/','_')+'.xml')).write_bytes(raw)
        if path=='ukpga/2014/6/section/42':
            facts=dict(jurisdiction='England',maintainedPlan=True,specifiedProvision=True,notDelivered=True,provisionKind='education',alternativeArrangements=False)
            for kind in ('education','health'):
                decision=evaluate(facts|{'provisionKind':kind},raw)
                assert decision['state']=='awaiting_legal_review' and decision['releaseAllowed'] is False
                assert decision['evidence']['digest']==parsed['rawDigest']
            assert evaluate(facts,b'<invalid/>')['state']=='source_unverified'
            assert evaluate(facts|{'alternativeArrangements':True},raw)['evidence'] is None
            print('Genuine source applicability gate: 4 scenarios passed; release remains blocked')
        report.update(result='PASS',bytes=len(raw),sha256=parsed['rawDigest'],
          baselineSha256=baseline,sourceChangedSinceBaseline=parsed['rawDigest']!=baseline,
          canonicalSha256=canonical_digest,semanticChangedSinceBaseline=canonical_digest!=SEMANTIC_BASELINES[path],
          provisionCount=len(parsed.get('provisionIds',[])),
          subsections=parsed.get('subsections',[]),
          unresolvedSubsectionIds=parsed.get('unresolvedSubsectionIds',[]),
          scopeObservations=parsed.get('scopeObservations',[]),
          documentEffectsCount=len(parsed.get('documentEffects',[])))
    except Exception as exc:
        report.update(result='FAIL',error=type(exc).__name__+': '+str(exc))
        failures.append(path)
    reports.append(report)
    print(json.dumps(report,ensure_ascii=False))
(out/'v15-validation-report.json').write_text(json.dumps(reports,indent=2,ensure_ascii=False),encoding='utf-8')
if failures: raise SystemExit('XML compatibility failed: '+', '.join(failures))
print('V15 full original-XML compatibility: 4/4 PASS. Legal approval remains pending.')
