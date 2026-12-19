"""Repeatable genuine UK legislative XML compatibility test. NO legal approval."""
import hashlib
import json
import pathlib
import urllib.request
from datetime import datetime, timezone
from extract import extract

BASE='https://www.legislation.gov.uk/'
SOURCES={
 'ukpga/2014/6':'0ee414f7fc63aa6a5bb48e233288e8a30c6dd1a115175a2d08c972eb9dbfc7b8',
 'ukpga/2014/6/section/42':'9aa716befc5eed9321cc2dd1040f2067484ce6472536efbaa58132ed03c40c1c',
 'ukpga/2014/6/section/37':'e3c662a9612d5c5dc71f4ab901575377443f011d5c2def4266376a608b2a58e8',
 'uksi/2014/1530':'7f10fc97576b0f1a9070db5b8b57fd18fb4fcf34499032ed435d094500686acf',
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
        with urllib.request.urlopen(req,timeout=40) as res:
            if res.status!=200 or res.url!=url+'/data.xml':
                raise ValueError('Unexpected status or redirect')
            if res.headers.get_content_type() not in ('application/xml','text/xml'):
                raise ValueError('Unexpected content type')
            raw=res.read(limit+1)
        if not raw or len(raw)>limit: raise ValueError('Bounded download failed')
        parsed=extract(raw,url)
        if parsed['rawDigest']!=hashlib.sha256(raw).hexdigest():
            raise ValueError('Fingerprint mismatch')
        if parsed.get('approval')!='pending' or parsed.get('status')!='unknown':
            raise ValueError('Illegal approval promotion')
        (out/(path.replace('/','_')+'.xml')).write_bytes(raw)
        report.update(result='PASS',bytes=len(raw),sha256=parsed['rawDigest'],
          baselineSha256=baseline,sourceChangedSinceBaseline=parsed['rawDigest']!=baseline,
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
