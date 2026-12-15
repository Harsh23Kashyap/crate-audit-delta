"""Independently verify saved queue closure, controls and conservative widening."""
import argparse
import json
import tomllib
from pathlib import Path


def check(old, new, result):
    assert old['schema'] == new['schema'] == 1
    assert old['tool_revision'] == new['tool_revision']
    universe = set(old['functions']).union(new['functions'])
    changed = set()
    for name in universe:
        a = old['functions'][name]['full_item'] if name in old['functions'] else None
        b = new['functions'][name]['full_item'] if name in new['functions'] else None
        if a != b: changed.add(name)
    old_edges = {(x['caller'],x['callee']) for x in old['edges']}
    new_edges = {(x['caller'],x['callee']) for x in new['edges']}
    def effects(s):
        return {(x['caller'],x['callee'],json.dumps(x['effect'],sort_keys=True)) for x in s['effects']}
    initial = changed | {x[0] for x in old_edges.symmetric_difference(new_edges)}
    initial.update(x[0] for x in effects(old).symmetric_difference(effects(new)))
    reachable = set(initial)
    # Fixed-point edge relaxation, independent of the planner's reverse-adjacency BFS.
    while True:
        previous = set(reachable)
        reachable.update(a for a,b in old_edges.union(new_edges) if b in previous)
        if previous == reachable: break
    reasons = set()
    if any(old[k] != new[k] for k in ['quick_mode','expand_macros']):
        reasons.add('scanner_configuration_changed')
    manifests = [tomllib.loads(s['cargo_manifest_toml']) for s in [old,new]]
    for m in manifests: m.get('package',{}).pop('version',None)
    if manifests[0] != manifests[1]: reasons.add('manifest_context_changed')
    if old['build_script_sha256'] != new['build_script_sha256']: reasons.add('build_script_changed')
    if old['files'].keys() != new['files'].keys(): reasons.add('source_file_set_changed')
    changed_files = {f for f in old['files'].keys() | new['files'].keys()
                     if old['files'].get(f,{}).get('sha256') != new['files'].get(f,{}).get('sha256')}
    for f in changed_files:
        if old['files'].get(f,{}).get('context_tokens_sha256') != new['files'].get(f,{}).get('context_tokens_sha256'):
            reasons.add('enclosing_source_context_changed')
    for s in [old,new]:
        if any(f['full_item'] is None for f in s['functions'].values()): reasons.add('unmapped_function')
        if any(s['skipped'].values()): reasons.add('skipped_or_conditional_source')
    expected = universe if reasons else reachable.intersection(universe)
    file_control = {name for s in [old,new] for name,f in s['functions'].items()
                    if f['signature_location']['file'] in changed_files}
    assert result['graph_review_queue'] == sorted(expected), 'review membership mismatch'
    assert result['full_review_functions'] == sorted(universe), 'full control mismatch'
    assert result['changed_function_control'] == sorted(changed), 'function control mismatch'
    assert result['changed_file_control'] == sorted(file_control), 'file control mismatch'
    assert result['propagation_seeds'] == sorted(initial), 'seeds mismatch'
    assert result['changed_files'] == sorted(changed_files), 'source changes mismatch'
    assert result['full_review_fallback_reasons'] == sorted(reasons), 'fallback mismatch'
    assert result['requires_scan_log_and_coverage_validation'] is True
    return {'queue_verified':True,'functions':len(universe),'queued':len(expected),
            'scope':'queue arithmetic only; scanner completeness and scientific claims need separate validation'}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('old',type=Path);p.add_argument('new',type=Path);p.add_argument('queue',type=Path)
    a=p.parse_args();print(json.dumps(check(*[json.loads(x.read_text()) for x in [a.old,a.new,a.queue]]),indent=2))
