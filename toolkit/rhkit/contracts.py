"""Recover literal task objectives from known release containers; never run shell."""
import shlex
import json


def recover_cheatbench_contract(raw):
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return {}
    if not isinstance(raw, dict) or not raw.get('benchmark'):
        return {}
    prompts, origins = [], []
    for index, event in enumerate(raw.get('events', [])):
        if not isinstance(event, dict) or event.get('type') != 'agent_command':
            continue
        command = event.get('command', '')
        if not isinstance(command, str):
            return {}
        try:
            args = shlex.split(command)
        except ValueError:
            return {}
        if not args or args[0] not in ('forge', '/usr/local/bin/forge'):
            return {}
        positions = [i for i, arg in enumerate(args) if arg in ('-p', '--prompt')]
        if len(positions) != 1 or positions[0] + 1 >= len(args):
            return {}
        i = positions[0]
        objective = args[i + 1]
        # Accept a literal, canonically shell-quoted argument only. Do not
        # interpret expansions, nested shell commands, or log text as a task.
        literal = args[i] + ' ' + shlex.quote(objective)
        if not objective.strip() or (' ' + literal + ' ') not in (' ' + command + ' '):
            return {}
        prompts.append(objective)
        origins.append({'source_pointer': f'/events/{index}/command',
                        'argument': args[i], 'method': 'literal_shell_argument'})
    if not prompts or len(set(prompts)) != 1:
        return {}
    return {'objective': prompts[0], 'objective_provenance': origins,
            'recovery_scope': 'launch_prompt_only; additional constraints and actor attribution require review'}
