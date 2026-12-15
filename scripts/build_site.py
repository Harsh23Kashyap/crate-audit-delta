"""Validate saved science and build an explicit Pages runtime allowlist."""
import hashlib,json,re,shutil
from pathlib import Path
from html.parser import HTMLParser
root=Path(__file__).resolve().parents[1]
seal=json.loads((root/'SCIENCE_SEAL.json').read_text())
for name,sha in seal['files'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
runtime=['index.html','app.js','presentation.js','study.json','data-hash.txt']
for family in ['newsreader','libre-franklin']:
 runtime += [str(p.relative_to(root/'site')) for p in sorted((root/'site/fonts'/family).iterdir())]
assert len(runtime)==11
raw=(root/'site/study.json').read_bytes();sha=hashlib.sha256(raw).hexdigest()
assert (root/'site/data-hash.txt').read_text().strip()==sha
assert f'content="{sha}"' in (root/'site/index.html').read_text()
class Check(HTMLParser):
 def __init__(self):super().__init__();self.ids=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:self.ids.append(d['id'])
c=Check();c.feed((root/'site/index.html').read_text());assert len(c.ids)==len(set(c.ids)),'duplicate IDs'
assert len(json.loads(raw)['comparisons'])==11
out=root/'_site'
if out.exists():shutil.rmtree(out)
out.mkdir()
manifest={}
for name in runtime:
 source=root/'site'/name;dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,dest)
 manifest[name]=hashlib.sha256(source.read_bytes()).hexdigest()
(root/'SITE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Validated {len(seal["files"])} scientific seals; built {len(runtime)} runtime files')
