"""A simulated terminal: runs a real session and answers, as the person would, the question box and the permission
requests, from a JSON of answers; each answer goes to a log, one JSON per line.

Usage: python3 terminal.py --answers <file> --log <file> --out <file> [--resume <session>] [--limit <seconds>]
                           [--allowed <settings.json>] "<text the person types>"

The answers, each list tried in its order, the first that matches wins:
  questions    [{"match": <regex of the question>, "answer": [<regex of a label>, ...], "text": <free text>}]; with
               no match, the first option, which is the recommended one
  permissions  [{"tool": <regex>, "input": <regex of the command, path or words>, "allow": true|false, "why": <text>}];
               with no match, refused, as by a person who does not know what it is
  typed        [{"match": <regex of the end of the reply>, "text": <what the person types next>}]; each used once
"""

import argparse
import json
import re
import subprocess
import sys
import threading
import time


def said(value):
    """The words of an input a person reads: the command, the path, the text."""
    for name in ('command', 'file_path', 'skill', 'description', 'prompt'):
        if value.get(name):
            return str(value[name])
    return json.dumps(value, ensure_ascii=False)


class Terminal:
    """One session and the person before it."""

    def __init__(self, options):
        with open(options.answers, encoding='utf-8') as file:
            self.answers = json.load(file)
        self.typed = list(self.answers.get('typed', []))
        self.working = set()  # the agents and commands in the background: the session is called back when one ends
        self.log_file = open(options.log, 'a', encoding='utf-8')
        self.out = open(options.out, 'a', encoding='utf-8')
        command = ['claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose']
        command += ['--permission-prompt-tool', 'stdio', '--strict-mcp-config', *self.answers.get('options', [])]
        if options.resume:
            command += ['--resume', options.resume]
        if options.allowed:
            with open(options.allowed, encoding='utf-8') as file:
                command += ['--allowedTools', *json.load(file)['permissions']['allow']]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def log(self, what, **more):
        """One line of the log."""
        self.log_file.write(
            json.dumps({'at': time.strftime('%H:%M:%S'), 'what': what, **more}, ensure_ascii=False) + '\n'
        )
        self.log_file.flush()

    def send(self, message):
        """One message to the session."""
        self.process.stdin.write(json.dumps(message, ensure_ascii=False) + '\n')
        self.process.stdin.flush()

    def write(self, text):
        """What the person types."""
        self.log('typed', text=text)
        self.send({'type': 'user', 'message': {'role': 'user', 'content': text}})

    def choose(self, question):
        """The answer to one question of the box."""
        labels = [option['label'] for option in question['options']]
        for one in self.answers.get('questions', []):
            if re.search(one['match'], question['question'], re.IGNORECASE | re.DOTALL):
                if one.get('text'):
                    return one['text']
                found = (label for wish in one['answer'] for label in labels if re.search(wish, label, re.IGNORECASE))
                return next(found, labels[0])
        return labels[0]

    def permit(self, tool, value):
        """Whether the person allows a call, and why."""
        for one in self.answers.get('permissions', []):
            if re.fullmatch(one['tool'], tool) and re.search(one.get('input', ''), said(value), re.DOTALL):
                return one['allow'], one.get('why', '')
        return False, 'the person does not know this command'

    def request(self, message):
        """Answers one request of the session."""
        asked = message['request']
        if asked.get('subtype') != 'can_use_tool':
            self.log('request', asked=asked)
            answer = {}
        elif asked['tool_name'] == 'AskUserQuestion':
            given = {one['question']: self.choose(one) for one in asked['input']['questions']}
            for one in asked['input']['questions']:
                options = [option['label'] for option in one['options']]
                self.log(
                    'question',
                    header=one.get('header'),
                    question=one['question'],
                    options=options,
                    answer=given[one['question']],
                )
            answer = {'behavior': 'allow', 'updatedInput': {**asked['input'], 'answers': given}}
        else:
            allowed, why = self.permit(asked['tool_name'], asked['input'])
            self.log('permission', tool=asked['tool_name'], input=said(asked['input'])[:600], allowed=allowed, why=why)
            answer = (
                {'behavior': 'allow', 'updatedInput': asked['input']}
                if allowed
                else {'behavior': 'deny', 'message': why or 'The person refused it.'}
            )
        self.send(
            {
                'type': 'control_response',
                'response': {'subtype': 'success', 'request_id': message['request_id'], 'response': answer},
            }
        )

    def next_text(self, reply):
        """What the person types after a reply: the first of the list that fits it, used once."""
        for one in self.typed:
            if re.search(one['match'], reply, re.IGNORECASE | re.DOTALL):
                self.typed.remove(one)
                return one['text']
        return None

    def run(self, text):
        """The conversation, from the first text to a reply with nothing left to type."""
        self.write(text)
        for line in self.process.stdout:
            self.out.write(line)
            self.out.flush()
            message = json.loads(line)
            if message.get('type') == 'control_request':
                self.request(message)
            elif message.get('type') == 'system' and message.get('subtype') == 'init':
                self.log('session', id=message['session_id'])
            elif message.get('subtype') == 'task_started' and message.get('is_backgrounded'):
                self.working.add(message['task_id'])
                self.log('background', task=message.get('description'))
            elif message.get('subtype') == 'task_notification' and message['task_id'] in self.working:
                self.working.remove(message['task_id'])
                self.log('background ended', task=message.get('summary', '')[:200])
            elif message.get('type') == 'result':
                reply = message.get('result') or ''
                self.log('reply', text=reply[-600:], cost=message.get('total_cost_usd'), turns=message.get('num_turns'))
                if self.working:
                    continue  # the turn ended while a task works: its end starts the next one
                more = self.next_text(reply)
                if more:
                    self.write(more)
                else:
                    self.process.stdin.close()
        return self.process.wait()


def main():
    """The command line."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('--answers', '--log', '--out'):
        parser.add_argument(name, required=True)
    for name in ('--resume', '--allowed'):
        parser.add_argument(name)
    parser.add_argument('--limit', type=int, default=1500)
    parser.add_argument('text')
    options = parser.parse_args()
    terminal = Terminal(options)
    clock = threading.Timer(options.limit, terminal.process.terminate)
    clock.start()
    try:
        code = terminal.run(options.text)
    finally:
        clock.cancel()
    terminal.log('end', code=code)
    return code


if __name__ == '__main__':
    sys.exit(main())
