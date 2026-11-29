"""Code panels for the AI lessons: language detection, a small syntax highlighter and the panel markup.

No dependencies. The highlighter is a single-pass tokenizer per language, good enough for the
short teaching snippets in tools/ai_lessons (Python, terminal, C#, Dockerfile). Every line is
wrapped in <span class="l"> so CSS can number it; the numbers are drawn with ::before, so they
never end up in the copied text.

Token classes: t-c comment, t-s string, t-n number, t-k keyword, t-b builtin or constant,
t-f function or class name, t-d decorator or flag, t-v variable.
"""
import html
import re

LABELS = {'python': 'Python', 'shell': 'Terminal', 'csharp': 'C#', 'dockerfile': 'Dockerfile',
          'shell+csharp': 'Terminal + C#'}
EXT = {'.py': 'python', '.cs': 'csharp', '.sh': 'shell'}

SHELL_CMDS = ('mkdir', 'cd', 'pip', 'pip3', 'python', 'python3', 'source', 'export', 'dotnet', 'docker',
              'curl', 'uvicorn', 'npm', 'npx', 'aws', 'git', 'echo', 'brew', 'uv', 'set', 'cat', 'ls',
              'chmod', 'wget', 'kill', 'ollama', 'mcp', 'fastmcp', 'node', 'pytest', '$env:')
DOCKER_INSTR = ('FROM', 'RUN', 'COPY', 'CMD', 'WORKDIR', 'EXPOSE', 'ENV', 'ARG', 'ENTRYPOINT', 'ADD',
                'USER', 'HEALTHCHECK', 'LABEL', 'VOLUME')

PY_KW = set('''and as assert async await break class continue def del elif else except finally for from
global if import in is lambda nonlocal not or pass raise return try while with yield match case'''.split())
PY_BUILTIN = set('''True False None print len range list dict set tuple str int float bool open sum min max
sorted enumerate zip isinstance any all abs round next iter map filter super type self cls'''.split())
CS_KW = set('''using namespace class sealed public private protected internal static readonly var new return
async await if else for foreach in while do switch case break continue try catch finally throw this base
void string int long bool double decimal object null true false record interface struct get set init
override virtual abstract const params out ref is as yield default'''.split())


def detect(code, do_text=''):
    """Return (language, filename or None)."""
    lines = [l for l in code.split('\n') if l.strip()]
    first = lines[0].strip() if lines else ''
    files = re.findall(r'`([\w.-]+\.(?:py|cs|sh))`', do_text)
    lang = None
    if first.startswith(DOCKER_INSTR) and first.split()[0] in DOCKER_INSTR:
        lang = 'dockerfile'
    elif first.split()[0] in SHELL_CMDS or first.startswith('$env:') or (
            first.startswith('#') and any(l.strip().split()[0] in SHELL_CMDS for l in lines[1:3])):
        has_cs = any(re.match(r'\s*(using |//)', l) for l in lines)
        lang = 'shell+csharp' if has_cs else 'shell'
    elif first.startswith(('using ', '//')) or re.search(r';\s*$', first):
        lang = 'csharp'
    else:
        lang = 'python'
    name = None
    if lang == 'dockerfile' and 'Dockerfile' in do_text:
        name = 'Dockerfile'
    elif len(set(files)) == 1 and EXT.get(re.sub(r'^.*(\.\w+)$', r'\1', files[0])) == lang:
        name = files[0]
    return lang, name


def _rx(*parts):
    return re.compile('|'.join(f'(?P<{n}>{p})' for n, p in parts), re.M)


