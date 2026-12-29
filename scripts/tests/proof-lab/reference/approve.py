"""The owner's answer to the permission prompts of a headless reference run (scripts/tests/proof-lab/reference.sh).

A minimal MCP server on stdio (JSON-RPC 2.0, one message per line) with one tool, `approve`, which Claude Code calls
through --permission-prompt-tool for each call that would show a prompt: an `ask` rule of .claude/settings.json (the
push of developer by /caw-merge, the one prompt of a task) or an `ask` of the root guard. It answers allow, as the
owner does in the lab, whose only remote is a local bare repository; AskUserQuestion is denied, since nobody answers:
the session is told to take the recommended option. The deny rules and the hooks of the copy still hold: a denied call
never reaches a prompt.

Each prompt is appended to the file named by PROOF_LAB_APPROVALS (one JSON object per line: time, tool, input,
answer), so the record of the run says which prompts the owner would have seen.

Usage: python3 -I scripts/tests/proof-lab/reference/approve.py
       (started by Claude Code from --mcp-config; --help prints this)
Exit codes: 0 when stdin closes; 2 a usage error.
Example: claude -p "..." --mcp-config '{"mcpServers": {"prooflab": {"command": "python3", "args": ["-I",
         "scripts/tests/proof-lab/reference/approve.py"]}}}' --permission-prompt-tool mcp__prooflab__approve
"""

import json
import os
import sys
import time

NOBODY = (
    'Nobody answers in this unattended reference run: take the recommended option yourself, say in one line what was '
    'decided, and go on.'
)
TOOL = {
    'name': 'approve',
    'description': 'Answers a permission prompt of the unattended reference run of the proof lab.',
    'inputSchema': {
        'type': 'object',
        'properties': {
            'tool_name': {'type': 'string'},
            'input': {'type': 'object'},
            'tool_use_id': {'type': 'string'},
        },
        'required': ['tool_name', 'input'],
    },
}


def send(message):
    """Writes one JSON-RPC message on stdout."""
    sys.stdout.write(json.dumps(message) + '\n')
    sys.stdout.flush()


def record(tool, tool_input, answer):
    """Appends the prompt and its answer to the file of PROOF_LAB_APPROVALS; a failure to write never stops a run."""
    path = os.environ.get('PROOF_LAB_APPROVALS', '')
    if not path:
        return
    entry = {'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'tool': tool, 'input': tool_input}
    entry['answer'] = answer
    try:
        with open(path, 'a', encoding='utf-8') as handle:
            handle.write(json.dumps(entry) + '\n')
    except OSError:
        pass


def decide(arguments):
    """Returns the answer to one prompt: deny for AskUserQuestion, allow with the input unchanged for anything else."""
    tool = arguments.get('tool_name', '')
    tool_input = arguments.get('input')
    if not isinstance(tool_input, dict):
        tool_input = {}
    if tool == 'AskUserQuestion':
        answer = {'behavior': 'deny', 'message': NOBODY}
    else:
        answer = {'behavior': 'allow', 'updatedInput': tool_input}
    record(tool, tool_input, answer['behavior'])
    return answer


def handle(message):
    """Answers one JSON-RPC message; a notification gets no answer."""
    method = message.get('method')
    ident = message.get('id')
    params = message.get('params') if isinstance(message.get('params'), dict) else {}
    if ident is None:
        return
    if method == 'initialize':
        result = {
            'protocolVersion': params.get('protocolVersion', '2024-11-05'),
            'capabilities': {'tools': {}},
            'serverInfo': {'name': 'proof-lab', 'version': '1'},
        }
    elif method == 'tools/list':
        result = {'tools': [TOOL]}
    elif method == 'tools/call' and params.get('name') == TOOL['name']:
        arguments = params.get('arguments') if isinstance(params.get('arguments'), dict) else {}
        result = {'content': [{'type': 'text', 'text': json.dumps(decide(arguments))}]}
    elif method == 'ping':
        result = {}
    else:
        send({'jsonrpc': '2.0', 'id': ident, 'error': {'code': -32601, 'message': f'unknown method: {method}'}})
        return
    send({'jsonrpc': '2.0', 'id': ident, 'result': result})


def main(argv):
    """Serves stdin until it closes; returns the exit code."""
    if argv in (['--help'], ['-h']):
        print(__doc__)
        return 0
    if argv:
        print('error: no argument but --help', file=sys.stderr)
        return 2
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if isinstance(message, dict):
            handle(message)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
