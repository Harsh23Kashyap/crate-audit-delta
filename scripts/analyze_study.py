"""Analyze terminal saved first-attempt artifacts without rerunning the scanner."""
import hashlib
import json
import re
import sys
from pathlib import Path
from plan_review import plan
from check_review_queue import check


def analyze(artifact, project):
    artifact=Path(artifact);project=Path(project)
    assert (artifact/'TERMINAL.txt').is_file(), 'study not terminal'
    frozen=json.loads((project/'STUDY_FREEZE.json').read_text())
    for name,digest in frozen['files'].items():
        assert hashlib.sha256((project/name).read_bytes()).hexdigest()==digest,name
    expected=[f"{x['crate']}-{x['version']}" for x in json.loads((project/'sources/version-pair-intake.json').read_text())['pairs']]
    authored=json.loads((project/'sources/authored-input-hashes.json').read_text())
    expected += ['authored-'+x['id'] for x in authored]
    actual=sorted(p.name for p in artifact.iterdir() if p.is_dir())
    assert actual==sorted(expected),(actual,expected)
    attempts={};scans={}
    for name in expected:
        folder=artifact/name;failures=[]
        code=int((folder/'exit.txt').read_text())
        if code: failures.append(f'nonzero_exit_{code}')
        text=(folder/'stderr.log').read_text(errors='replace')
        diagnostic=[line for line in text.splitlines() if re.search(r'Failed to scan file|Failed to scan|failed to load|panicked|\bERROR\b|Error creating',line)]
        if diagnostic:failures.append('logged_scanner_failure')
        try:scan=json.loads((folder/'scan.json').read_text())
        except (json.JSONDecodeError,UnicodeError):scan=None;failures.append('invalid_json')
        if scan is not None:
            if not scan['functions']:failures.append('empty_declaration_inventory')
            source=(project/'sources/authored-inputs'/name.removeprefix('authored-')) if name.startswith('authored-') else project/'sources/crate-inputs'/name
            walk_root=source/'src' if (source/'src').is_dir() else source
            expected_files={str(p.relative_to(source)) for p in walk_root.rglob('*.rs') if p.is_file()}
            if set(scan['files'])!=expected_files: failures.append('source_file_inventory_mismatch')
            for filename,data in scan['files'].items():
                path=source/filename
                assert path.is_file() and path.resolve().is_relative_to(source.resolve()),filename
                if hashlib.sha256(path.read_bytes()).hexdigest()!=data['sha256']:
                    failures.append('source_hash_mismatch:'+filename)
            scans[name]=scan
        attempts[name]={'id':name,'exit':code,'duration_seconds':int((folder/'duration-seconds.txt').read_text()),
                        'valid':not failures,'failures':failures,'diagnostics':diagnostic,
                        'raw_scan_sha256':hashlib.sha256((folder/'scan.json').read_bytes()).hexdigest(),
                        'stderr_sha256':hashlib.sha256((folder/'stderr.log').read_bytes()).hexdigest()}
    pairs=[('natural',name,f'{name}-{old}',f'{name}-{new}') for name,old,new in [
        ('crc32fast','1.4.2','1.5.0'),('memmap2','0.9.5','0.9.8'),('tempfile','3.19.1','3.20.0'),('fastrand','2.2.0','2.3.0')]]
    pairs += [('authored',x['id'],'authored-base','authored-'+x['id']) for x in authored if x['id']!='base']
    results=[]
    for cohort,name,before,after in pairs:
        row={'cohort':cohort,'id':name,'before':before,'after':after,'valid':attempts[before]['valid'] and attempts[after]['valid']}
        if row['valid']:
            old,new=scans[before],scans[after];queue=plan(old,new);verified=check(old,new,queue)
            union=len(queue['full_review_functions']);queued=len(queue['graph_review_queue'])
            row.update(queue=queue,independent_check=verified,full=union,queued=queued,
                       queue_fraction=queued/union if union else None,
                       changed_file_count=len(queue['changed_file_control']),changed_function_count=len(queue['changed_function_control']))
            if cohort=='authored':
                obligations={'leaf_body':{'leaf','middle','root'},'ordinary_body':{'ordinary','separate'},
                             'removed_edge':{'root'},'new_edge':{'separate'}}
                actual_names={n.split('::')[-1] for n in queue['graph_review_queue']}
                if name in obligations:
                    row['registered_obligations']=sorted(obligations[name])
                    row['registered_obligations_met']=obligations[name].issubset(actual_names)
                else:
                    row['registered_obligations_met']=queue['graph_review_queue']==queue['full_review_functions'] and bool(queue['full_review_fallback_reasons'])
        results.append(row)
    natural=[r for r in results if r['cohort']=='natural']
    return {'source':'terminal saved first attempts; no rerun','attempts':list(attempts.values()),'comparisons':results,
            'natural_valid_pairs':sum(r['valid'] for r in natural),'natural_total_pairs':4,
            'natural_pairs_narrowed':sum(r['queued']<r['full'] for r in natural) if all(r['valid'] and r['full'] for r in natural) else None,
            'scientific_limits':['Convenience pairs; not representative sampling','Queue size is not human review time','No security accuracy or safety certification','Macro expansion off; skipped source and unmapped declarations trigger full review']}

if __name__=='__main__':
    result=analyze(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(result,indent=2)+'\n')
    print('Saved analysis of',len(result['attempts']),'attempts; natural valid pairs',result['natural_valid_pairs'])
