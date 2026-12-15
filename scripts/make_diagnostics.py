"""Generate prospectively specified Rust input cases without executing them."""
import hashlib
import json
from pathlib import Path

BASE = '''pub fn root(x: &u32) -> u32 { middle(x) }
pub fn middle(x: &u32) -> u32 { leaf(x) }
pub fn leaf(x: &u32) -> u32 { unsafe { std::ptr::read(x) } }
pub fn ordinary(x: u32) -> u32 { x.wrapping_add(1) }
pub fn separate(x: u32) -> u32 { ordinary(x) }
'''
VARIANTS = {
 'base':(BASE,'',None),
 'leaf_body':(BASE.replace('std::ptr::read(x)','std::ptr::read(x).wrapping_add(1)'),'',None),
 'ordinary_body':(BASE.replace('x.wrapping_add(1)','x.wrapping_add(2)'),'',None),
 'removed_edge':(BASE.replace('middle(x) }','*x }',1),'',None),
 'new_edge':(BASE.replace('ordinary(x) }','ordinary(x).wrapping_add(root(&x)) }'),'',None),
 'global_context':('pub const POLICY: u32 = 7;\n'+BASE,'',None),
 'manifest_context':(BASE,'\n[features]\nextra=[]\n',None),
 'build_context':(BASE,'','fn main() {}\n'),
}

def generate(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 receipt=[]
 for name,(source,extra,build) in VARIANTS.items():
  crate=root/name;(crate/'src').mkdir(parents=True,exist_ok=True)
  (crate/'Cargo.toml').write_text('[package]\nname="delta_fixture"\nversion="0.1.0"\nedition="2021"\n'+extra)
  (crate/'src/lib.rs').write_text(source)
  if build is not None:(crate/'build.rs').write_text(build)
  receipt.append({'id':name,'files':{str(p.relative_to(crate)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(crate.rglob('*')) if p.is_file()}})
 return receipt

if __name__=='__main__':
 import sys
 print(json.dumps(generate(sys.argv[1]),indent=2))