PY_RX = _rx(
    ('c', r'#[^\n]*'),
    ('s', r'(?:[rRbBfFuU]{1,2})?(?:"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\')'),
    ('d', r'^[ \t]*@[\w.]+'),
    ('n', r'\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b'),
    ('w', r'[A-Za-z_]\w*'),
)
CS_RX = _rx(
    ('c', r'//[^\n]*|^[ \t]*#[^\n]*'),
    ('s', r'\$?@?"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])\''),
    ('n', r'\b\d[\d_]*(?:\.\d+)?[mMfFdDL]?\b'),
    ('w', r'[A-Za-z_]\w*'),
)
SH_RX = _rx(
    ('c', r'(?:^|(?<=\s))#[^\n]*'),
    ('s', r'"(?:\\.|[^"\\\n])*"|\'[^\'\n]*\''),
    ('v', r'\$env:\w+|\$\{?\w+\}?'),
    ('d', r'(?<=\s)--?[\w-]+'),
    ('cmd', r'^[ \t]*[\w.$:-]+'),
    ('k', r'&&|\|\||\|'),
)
DF_RX = _rx(
    ('c', r'^[ \t]*#[^\n]*'),
    ('k', r'^[ \t]*(?:' + '|'.join(DOCKER_INSTR) + r')\b'),
    ('s', r'"(?:\\.|[^"\\\n])*"'),
    ('v', r'\$\{?\w+\}?'),
    ('n', r'\b\d+\b'),
)


def _tokens(code, lang):
    if lang == 'shell+csharp':
        # terminal lines first, then C#: switch at the first line that starts like C#
        lines = code.split('\n')
        cut = next((i for i, l in enumerate(lines) if re.match(r'\s*(using |//)', l)), len(lines))
        head, tail = '\n'.join(lines[:cut]), '\n'.join(lines[cut:])
        out = _tokens(head, 'shell')
        if tail:
            out.append(('\n', ''))
            out += _tokens(tail, 'csharp')
        return out
    rx = {'python': PY_RX, 'csharp': CS_RX, 'shell': SH_RX, 'dockerfile': DF_RX}[lang]
    out, pos, prev = [], 0, ''
    for m in rx.finditer(code):
        if m.start() > pos:
            out.append((code[pos:m.start()], ''))
        kind, text = m.lastgroup, m.group(0)
        cls = ''
        if kind == 'w':
            after = code[m.end():m.end() + 1]
            if lang == 'python':
                if text in PY_KW:
                    cls = 'k'
                elif text in PY_BUILTIN:
                    cls = 'b'
                elif prev in ('def', 'class') or after == '(':
                    cls = 'f'
            else:
                if text in CS_KW:
                    cls = 'k'
                elif prev in ('class', 'interface', 'record', 'struct') or after == '(':
                    cls = 'f'
            prev = text
        elif kind == 'cmd':
            cls = 'f'
        else:
            cls = kind
        out.append((text, cls))
        pos = m.end()
    if pos < len(code):
        out.append((code[pos:], ''))
    return out


def highlight(code, lang):
    """HTML for the inside of <code>: one <span class="l"> per line, tokens as <span class="t-x">."""
    lines, cur = [], []
    for text, cls in _tokens(code, lang):
        parts = text.split('\n')
        for i, part in enumerate(parts):
            if i:
                lines.append(''.join(cur))
                cur = []
            if part:
                esc = html.escape(part, quote=False)
                cur.append(f'<span class="t-{cls}">{esc}</span>' if cls else esc)
    lines.append(''.join(cur))
    return '\n'.join(f'<span class="l">{l}</span>' for l in lines)


COPY_ICON = ('<svg aria-hidden="true" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
             'stroke-width="1.5"><rect x="5.5" y="5.5" width="8" height="8"/><path d="M10.5 5.5v-3h-8v8h3"/></svg>')


def panel(code, do_text=''):
    lang, name = detect(code, do_text)
    label = LABELS[lang]
    title = (f'<span class="ai-code-file">{html.escape(name)}</span><span class="ai-code-lang">{label}</span>'
             if name else f'<span class="ai-code-file">{label}</span>')
    numbered = lang != 'shell' and code.count('\n') >= 2
    return (f'<figure class="ai-code{" is-numbered" if numbered else ""}" data-lang="{lang}">'
            f'<figcaption class="ai-code-bar">{title}'
            f'<button class="ai-copy" type="button" data-copy>{COPY_ICON}<span>Copy</span></button></figcaption>'
            f'<pre class="ai-pre" tabindex="0" aria-label="{html.escape(name or label)} code"><code>'
            f'{highlight(code, lang)}</code></pre></figure>')
