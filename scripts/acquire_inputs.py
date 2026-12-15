"""Acquire checksum-pinned source inputs. Does not execute crate code."""
import hashlib
import io
import json
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path, PurePosixPath
from make_diagnostics import generate

root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
metadata=json.loads(Path('sources/version-pair-intake.json').read_text())
receipts=[]
for item in metadata['pairs']:
 name=f"{item['crate']}-{item['version']}"
 url='https://crates.io'+item['download_path']
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CrateAuditDelta/1.0'}),timeout=60) as response: raw=response.read()
 assert hashlib.sha256(raw).hexdigest()==item['checksum'],name
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
  for member in archive.getmembers():
   path=PurePosixPath(member.name)
   assert not path.is_absolute() and '..' not in path.parts and path.parts[0]==name
   assert member.isfile() or member.isdir(),member.name
  archive.extractall(root,filter='data')
 receipts.append({'id':name,'registry_sha256':item['checksum'],'bytes':len(raw)})
authored=root.parent/'authored-staging';generated=generate(authored)
expected=json.loads(Path('sources/authored-input-hashes.json').read_text());assert generated==expected
for item in generated:shutil.move(str(authored/item['id']),str(root/('authored-'+item['id'])))
authored.rmdir()
(root.parent/'input-acquisition.json').write_text(json.dumps(receipts,indent=2)+'\n')
assert len(list(root.iterdir()))==16
print('Acquired 16 fixed input directories; no scans executed')
