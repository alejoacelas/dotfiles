#!/usr/bin/env python3
"""Predict the message Alejo would write, from his desk, and queue the draft for the docket.
See ../SKILL.md. Runs Codex read-only inside desk with a separate CODEX_HOME that holds only
the login, so his global instructions don't shape the draft."""
import argparse, datetime, glob, json, os, re, shutil, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DESK = Path.home() / 'best/systems/desk'
STATE = Path.home() / '.local/state/draft-as-me'


def export_session(path):
    """The session as Markdown: his prompts, the agent's answers, tool calls by description."""
    out = []
    for line in open(path):
        e = json.loads(line)
        if e.get('isSidechain') or e.get('isMeta'):
            continue
        if e.get('type') == 'user' and isinstance(e['message']['content'], str):
            t = e['message']['content'].strip()
            if not t.startswith(('<task-notification', '<system-reminder', '<command-')):
                out.append(f'## Alejo\n\n{t}\n')
        elif e.get('type') == 'assistant':
            for b in e['message']['content']:
                if b['type'] == 'text' and b['text'].strip():
                    out.append(f'## Agent\n\n{b["text"].strip()}\n')
                elif b['type'] == 'tool_use':
                    i = b['input']
                    out.append(f'- (step) {i.get("description") or i.get("skill") or b["name"]}')
    return '\n'.join(out)


def find_session():
    sid = os.environ.get('CLAUDE_CODE_SESSION_ID')
    hits = glob.glob(str(Path.home() / f'.claude/projects/*/{sid}.jsonl')) if sid else []
    return hits[0] if hits else None


def codex(prompt, model):
    home = STATE / 'codex-home'; home.mkdir(parents=True, exist_ok=True); os.chmod(home, 0o700)
    real, copy = Path.home() / '.codex/auth.json', home / 'auth.json'
    if not copy.exists() or real.stat().st_mtime > copy.stat().st_mtime:
        shutil.copy2(real, copy)
    before = copy.read_bytes()
    out = STATE / f'out-{os.getpid()}.txt'
    r = subprocess.run(['codex', 'exec', '-m', model, '-s', 'read-only', '--skip-git-repo-check', '--disable', 'apps',
                        '-c', 'project_doc_max_bytes=0', '--ephemeral', '-o', str(out), prompt],
                       cwd=DESK, env={**os.environ, 'CODEX_HOME': str(home)}, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=1500)
    if copy.read_bytes() != before:  # the run refreshed the login: keep the real one in step
        shutil.copy2(copy, real)
    text = out.read_text().strip() if out.exists() else ''
    out.unlink(missing_ok=True)
    if not text:
        sys.exit(f'No draft came back from {model}:\n{r.stderr[-800:]}')
    return text


def bb_link(*args):
    if not os.environ.get('BB_THREAD_ID'):
        return None
    r = subprocess.run(['bb', 'later', 'link', *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.startswith('http') else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--where', required=True); ap.add_argument('--about', required=True)
    ap.add_argument('--slug', required=True); ap.add_argument('--people', action='append', default=[])
    ap.add_argument('--session'); ap.add_argument('--no-session', action='store_true')
    ap.add_argument('--no-queue', action='store_true'); ap.add_argument('--queue-date')
    ap.add_argument('--model', default='gpt-6.2-astra')
    a = ap.parse_args()
    now = datetime.datetime.now().astimezone(); today = now.date().isoformat()
    git = lambda *x: subprocess.run(['git', '-C', str(DESK), *x], capture_output=True, text=True)
    git('pull', '--no-rebase', '-q')
    rel = f'requested/{today[:7]}/{today}-draft-{a.slug}'
    item = DESK / rel
    about = a.about
    session = None if a.no_session else (a.session or find_session())
    if session and not a.no_queue:
        item.mkdir(parents=True, exist_ok=True)
        (item / 'session.md').write_text(
            f'---\npeople: []\nfrom: {rel}/README.md\ngist: "The agent session in which Alejo asked for this draft"\n---\n\n'
            + export_session(session))
        about += f'\n\nThe agent session in which he asked for this is saved at `{rel}/session.md`.'
    prompt = (SKILL / 'prompt.md').read_text().format(
        when=now.strftime('%A %-d %B %Y, %H:%M %Z'), where=a.where, about=about)
    draft = codex(prompt, a.model)
    print(draft)
    if a.no_queue:
        return
    item.mkdir(parents=True, exist_ok=True)
    bb, web = bb_link(), bb_link('--web')
    fm = [f'people: [{", ".join(a.people)}]',
          f'why: Alejo asked on {today} for a draft of {a.where}',
          'next: Send the draft, edited as needed (do)',
          f'queued: {a.queue_date or today}'] + ([f'bb: {bb}'] if bb else []) + ([f'bb_web: {web}'] if web else [])
    quoted = '\n'.join('> ' + l if l else '>' for l in draft.splitlines())
    (item / 'README.md').write_text('---\n' + '\n'.join(fm) + f'''\n---

Drafted on {now:%-d %b %Y, %H:%M} by {a.model} reading desk, with the `draft-as-me` skill. Not sent.

**For:** {a.where}

**About:** {a.about}

**Draft:**

{quoted}
''' + (f'\n- Session: [work on this in BB]({bb})\n' if bb else '')
        + ('- [The session it was asked in](session.md)\n' if session else ''))
    git('add', rel); git('commit', '-qm', f'Queue draft-{a.slug} for the docket'); p = git('push', '-q')
    print(f'\n[queued for the {a.queue_date or today} docket: {rel}/README.md' + ('' if p.returncode == 0 else '; PUSH FAILED: ' + p.stderr[-200:]) + ']', file=sys.stderr)


if __name__ == '__main__':
    main()
