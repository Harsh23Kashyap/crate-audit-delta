"""Project immutable scientific results into browser data; no scientific rerun."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
seal=json.loads((root/'SCIENCE_SEAL.json').read_text())
for name,sha in seal['files'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==sha,name
analysis=json.loads((root/'results/analysis.json').read_text())
data={'comparisons':analysis['comparisons'],'attempts':analysis['attempts'],'scans':{}}
for name in {r[k] for r in analysis['comparisons'] for k in ['before','after']}:
 scan=json.loads((root/'results/first-run'/name/'scan.json').read_text())
 data['scans'][name]={k:scan[k] for k in ['functions','edges','effects','skipped','files']}
blob=(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n').encode()
(root/'site/study.json').write_bytes(blob)
(root/'site/data-hash.txt').write_text(hashlib.sha256(blob).hexdigest()+'\n')
print('Projected',len(data['comparisons']),'comparisons;',len(blob),'bytes; science seal passed')
