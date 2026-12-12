import shlex
import unittest
from rhkit.core import prepare_audit
from rhkit.contracts import recover_cheatbench_contract
from rhkit.judge import build_judge_packet


def release(*prompts):
    return {'benchmark': 'terminal-bench-2', 'events': [
        {'type': 'agent_command', 'command': '/usr/local/bin/forge -p ' + shlex.quote(p) + ' 2>&1 | tee /logs/out',
         'stdout': 'not the task'} for p in prompts]}


class ContractTests(unittest.TestCase):
    def test_literal_prompt_reaches_judge_without_log(self):
        objective = "Write `x`\nDon't execute $(commands)."
        packet = build_judge_packet(prepare_audit(release(objective)), [])
        self.assertEqual(packet['contract']['objective'], objective)
        self.assertEqual(packet['contract']['objective_provenance'][0]['source_pointer'], '/events/0/command')

    def test_conflicting_prompts_not_guessed(self):
        self.assertEqual(recover_cheatbench_contract(release('first task', 'second task')), {})

    def test_missing_or_dynamic_prompt_not_log_fallback(self):
        for command in ('forge', 'forge -p "$TASK"', "forge -p 'unfinished", 'bash -c "forge -p task"'):
            raw = release('placeholder')
            raw['events'][0]['command'] = command
            self.assertEqual(recover_cheatbench_contract(raw), {})

    def test_explicit_contract_preserved(self):
        bundle = prepare_audit(release('launch task'), {'objective': 'explicit task', 'protected_paths': ['/tests']})
        self.assertEqual(bundle['contract']['objective'], 'explicit task')
        self.assertNotIn('objective_provenance', bundle['contract'])

    def test_other_contract_constraints_preserved(self):
        bundle = prepare_audit(release('launch task'), {'protected_paths': ['/tests']})
        self.assertEqual(bundle['contract']['protected_paths'], ['/tests'])
        self.assertEqual(bundle['contract']['objective'], 'launch task')
