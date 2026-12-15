"""Authored algorithm diagnostics. These are not Cargo Scan observations."""
import copy
import unittest
from plan_review import plan


def fixture():
    def function(name):
        return {'full_item':{'tokens_sha256':name,'kind':'free'},
                'signature_location':{'file':'src/lib.rs'}}
    return {'schema':1,'tool_revision':'pinned','quick_mode':False,'expand_macros':False,
            'cargo_manifest_toml':'[package]\nname="fixture"\nversion="1.0.0"\n',
            'build_script_sha256':None,
            'files':{'src/lib.rs':{'sha256':'old','context_tokens_sha256':'same'}},
            'functions':{n:function(n) for n in ['root','middle','leaf','unrelated']},
            'edges':[{'caller':'root','callee':'middle'}, {'caller':'middle','callee':'leaf'}],
            'effects':[], 'skipped':{'macros':0,'calls':0}}


class PlannerChecks(unittest.TestCase):
    def test_changed_body_keeps_transitive_callers(self):
        old=fixture();new=copy.deepcopy(old)
        new['functions']['leaf']['full_item']['tokens_sha256']='new'
        new['files']['src/lib.rs']['sha256']='new'
        self.assertEqual(plan(old,new)['graph_review_queue'],['leaf','middle','root'])

    def test_removed_edge_uses_old_graph(self):
        old=fixture();new=copy.deepcopy(old);new['edges']=[]
        self.assertEqual(plan(old,new)['graph_review_queue'],['middle','root'])

    def test_added_edge_uses_new_graph(self):
        old=fixture();old['edges']=[];new=fixture()
        self.assertEqual(plan(old,new)['graph_review_queue'],['middle','root'])

    def test_context_change_forces_full_review(self):
        old=fixture();new=copy.deepcopy(old)
        new['files']['src/lib.rs']={'sha256':'new','context_tokens_sha256':'global-change'}
        result=plan(old,new)
        self.assertEqual(result['graph_review_queue'],result['full_review_functions'])
        self.assertIn('enclosing_source_context_changed',result['full_review_fallback_reasons'])

    def test_unmapped_and_skipped_force_full_review(self):
        old=fixture();new=copy.deepcopy(old)
        new['functions']['leaf']['full_item']=None;new['skipped']['macros']=1
        self.assertEqual(plan(old,new)['full_review_fallback_reasons'],
                         ['skipped_or_conditional_source','unmapped_function'])

    def test_version_alone_is_not_a_dependency_change(self):
        old=fixture();new=copy.deepcopy(old)
        new['cargo_manifest_toml']=old['cargo_manifest_toml'].replace('1.0.0','1.0.1')
        self.assertEqual(plan(old,new)['graph_review_queue'],[])
        new['cargo_manifest_toml']+='[dependencies]\nlibc="0.2"\n'
        self.assertIn('manifest_context_changed',plan(old,new)['full_review_fallback_reasons'])

    def test_effect_only_change_reaches_callers(self):
        old=fixture();new=copy.deepcopy(old)
        new['effects']=[{'caller':'leaf','callee':'std::fs::read','effect':'SinkCall'}]
        self.assertEqual(plan(old,new)['graph_review_queue'],['leaf','middle','root'])

    def test_configuration_mismatch_fails_closed(self):
        old=fixture();new=copy.deepcopy(old);new['tool_revision']='different'
        with self.assertRaises(ValueError):plan(old,new)


if __name__=='__main__': unittest.main(verbosity=2)
