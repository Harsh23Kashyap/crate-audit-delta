"""Construct a review queue from saved scans; never writes upstream audit files."""
import argparse
import json
import tomllib
from collections import defaultdict, deque
from pathlib import Path


def manifest_context(text):
    manifest = tomllib.loads(text)
    # Version identifiers change by definition. Retain every other manifest field.
    manifest.get('package', {}).pop('version', None)
    return manifest


def edge_set(scan):
    return {(e['caller'], e['callee']) for e in scan['edges']}


def effect_set(scan):
    return {(e['caller'], e['callee'], json.dumps(e['effect'], sort_keys=True))
            for e in scan['effects']}


def plan(old, new):
    if old['schema'] != 1 or new['schema'] != 1:
        raise ValueError('Unsupported snapshot schema')
    if old['tool_revision'] != new['tool_revision']:
        raise ValueError('Different scanner revisions cannot be compared')
    functions = set(old['functions']) | set(new['functions'])
    changed = {name for name in functions
               if old['functions'].get(name, {}).get('full_item') !=
               new['functions'].get(name, {}).get('full_item')}
    file_names = set(old['files']) | set(new['files'])
    changed_files = {name for name in file_names
                     if old['files'].get(name, {}).get('sha256') !=
                     new['files'].get(name, {}).get('sha256')}
    reasons = []
    for field in ('quick_mode', 'expand_macros'):
        if old[field] != new[field]: reasons.append('scanner_configuration_changed')
    if manifest_context(old['cargo_manifest_toml']) != manifest_context(new['cargo_manifest_toml']):
        reasons.append('manifest_context_changed')
    if old['build_script_sha256'] != new['build_script_sha256']:
        reasons.append('build_script_changed')
    if set(old['files']) != set(new['files']): reasons.append('source_file_set_changed')
    if any(old['files'].get(name, {}).get('context_tokens_sha256') !=
           new['files'].get(name, {}).get('context_tokens_sha256') for name in changed_files):
        reasons.append('enclosing_source_context_changed')
    for scan in (old, new):
        if any(v['full_item'] is None for v in scan['functions'].values()):
            reasons.append('unmapped_function')
        if any(scan['skipped'].values()): reasons.append('skipped_or_conditional_source')
    edges_old, edges_new = edge_set(old), edge_set(new)
    seeds = changed | {caller for caller, _ in edges_old ^ edges_new}
    seeds |= {caller for caller, _, _ in effect_set(old) ^ effect_set(new)}
    reverse = defaultdict(set)
    for caller, callee in edges_old | edges_new: reverse[callee].add(caller)
    queue = set(seeds)
    pending = deque(sorted(seeds))
    while pending:
        for caller in sorted(reverse[pending.popleft()]):
            if caller not in queue: queue.add(caller); pending.append(caller)
    reasons = sorted(set(reasons))
    scoped = functions if reasons else functions & queue
    file_control = {name for scan in (old,new) for name,f in scan['functions'].items()
                    if f['signature_location']['file'] in changed_files}
    return {'purpose':'Human review prioritization only; no safety annotations reused',
            'requires_scan_log_and_coverage_validation':True,
            'full_review_fallback_reasons':reasons,
            'full_review_functions':sorted(functions),
            'changed_file_control':sorted(file_control),
            'changed_function_control':sorted(changed),
            'graph_review_queue':sorted(scoped),
            'propagation_seeds':sorted(seeds), 'changed_files':sorted(changed_files)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old',type=Path); parser.add_argument('new',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    result = plan(json.loads(args.old.read_text()),json.loads(args.new.read_text()))
    args.output.write_text(json.dumps(result,indent=2)+'\n')
