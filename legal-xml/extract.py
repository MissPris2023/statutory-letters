"""Conservative CLML extraction. Retrieval is HTTPS-only; extraction never approves legal propositions."""
from defusedxml.ElementTree import fromstring
from hashlib import sha256
import re

NS='http://www.legislation.gov.uk/namespaces/legislation'
M='http://www.legislation.gov.uk/namespaces/metadata'
D='http://purl.org/dc/elements/1.1/'

def extract(raw, url):
    match=re.fullmatch(r'https://www\.legislation\.gov\.uk/(ukpga|uksi)/\d{4}/\d+(?:/(section|regulation)/(\d+[A-Z]?))?',url)
    if not match: raise ValueError('url')
    kind,unit,number=match.groups()
    if unit and (kind,unit) not in [('ukpga','section'),('uksi','regulation')]: raise ValueError('unit')
    if not isinstance(raw,bytes) or not 0<len(raw)<=(2_000_000 if unit else 10_000_000): raise ValueError('size')
    root=fromstring(raw,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    if root.tag!=f'{{{NS}}}Legislation': raise ValueError('root')
    ids=root.findall(f'./{{{M}}}Metadata/{{{D}}}identifier')
    if len(ids)!=1 or ids[0].text not in (url,'http://'+url[len('https://'):]): raise ValueError('identity')
    prefix='section' if kind=='ukpga' else 'regulation'
    provisions=[x for x in root.iter(f'{{{NS}}}P1') if re.fullmatch(prefix+r'-\d+[A-Z]?',x.get('id',''))]
    if not unit:
        identifiers=[x.get('id') for x in provisions]
        if not identifiers or len(set(identifiers))!=len(identifiers): raise ValueError('provision inventory')
        return dict(url=url,provisionIds=identifiers,rawDigest=sha256(raw).hexdigest(),status='unknown',outstandingEffects=None,approval='pending')
    sections=[x for x in provisions if x.get('id')==unit+'-'+number]
    if len(sections)!=1: raise ValueError('section')
    section=sections[0]
    parents={child:parent for parent in root.iter() for child in parent}
    chain=[section]
    while chain[-1] in parents: chain.append(parents[chain[-1]])
    def inherited(name):
        return next((e.get(name) for e in chain if e.get(name) is not None),None)
    scope=[dict(element=e.tag.split('}')[-1],id=e.get('id'),extent=e.get('RestrictExtent'),start=e.get('RestrictStartDate'),end=e.get('RestrictEndDate')) for e in chain if any(e.get(k) is not None for k in ('RestrictExtent','RestrictStartDate','RestrictEndDate'))]
    effects=[dict(attributes=dict(e.attrib)) for e in root.iter(f'{{{M}}}UnappliedEffect')]
    subs=[]
    unresolved=[]
    for p in section.iter(f'{{{NS}}}P2'):
        n=p.find(f'{{{NS}}}Pnumber')
        number_text=''.join(n.itertext()).strip() if n is not None else ''
        if n is not None and not number_text:
            ident=p.get('id','')
            if not re.fullmatch(re.escape(unit+'-'+number)+r'-\d+',ident): raise ValueError('subsection')
            unresolved.append(ident)
            continue
        if n is None or not re.fullmatch(r'\d+',number_text): raise ValueError('subsection')
        if p.get('id')!=unit+'-'+number+'-'+number_text: raise ValueError('subsection identity')
        subs.append(number_text)
    if len(set(subs))!=len(subs): raise ValueError('duplicate subsection')
    text=' '.join(' '.join(section.itertext()).split())
    if not text: raise ValueError('empty section')
    return dict(url=url,subsections=subs,unresolvedSubsectionIds=unresolved,text=text,rawDigest=sha256(raw).hexdigest(),extent=inherited('RestrictExtent'),versionStart=section.get('RestrictStartDate'),versionEnd=section.get('RestrictEndDate'),scopeObservations=scope,documentEffects=effects,status='unknown',outstandingEffects=None,approval='pending')
