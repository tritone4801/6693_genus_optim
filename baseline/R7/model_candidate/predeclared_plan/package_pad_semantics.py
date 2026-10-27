"""Compact source-backed interpretation; does not change frozen expectations."""
import hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def ref(path):
    data=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
base=ROOT/'model_candidate/input_binding_r7'
files=[base/name for name in ('ple_pad_docs.json','offset_definition.json','ple_pad_sections.json')]
source,offset,spacing=[json.loads(path.read_bytes()) for path in files]
offset_text=json.dumps(offset,ensure_ascii=False)
spacing_text=json.dumps(spacing,ensure_ascii=False)
offset_rule=re.search(r'The software is allowed to determine its own offset values for preferred and non-preferred routing tracks\.',offset_text)[0]
spacing_rule=re.search(r'The first spacing value is the minimum spacing for a given width, even if the PRL value is not met\.',spacing_text)[0]
out={'schema':'r7_source_semantic_interpretation_v1','technology_source':source['technology_source'],
     'evidence':[ref(path) for path in files],'offset_rule':offset_rule,'spacing_rule':spacing_rule,
     'offset_claim':'Pad has no explicit OFFSET; 0.16 is an actual Genus-chosen value in the source warning, not a declared source constant or a claimed pitch/2 default.',
     'PLE_site_size_claim':'Native PLE site-size scalar is preserved separately with source and units. Its derivation is not established; it is not equated to SITE object height. Source SITE dimensions are checked strictly against native getters.',
     'change':'Parser coverage correction for already selected source SPACINGTABLE and documented absent OFFSET semantics; no numeric RC expectations or frozen source constraints changed.'}
path=Path(__file__).with_name('sources')/'r7_pad_semantics.json'
path.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print(json.dumps(ref(path)))
