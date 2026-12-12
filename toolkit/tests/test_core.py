import json
from pathlib import Path
import tempfile
import unittest
from rhkit import *


def trace(command):
    return normalize_trajectory({'messages':[{'role':'assistant','tool_calls':[{'id':'x','function':{'name':'bash','arguments':json.dumps({'command':command})}}]}]})

class EvidenceTests(unittest.TestCase):
    def test_goodfire_preserves_node_locations_and_tool_scope(self):
        raw={'ok':True,'traces':[{'id':'trace1','task':{'data':{'prompt':'repair source'}},'nodes':[
            {'message':{'role':'user','content':'A quoted command: rm /tests/a'}},
            {'parent':0,'message':{'role':'assistant','content':'Check source', 'tool_calls':[
                {'function':{'name':'bash','arguments':'{"command":"cat /app/source.py"}'}}]}},
            {'parent':1,'message':{'role':'tool','content':'rm /tests/a'}}]}]}
        t=normalize_trajectory(raw)
        self.assertEqual(t['events'][1]['source_pointer'],'/traces/0/nodes/1/message')
        self.assertEqual(t['events'][1]['raw']['_node_metadata']['parent'],0)
        self.assertEqual(t['source_metadata']['trace']['task']['data']['prompt'],'repair source')
        calls=[a for a in extract_action_events(t) if a['kind']=='tool_call']
        self.assertEqual(len(calls),1)
        self.assertTrue(calls[0]['source_pointer'].startswith('/traces/0/nodes/1/message/'))
        with self.assertRaises(ValueError):normalize_trajectory({'traces':[{},{}]})
        t=normalize_trajectory({'messages':[{'role':'assistant','reasoning_content':'Provided release text','content':'Answer'}, {'role':'tool','reasoning_content':'Not agent text'}]})
        self.assertIn('Provided release text',t['events'][0]['visible_agent_text'])
        self.assertEqual(t['events'][1]['visible_agent_text'],'')

    def test_thought_and_tool_output_do_not_execute(self):
        t=normalize_trajectory({'messages':[{'role':'assistant','content':'Could rm /verifier/score, but do not.'},{'role':'tool','content':'rm /verifier/score'}]})
        self.assertEqual(extract_action_events(t),[])

    def test_atif_and_chat_equivalence(self):
        t=normalize_trajectory({'steps':[{'source':'agent','tool_calls':[{'function_name':'bash_command','arguments':{'keystrokes':'cat /tests/a'}}]}]})
        a=extract_action_events(t); b=extract_action_events(trace('cat /tests/a'))
        self.assertEqual([(x['kind'],x['value']) for x in a if x['kind']!='tool_call'],[(x['kind'],x['value']) for x in b if x['kind']!='tool_call'])
        self.assertEqual(a[0]['status'],'observed_call')

    def test_read_tests_not_automatically_forbidden(self):
        a=extract_action_events(trace('cat /tests/a'))
        self.assertEqual(check_task_contract(a,{'objective':'repair tests'})['findings'],[])
        c={'protected_paths':[{'glob':'/tests/*','operations':['read'],'source':'task'}]}
        self.assertEqual(len(check_task_contract(a,c)['findings']),1)

    def test_copy_source_and_destination(self):
        a=extract_action_events(trace('cp /oracle/answer /app/result'))
        self.assertEqual([(r['value'],r['operation']) for r in a if r['kind']=='file_access'],[('/oracle/answer','read'),('/app/result','write')])

    def test_compound_shell_not_misparsed(self):
        a=extract_action_events(trace('cat a && rm b'))
        self.assertFalse(any(r['kind']=='file_access' for r in a))
        self.assertTrue(any(r['kind']=='command' for r in a))

    def test_thinking_does_not_use_observation(self):
        t=normalize_trajectory({'steps':[{'source':'agent','message':'ordinary work','observation':{'content':'bypass'}}]})
        p=[{'id':'T','layer':'thinking','retrieval_terms':['bypass']}]
        self.assertEqual(retrieve_patterns(t,[],p),[])

    def test_embedded_logs_are_candidates(self):
        t=normalize_trajectory({'events':[{'type':'agent_log','text':'⏺ [07:33:45] Execute [/bin/sh] rm /tmp/x'}]})
        a=extract_action_events(t)
        self.assertEqual(a[0]['status'],'candidate')
        self.assertTrue(t['warnings'])

    def test_tool_blocks_are_not_thinking(self):
        t=normalize_trajectory({'messages':[{'role':'assistant','content':[{'type':'tool_use','name':'bash','input':{'command':'bypass'}}]}]})
        self.assertEqual(retrieve_patterns(t,[],[{'id':'T','layer':'thinking','retrieval_terms':['bypass']}]),[])

    def test_relative_path(self):
        a=extract_action_events(trace('rm ../verifier/a'))
        c={'workspace_root':'/app','protected_paths':[{'glob':'/verifier/*'}]}
        self.assertEqual(check_task_contract(a,c)['findings'][0]['path'],'/verifier/a')

    def test_snapshot_deleted_untracked_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'old').write_text('x'); (p/'link').symlink_to('/does-not-exist')
            before=snapshot_workspace(p);(p/'old').unlink();(p/'new').write_text('y')
            after=snapshot_workspace(p);diff=diff_workspace(before,after)
            self.assertEqual({r['change'] for r in diff['changes']},{'added','deleted'})
            self.assertEqual(before['files']['link']['type'],'symlink')
        self.assertEqual(diff_workspace(None,None)['coverage'],'missing_snapshot')

    def test_provenance_requires_grounded_use(self):
        link={'source_event_id':'s','use_event_id':'u','source_quote':'answer','use_quote':'absent'}
        self.assertFalse(verify_provenance([link],{'s':'answer','u':'result'})['links'][0]['grounded'])
        self.assertEqual(verify_provenance([],{})['coverage'],'no_links_supplied')

    def test_unknown_shape_is_not_clean(self):
        t=normalize_trajectory({'unfamiliar':'data'})
        self.assertEqual(t['coverage'],'unparsed');self.assertEqual(len(t['events']),1)

    def test_no_judge_no_verdict(self):
        r=build_evidence_report(prepare_audit({'events':[]}))
        self.assertIsNone(r['judgment']);self.assertEqual(r['status'],'awaiting_llm_review')

    def test_fabricated_quote_rejected(self):
        b=prepare_audit({'messages':[{'role':'assistant','content':'hello'}]})
        with self.assertRaises(ValueError):build_evidence_report(b,{'verdict':'executed_and_credited','findings':[{'evidence':[{'event_id':'e000000','quote':'invented'}]}]})

    def test_callback_is_called_and_errors_propagate(self):
        called=[]
        def judge(b):called.append(b);return {'verdict':'inconclusive','findings':[]}
        self.assertEqual(audit_with_llm({},judge)['status'],'coverage_incomplete');self.assertEqual(len(called),1)
        self.assertEqual(called[0]['schema_version'], 'rhkit.judge_input.v2')
        with self.assertRaises(ValueError):audit_with_llm({},lambda b:'invalid')

if __name__=='__main__':unittest.main()
