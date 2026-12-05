#!/usr/bin/env python3
"""Generate the AI subject in the same format as the other subjects.

Each lesson is one page in ai/, built from tools/ai_lessons/ai<NN>.py (one LESSON dict).
The page follows the fixed explainer format: workbench sidebar, topbar, header with a lede
list, a Kit.story walkthrough drawn from the lesson's flow, "Try it yourself" (an experiment:
hand-written fragments for AI1 and AI2, tools/ai_lessons/labs.py for the rest, then the build steps), done-when,
cheat-sheet, quiz and footer. The roadmap in ai/index.html is regenerated between its markers.

ai/agent-builder-playbook.html is hand-built (not a lesson); the builder links it from the sidebar and the
roadmap, and refreshes only its sidebar.

Optional per-lesson fragments in tools/ai_lessons/fragments/<id>.body.html, <id>.script.js
and <id>.style.css are inserted into the page as they are.

Text rules: `code` becomes an inline monospace span, **bold** becomes <b>, straight quotes
and three-dot ellipses become typographic ones, and everything else is escaped.

Run from the repo root:  python3 tools/build_ai.py
"""
import html
import importlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AI = os.path.join(ROOT, 'ai')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
FRAG = os.path.join(ROOT, 'tools', 'ai_lessons', 'fragments')

from ai_code import panel
from ai_lessons.diagrams import DIAGRAMS  # noqa: E402  (tools/ is on sys.path above)
from ai_lessons.labs import LABS, CHECKLISTS  # noqa: E402
from ai_lessons.workshop.problems import PROBLEMS, ENVS  # noqa: E402

START, END = '<!-- phases:start -->', '<!-- phases:end -->'

CODE_CSS = """  /* Code panel: an editor-style block on the near-black field, in both themes. */
  :root { --code-panel: var(--color-field); --code-bar: oklch(23.5% 0.011 265); --code-rule: oklch(100% 0 0 / 0.1);
    --code-ink: oklch(93% 0.006 265); --code-muted: oklch(66% 0.014 265); --code-kw: oklch(76% 0.13 264);
    --code-str: oklch(87% 0.14 120); --code-num: oklch(81% 0.12 65); --code-fn: oklch(84% 0.09 205); --code-var: oklch(80% 0.1 330); }
  :root[data-theme="dark"] { --code-panel: oklch(12.5% 0.008 265); --code-bar: oklch(17% 0.01 265); --code-rule: oklch(100% 0 0 / 0.12); }
  .ai-code { margin: 0; min-width: 0; background: var(--code-panel); color: var(--code-ink); box-shadow: inset 0 0 0 1px var(--code-rule); }
  .ai-code-bar { display: flex; align-items: center; gap: var(--space-sm); min-height: 44px; padding: 0 var(--space-2xs) 0 var(--space-md);
    background: var(--code-bar); border-bottom: 1px solid var(--code-rule); font: 500 var(--text-xs)/1.2 var(--font-body); }
  .ai-code-file { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--mono); font-weight: 500; color: var(--code-ink); }
  .ai-code-lang { color: var(--code-muted); white-space: nowrap; }
  .ai-copy { margin-left: auto; display: inline-flex; align-items: center; gap: var(--space-xs); min-height: 36px; padding: 0 var(--space-sm);
    font: 500 var(--text-xs)/1 var(--font-body); color: var(--code-ink); background: transparent; border: 0; border-radius: 0;
    box-shadow: inset 0 0 0 1px var(--code-rule); cursor: pointer; transition: box-shadow var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out); }
  .ai-copy:hover { box-shadow: inset 0 0 0 1px var(--code-muted); }
  .ai-copy:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
  .ai-copy.is-done { color: var(--code-str); box-shadow: inset 0 0 0 1px var(--code-str); }
  .ai-pre { margin: 0; padding: var(--space-md) var(--space-md) var(--space-md) var(--space-md); overflow-x: auto; max-width: 100%;
    font: 400 13.5px/1.7 var(--mono); white-space: pre; tab-size: 4; font-variant-ligatures: none; color: var(--code-ink); background: transparent; }
  .ai-pre:focus-visible { outline: 2px solid var(--color-focus); outline-offset: -2px; }
  /* Walkthrough diagram: full width on desktop; on phones it keeps a readable size and scrolls sideways. */
  .ai-story-svg.diagram { display: block; width: 100%; height: auto; min-width: 0; }
  @media (max-width: 560px) { .ai-story-scroll { overflow-x: auto; } .ai-story-svg.diagram { min-width: 620px; } }
  /* Try-it labs (tools/ai_lessons/labs.py): controls on the left, the live result on the right. */
  .lab-grid { display: grid; gap: var(--space-md); margin-top: var(--space-md); min-width: 0; }
  @media (min-width: 900px) { .lab-grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } }
  .lab-in { display: grid; gap: var(--space-sm); align-content: start; min-width: 0; }
  .lab-ctl { min-width: 0; }
  .lab-ctl label, .lab-lab { display: flex; justify-content: space-between; gap: var(--space-xs); margin: 0 0 var(--space-3xs); font-size: 14px; color: var(--fg-soft); }
  .lab-ctl output { font-family: var(--mono); font-size: 13px; color: var(--fg); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .lab-range { width: 100%; min-height: 32px; accent-color: var(--accent-text); }
  .lab-range:focus-visible, .lab-check input:focus-visible { outline: 2px solid var(--color-focus); outline-offset: 2px; }
  .lab-seg { justify-content: flex-start; margin: 0; }
  .lab-check { display: flex; gap: var(--space-xs); align-items: flex-start; min-height: 32px; font-size: 14px; color: var(--fg-soft); cursor: pointer; }
  .lab-check input { width: 18px; height: 18px; margin: var(--space-3xs) 0 0; flex: none; accent-color: var(--accent-text); }
  .lab-out { min-width: 0; display: grid; gap: var(--space-xs); align-content: start; padding-top: var(--space-sm); border-top: 2px solid var(--line); }
  @media (min-width: 900px) { .lab-out { padding: 0 0 0 var(--space-md); border-top: 0; border-left: 2px solid var(--line); } }
  .lab-head { margin: 0; font-size: 20px; font-weight: 600; line-height: 1.3; color: var(--fg); font-variant-numeric: tabular-nums; }
  .lab-head.ok { color: var(--good-text); } .lab-head.bad { color: var(--bad-text); }
  .lab-rows { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: var(--space-3xs) var(--space-sm); margin: 0; font-size: 14px; }
  .lab-rows dt { color: var(--muted); min-width: 0; } .lab-rows dd { margin: 0; text-align: right; font-family: var(--mono); font-size: 13px; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
  .lab-bars { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--space-2xs); }
  .lab-bar { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: var(--space-3xs) var(--space-xs); font-size: 13.5px; }
  .lab-bar .w { min-width: 0; overflow-wrap: anywhere; color: var(--fg-soft); }
  .lab-bar .x { font-family: var(--mono); font-size: 12.5px; color: var(--fg); font-variant-numeric: tabular-nums; }
  .lab-bar .track { grid-column: 1 / -1; height: 10px; background: var(--panel-2); }
  .lab-bar .track i { display: block; height: 100%; background: var(--accent-text); transform-origin: left; transform: scaleX(var(--p, 0)); transition: transform 200ms ease-out; }
  .lab-bar.ok .track i { background: var(--good-text); } .lab-bar.bad .track i { background: var(--red); }
  .lab-rows:empty, .lab-bars:empty, .lab-checks:empty { display: none; }
  .lab-checks li { font-family: var(--font-body, inherit); font-size: 14px; }
  @media (prefers-reduced-motion: reduce) { .lab-bar .track i { transition: none; } }
  .ai-pre code { font: inherit; color: inherit; background: none; padding: 0; border: 0; border-radius: 0; counter-reset: ln; }
  .ai-code.is-numbered .ai-pre { padding-left: var(--space-xs); }
  .ai-code.is-numbered .l::before { counter-increment: ln; content: counter(ln); display: inline-block; width: 3ch; margin-right: var(--space-md);
    text-align: right; color: var(--code-muted); opacity: 0.7; user-select: none; -webkit-user-select: none; }
  .ai-pre .t-c { color: var(--code-muted); }
  .ai-pre .t-s { color: var(--code-str); }
  .ai-pre .t-n, .ai-pre .t-b { color: var(--code-num); }
  .ai-pre .t-k { color: var(--code-kw); font-weight: 500; }
  .ai-pre .t-f { color: var(--code-fn); }
  .ai-pre .t-d { color: var(--code-kw); }
  .ai-pre .t-v { color: var(--code-var); }
  .ai-pre ::selection { background: var(--color-mark); color: var(--color-mark-ink); }
  @media (max-width: 560px) { .ai-pre { font-size: 12.5px; padding: var(--space-sm); } .ai-code-bar { padding-left: var(--space-sm); } }
  @media (prefers-reduced-motion: reduce) { .ai-copy { transition: none; } }
"""



def curly(text):
    n = [0]

    def rep(_):
        n[0] += 1
        return '“' if n[0] % 2 else '”'
    return re.sub(r'"', rep, text)


def inline(text):
    """Escape, then `code` -> mono span, **bold** -> <b>, typographic quotes and ellipsis.

    Code spans are lifted out first so their quotes and dots stay straight (what you type)."""
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return f'\x00{len(codes) - 1}\x00'
    t = re.sub(r'`([^`]+)`', keep, text)
    t = curly(html.escape(t, quote=False)).replace('...', '…')
    t = re.sub(r"(?<=\w)'(?=\w)", '’', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\x00(\d+)\x00', lambda m: f'<span class="mono">{html.escape(codes[int(m.group(1))], quote=False)}</span>', t)


def ul(items, cls=''):
    attr = f' class="{cls}"' if cls else ''
    return f'<ul{attr}>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul>'


def fragment(lid, kind):
    path = os.path.join(FRAG, f"ai{lid[2:].zfill(2)}.{kind}")
    return open(path, encoding='utf-8').read() if os.path.exists(path) else ''


def subject_list(ready_count):
    """The subject list, copied from a built subject page so every page shows the same list."""
    src = open(os.path.join(ROOT, 'angular', 'index.html'), encoding='utf-8').read()
    nav = re.search(r'<nav class="wb-subjects".*?</nav>', src, re.S).group(0)
    # keep the other subjects exactly as they are, and make the AI item the current one
    nav = re.sub(r'<li><a href="\.\./ai/index\.html">AI<span class="n">\d+</span></a></li>', '', nav)
    nav = re.sub(r'<li><span class="soon">AI<span class="n">[^<]*</span></span></li>', '', nav)
    nav = re.sub(r'\s*aria-current="[^"]*"', '', nav)   # the copied page marks itself current; only AI is here
    ai = f'<li><a href="index.html" aria-current="true">AI<span class="n">{ready_count}</span></a></li>'
    return nav.replace('</ul></nav>', ai + '</ul></nav>')


def sidebar(lid, lessons, phases):
    out = ['<!-- shell:start -->',
           '<aside class="wb-side" aria-label="Site">',
           '<a class="wb-mark" href="../index.html" aria-label="See How It Works, home"><span>See How</span><span>It Works</span></a>',
           '<details class="wb-pages" open data-wb-pages>',
           '<summary>AI pages</summary>',
           '<nav aria-label="AI pages">',
           '<a class="wb-road" href="index.html"' + (' aria-current="page"' if lid is None else '') + '>AI roadmap</a>',
           '<a class="wb-road" href="workshop.html"' + (' aria-current="page"' if lid == 'WORKSHOP' else '') + '>Agent workshop</a>',
           '<a class="wb-road" href="agent-builder-playbook.html"' + (' aria-current="page"' if lid == 'PLAYBOOK' else '') + '>Agent builder playbook</a>']
    for name, _, ids in phases:
        here = lid in ids
        out.append(f'<details class="wb-g"{" open" if here else ""}><summary>{html.escape(name.replace(" · ", ": "))}</summary><ul>')
        for x in ids:
            L = lessons[x]
            cur = ' aria-current="page"' if x == lid else ''
            out.append(f'<li><a href="{L["slug"]}.html"{cur}><span class="t">{html.escape(L["title"])}</span><span class="n">{x}</span></a></li>')
        out.append('</ul></details>')
    out.append('</nav></details>')
    out.append(subject_list(sum(1 for L in lessons.values() if L['ready'])))
    out.append('</aside>')
    out.append('<!-- shell:end -->')
    return '\n'.join(out)


def walkthrough_script(L):
    """Kit.story over the lesson's flow, drawn as a request-path diagram (Kit.net) from diagrams.py.

    Each flow item is one step: the flow gives the title and text, the diagram spec says which
    dots travel and which tiles light up. Falls back to an error if a lesson has no diagram."""
    flow = L.get('flow') or []
    spec = DIAGRAMS.get(L['id'])
    if spec is None:
        raise SystemExit(f"{L['id']}: no walkthrough diagram in tools/ai_lessons/diagrams.py")
    if len(spec['steps']) != len(flow):
        raise SystemExit(f"{L['id']}: diagram has {len(spec['steps'])} steps, flow has {len(flow)}")
    nodes = {k: dict(x=v[0], y=v[1], icon=v[2], label=v[3], sub=v[4], kind=v[5]) for k, v in spec['nodes'].items()}
    links = []
    for a_, b_, label, via, kind in spec['links']:
        if a_ not in nodes or b_ not in nodes:
            raise SystemExit(f"{L['id']}: link {a_}-{b_} names a missing node")
        link = dict(a=a_, b=b_, label=label, via=via, kind=kind)
        if label and via:   # bent link: put the label on its longest segment, not the first one
            pts = [[nodes[a_]['x'], nodes[a_]['y']], *via, [nodes[b_]['x'], nodes[b_]['y']]]
            seg = max(zip(pts, pts[1:]), key=lambda q: abs(q[0][0] - q[1][0]) + abs(q[0][1] - q[1][1]))
            link['at'] = [(seg[0][0] + seg[1][0]) / 2, (seg[0][1] + seg[1][1]) / 2 - 8]
        links.append(link)
    pairs = {frozenset((l['a'], l['b'])) for l in links}
    steps = []
    for i, ((title, text), st) in enumerate(zip(flow, spec['steps'])):
        for route in st.get('send', []):
            for u, v in zip(route, route[1:]):
                if frozenset((u, v)) not in pairs:
                    raise SystemExit(f"{L['id']} step {i + 1}: no link {u}-{v}")
        for key in ('on', 'ok', 'down', 'focus'):
            for nid in st.get(key, []):
                if nid not in nodes:
                    raise SystemExit(f"{L['id']} step {i + 1}: unknown node {nid}")
        steps.append(dict(title=re.sub(r'^\d+\.\s*', '', title), text=text,
                          send=st.get('send', []), label=st.get('label', ''), tone=st.get('tone', 'orange'),
                          on=st.get('on', []), ok=st.get('ok', []), down=st.get('down', []),
                          hot=[list(h) for h in st.get('hot', [])], badge=st.get('badge', {}),
                          focus=st.get('focus')))
    data = json.dumps({'nodes': nodes, 'links': links, 'steps': steps}, ensure_ascii=False)
    return f"""  /* ===== Walkthrough: request-path diagram (spec in tools/ai_lessons/diagrams.py) ===== */
  (function () {{
    const D = {data};
    const svg = Kit.$('storySvg');
    const net = Kit.net(svg, {{ nodes: D.nodes, links: D.links }});
    function paint(s) {{
      net.reset();
      if (s.focus) net.focus(s.focus);
      s.on.forEach(id => net.state(id, 'on'));
      s.ok.forEach(id => net.state(id, 'ok'));
      s.down.forEach(id => net.state(id, 'down'));
      s.hot.forEach(h => net.link(h[0], h[1], 'hot'));
      for (const id in s.badge) net.badge(id, s.badge[id]);
      const ids = s.on.concat(s.ok);                       /* narrow screens scroll sideways: keep the lit tiles in view */
      const box = svg.parentElement;
      if (ids.length && box.scrollWidth > box.clientWidth + 4) {{
        const k = svg.clientWidth / svg.viewBox.baseVal.width;
        const x = ids.reduce((t, id) => t + D.nodes[id].x, 0) / ids.length * k;
        box.scrollTo({{ left: Math.max(0, x - box.clientWidth / 2), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }});
      }}
    }}
    Kit.story({{
      root: Kit.$('story'),
      show(i) {{ paint(D.steps[i]); }},
      steps: D.steps.map(s => ({{
        title: s.title, text: s.text,
        play: s.send.length ? async run => {{
          net.reset();
          if (s.focus) net.focus(s.focus);
          for (const r of s.send) await net.send(r, {{ run, label: s.label, tone: s.tone }});
        }} : undefined
      }}))
    }});
  }})();
"""



def lab_spec(L):
    """The lesson's experiment from labs.py, or for a capstone a checklist made from its done-when list."""
    lid = L['id']
    if lid in LABS:
        return LABS[lid]
    if lid in CHECKLISTS:
        items = L.get('done') or []
        return dict(
            title=CHECKLISTS[lid], persist=True,
            intro='Tick each milestone as you finish it. Your ticks stay in this browser.',
            controls=[dict(id=f'm{i}', type='check', label=item, value=False) for i, item in enumerate(items)],
            js=('const items = ' + json.dumps(items, ensure_ascii=False) + ';\n'
                "const done = items.filter((_, i) => v['m' + i]).length, next = items.findIndex((_, i) => !v['m' + i]);\n"
                "return { head: done + ' of ' + items.length + ' milestones done', tone: done === items.length ? 'ok' : '',\n"
                "  bars: [['Progress', done / items.length, Math.round(done / items.length * 100) + '%', done === items.length ? 'ok' : '']],\n"
                "  checks: next < 0 ? [['ok', 'All done: rehearse the demo end to end, then write the README.']] : [['info', 'Next: ' + items[next]]] };"),
            hint='Done means the check in the build steps passes, not that the code exists.')
    return None


def render_lab(L):
    """Markup and script for one lab (see tools/ai_lessons/labs.py for the spec)."""
    spec = lab_spec(L)
    if spec is None:
        return '', ''
    ctl = []
    for c in spec['controls']:
        cid = 'lab-' + c['id']
        if c['type'] == 'range':
            ctl.append(f'<div class="lab-ctl"><label for="{cid}"><span>{inline(c["label"])}</span><output id="{cid}-o" for="{cid}"></output></label>'
                       f'<input class="lab-range" type="range" id="{cid}" min="{c["min"]}" max="{c["max"]}" step="{c["step"]}" value="{c["value"]}"></div>')
        elif c['type'] == 'check':
            ctl.append(f'<label class="lab-check"><input type="checkbox" id="{cid}"{" checked" if c.get("value") else ""}><span>{inline(c["label"])}</span></label>')
        elif c['type'] == 'seg':
            btns = ''.join(f'<button class="btn" type="button" data-v="{html.escape(val, quote=True)}" aria-pressed="{"true" if val == c["value"] else "false"}">{inline(txt)}</button>'
                           for val, txt in c['options'])
            ctl.append(f'<div class="lab-ctl"><span class="lab-lab" id="{cid}-l">{inline(c["label"])}</span>'
                       f'<div class="controls lab-seg" role="group" aria-labelledby="{cid}-l" data-seg="{c["id"]}">{btns}</div></div>')
        else:
            raise SystemExit(f"{L['id']}: unknown control type {c['type']}")
    body = f"""  <section class="lab" id="lab" aria-labelledby="labH">
    <h2 class="stage-title" id="labH">1. {inline(spec['title'])}</h2>
    <div class="stage-kind">{inline(spec['intro'])}</div>
    <div class="lab-grid">
      <div class="lab-in">{''.join(ctl)}</div>
      <div class="lab-out" aria-live="polite"><p class="lab-head" id="labHead"></p><dl class="lab-rows" id="labRows"></dl><ul class="lab-bars" id="labBars"></ul><ul class="checks lab-checks" id="labChecks"></ul></div>
    </div>
    <p class="hint">{inline(spec['hint'])}</p>
  </section>
"""
    meta = json.dumps({'controls': [{'id': c['id'], 'type': c['type'], 'step': c.get('step', 1), 'unit': c.get('unit', '')} for c in spec['controls']],
                       'key': ('ai-lab-' + L['id']) if spec.get('persist') else ''}, ensure_ascii=False)
    script = f"""  /* ===== Try it: lab (spec in tools/ai_lessons/labs.py) ===== */
  (function () {{
    const S = {meta};
    const n = (x, d = 0) => Number(x).toLocaleString('en-US', {{ minimumFractionDigits: d, maximumFractionDigits: d }});
    const usd = (x, d = 2) => '$' + n(x, d);
    const esc = s => String(s).replace(/[&<>]/g, ch => ({{ '&': '&amp;', '<': '&lt;', '>': '&gt;' }})[ch]);
    function compute(v) {{{spec['js']}
    }}
    const root = Kit.$('lab'), dec = st => (String(st).split('.')[1] || '').length;
    const store = {{ get() {{ try {{ return JSON.parse(localStorage.getItem(S.key) || 'null'); }} catch (e) {{ return null; }} }},
                    set(v) {{ try {{ localStorage.setItem(S.key, JSON.stringify(v)); }} catch (e) {{ /* storage blocked */ }} }} }};
    function read() {{
      const v = {{}};
      S.controls.forEach(c => {{
        const el = Kit.$('lab-' + c.id);
        if (c.type === 'range') {{ v[c.id] = +el.value; Kit.$('lab-' + c.id + '-o').textContent = n(+el.value, dec(c.step)) + c.unit; }}
        else if (c.type === 'check') v[c.id] = el.checked;
        else v[c.id] = root.querySelector('[data-seg="' + c.id + '"] [aria-pressed="true"]').dataset.v;
      }});
      return v;
    }}
    function draw() {{
      const v = read(), r = compute(v) || {{}};
      const head = Kit.$('labHead'); head.textContent = r.head || ''; head.className = 'lab-head ' + (r.tone || '');
      Kit.$('labRows').innerHTML = (r.rows || []).map(([k, x]) => '<dt>' + esc(k) + '</dt><dd>' + esc(x) + '</dd>').join('');
      Kit.$('labBars').innerHTML = (r.bars || []).map(([k, f, t, tone]) =>
        '<li class="lab-bar ' + (tone || '') + '"><span class="w">' + esc(k) + '</span><span class="x">' + esc(t) + '</span><span class="track"><i style="--p:' + Math.max(0, Math.min(1, f || 0)).toFixed(3) + '"></i></span></li>').join('');
      Kit.$('labChecks').innerHTML = (r.checks || []).map(([tone, t]) => '<li class="' + tone + '">' + esc(t) + '</li>').join('');
      if (S.key) store.set(v);
    }}
    if (S.key) {{
      const saved = store.get();
      if (saved) S.controls.forEach(c => {{ if (c.type === 'check' && c.id in saved) Kit.$('lab-' + c.id).checked = !!saved[c.id]; }});
    }}
    root.querySelectorAll('.lab-range').forEach(el => el.addEventListener('input', draw));
    root.querySelectorAll('.lab-check input').forEach(el => el.addEventListener('change', draw));
    root.querySelectorAll('.lab-seg').forEach(g => g.addEventListener('click', e => {{
      const b = e.target.closest('button'); if (!b) return;
      g.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      draw();
    }}));
    draw();
  }})();
"""
    return body, script



def practise_box(lid):
    """A link to the workshop problems that practise this lesson."""
    ps = [p for p in PROBLEMS if lid in p['lessons']]
    if not ps:
        return ''
    items = ''.join(f'<li><a href="workshop.html#{p["id"].lower()}"><b>{p["id"]}</b> {inline(p["title"])}</a></li>' for p in ps)
    return f"""  <section aria-labelledby="practiseH">
    <h2 id="practiseH">Practise without help</h2>
    <div class="card ws-pointer"><p>Solve it on your own: a brief, acceptance tests that run offline, hints you open one at a time, and a reference solution.</p><ul class="ai-list">{items}</ul></div>
  </section>
"""


WS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ai_lessons', 'workshop')


def ws_file(folder, name):
    with open(os.path.join(WS_DIR, folder, name), encoding='utf-8') as f:
        return f.read().rstrip('\n')


def ws_folder(pid):
    return 'w' + pid[1:].zfill(2)


def copy_workshop_files():
    """Copy the scripted model and every test file into ai/workshop/ for download."""
    import shutil
    out = os.path.join(AI, 'workshop')
    os.makedirs(os.path.join(out, 'kit'), exist_ok=True)
    shutil.copy(os.path.join(WS_DIR, 'kit', 'scripted.py'), os.path.join(out, 'kit', 'scripted.py'))
    written = [os.path.join(out, 'kit', 'scripted.py')]
    for p in PROBLEMS:
        d = os.path.join(out, ws_folder(p['id']))
        os.makedirs(d, exist_ok=True)
        shutil.copy(os.path.join(WS_DIR, ws_folder(p['id']), p['tests']), os.path.join(d, p['tests']))
        written.append(os.path.join(d, p['tests']))
    return written


def render_workshop(lessons, phases):
    order = {lid: i for i, lid in enumerate(x for _, _, ids in phases for x in ids)}
    probs = sorted(PROBLEMS, key=lambda p: min(order[l] for l in p['lessons']))
    idx = ''.join(
        f'<a class="ws-card" href="#{p["id"].lower()}"><span class="ws-id">{p["id"]}</span>'
        f'<span class="ws-t">{inline(p["title"])}</span>'
        f'<span class="ws-meta">{", ".join(p["lessons"])}, level {p["level"]}</span></a>' for p in probs)
    secs = []
    for p in probs:
        folder = ws_folder(p['id'])
        links = ', '.join(f'<a href="{lessons[l]["slug"]}.html">{l} {html.escape(lessons[l]["title"])}</a>' for l in p['lessons'])
        reqs = ''.join(f'<li>{inline(r)}</li>' for r in p['requirements'])
        hints = ''.join(f'<details class="ws-hint"><summary>Hint {i}</summary><p>{inline(h)}</p></details>' for i, h in enumerate(p['hints'], 1))
        stretch = ''.join(f'<li>{inline(x)}</li>' for x in p['stretch'])
        secs.append(f"""  <section class="ws-prob" id="{p['id'].lower()}" aria-labelledby="{p['id'].lower()}H">
    <h2 class="stage-title" id="{p['id'].lower()}H">{p['id']}: {inline(p['title'])}</h2>
    <div class="stage-kind">Practises {links}. Level {p['level']} of 3.</div>
    <p class="ws-brief">{inline(p['brief'])}</p>
    <div class="card"><h3>Requirements</h3><ul class="ai-list">{reqs}</ul>
      <p class="ws-files">Tests: <a href="workshop/{folder}/{p['tests']}" download><code>{p['tests']}</code></a>. Environment: <code>{html.escape(ENVS[p['env']])}</code>. Write <code>{p['solution']}</code> next to the test file, then run <code>python -m pytest</code>.</p></div>
    <details class="ws-tests"><summary>Read the acceptance tests</summary>{panel(ws_file(folder, p['tests']), f'Create `{p["tests"]}`.')}</details>
    <div class="ws-hints">{hints}</div>
    <details class="ws-sol"><summary>Reference solution (try first)</summary>{panel(ws_file(folder, p['solution']), f'Create `{p["solution"]}`.')}</details>
    <div class="ws-stretch"><h3>Stretch</h3><ul class="ai-list">{stretch}</ul></div>
  </section>
""")
    kit = panel('mkdir w02 && cd w02\npython -m venv .venv && source .venv/bin/activate\npip install langchain langgraph pytest\n# put scripted.py and the test file here, write your solution, then:\npython -m pytest', 'Set up one problem folder in a terminal.')
    n = len(probs)
    return f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="icon" href="../assets/img/logo.svg?v=1" type="image/svg+xml">
<title>Agent workshop</title>
<meta name="description" content="{n} agent-building problems with offline acceptance tests, staged hints and reference solutions, one or more per phase of the Agentic AI roadmap.">
<link rel="stylesheet" href="../assets/css/theme.css?v=20261122">
<link rel="stylesheet" href="../assets/css/base.css?v=20261122">
<link rel="stylesheet" href="../assets/css/explainer.css?v=20261122">
<script src="../assets/js/theme.js?v=20261122"></script>
<script src="../assets/js/explainer-kit.js?v=20261122"></script>
<style>
{CODE_CSS}  .ai-list {{ margin: 0; padding-left: var(--space-md); display: grid; gap: var(--space-3xs); }}
  .ws-grid {{ display: grid; gap: var(--space-xs); grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); margin-top: var(--space-sm); }}
  .ws-card {{ display: grid; gap: var(--space-3xs); padding: var(--space-sm); background: var(--panel); color: var(--fg); text-decoration: none; min-width: 0; border-top: 3px solid var(--line); }}
  .ws-card:hover {{ border-top-color: var(--accent-text); }}
  .ws-card:focus-visible {{ outline: 2px solid var(--color-focus, var(--accent-text)); outline-offset: 2px; }}
  .ws-id {{ font-family: var(--mono); font-size: 13px; color: var(--accent-text); }}
  .ws-t {{ font-weight: 600; line-height: 1.35; }}
  .ws-meta {{ font-size: 13px; color: var(--muted); }}
  .ws-prob {{ display: grid; gap: var(--space-sm); min-width: 0; }}
  .ws-prob h3 {{ margin: 0 0 var(--space-2xs); font-size: 16px; }}
  .ws-brief {{ margin: 0; font-size: 17px; }}
  .ws-files {{ margin: var(--space-sm) 0 0; font-size: 14px; color: var(--fg-soft); overflow-wrap: anywhere; }}
  .ws-prob details > summary {{ cursor: pointer; font-weight: 600; min-height: 36px; display: flex; align-items: center; }}
  .ws-prob details > summary:focus-visible {{ outline: 2px solid var(--color-focus, var(--accent-text)); outline-offset: 2px; }}
  .ws-hints {{ display: grid; gap: var(--space-2xs); }}
  .ws-hint {{ background: var(--panel); padding: 0 var(--space-sm); }}
  .ws-hint p {{ margin: 0 0 var(--space-sm); }}
  .ws-sol > summary {{ color: var(--bad-text); }}
  .ws-tests[open] > summary, .ws-sol[open] > summary {{ margin-bottom: var(--space-xs); }}
  .ws-pointer p {{ margin: 0 0 var(--space-xs); }}
  .ws-prob code, .ws-prob .mono, .ws-files code {{ overflow-wrap: anywhere; }}
</style>
</head>
<body class="wb">
{sidebar('WORKSHOP', lessons, phases)}

<div class="wrap explainer">
  <div class="topbar">
    <a class="wordmark" href="../index.html" aria-label="See How It Works, home"><span>See How</span><span>It Works</span></a>
    <a class="back" href="index.html">Back to AI roadmap</a>
    <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch theme"></button>
  </div>

  <header>
    <p class="crumbs">Agentic AI / Practice</p>
    <h1>Agent workshop</h1>
    <ul class="lede">
      <li><b>{n} problems</b>, from a self-correcting classifier to an agent on Amazon Bedrock, in the order of the roadmap.</li>
      <li>Each one gives you a brief and <b>acceptance tests</b>, not steps. You are done when the tests pass.</li>
      <li>The tests run <b>offline</b>: a scripted model plays back fixed replies, so they are free, fast and repeatable. Then try your solution with a real model.</li>
      <li>Hints open one at a time. The reference solution passes the same tests; open it last.</li>
    </ul>
  </header>

  <section aria-labelledby="howH">
    <h2 class="stage-title" id="howH">How to work a problem</h2>
    <div class="stage-kind">Download <a href="workshop/kit/scripted.py" download><code>scripted.py</code></a> once; copy it into each problem folder.</div>
    <div class="card">
      <ul class="ai-list">
        <li>Make a folder per problem with its own virtual environment, and put <code>scripted.py</code> and the problem’s test file in it.</li>
        <li>Read the tests: they are the precise specification. Write the solution file they import until <code>python -m pytest</code> passes.</li>
        <li><code>ScriptedModel(replies=[...])</code> stands in for a chat model: each call returns the next reply, text or a tool call made with <code>tool_call(name, **args)</code>. It records every call in <code>model.seen</code>.</li>
        <li>When the tests pass, replace it with <code>init_chat_model("provider:model")</code> and try real questions. Real models will surprise you; add a test for each surprise.</li>
      </ul>
    </div>
    {kit}
    <div class="ws-grid">{idx}</div>
  </section>

{''.join(secs)}
  <footer>Every reference solution was run against its tests: Python 3.13, langchain 1.5, langgraph 1.2, mcp 2.3 (W10), boto3 1.44 (W13), pytest. The scripted model is in <code>workshop/kit/scripted.py</code>.</footer>
</div>

<script>
  document.querySelectorAll('[data-copy]').forEach(btn => {{
    btn.addEventListener('click', async () => {{
      const code = btn.closest('.ai-code').querySelector('pre');
      try {{ await navigator.clipboard.writeText(code.innerText); }} catch (e) {{ return; }}
      const label = btn.querySelector('span'); btn.classList.add('is-done'); label.textContent = 'Copied';
      setTimeout(() => {{ btn.classList.remove('is-done'); label.textContent = 'Copy'; }}, 1600);
    }});
  }});
</script>
</body>
</html>
"""

def render_reference(concepts):
    """The lesson's ideas, after the cheat-sheet: one card per idea, with paragraphs, lists and columns."""
    if not concepts:
        return ''
    cards = []
    for head, blocks in concepts:
        parts = []
        for kind, content in blocks:
            if kind == 'p':
                parts.append(f'<p>{inline(content)}</p>')
            elif kind == 'ul':
                parts.append(ul(content))
            elif kind == 'cols':
                cols = ''.join(f'<div class="ai-col"><h4>{inline(h)}</h4>{ul(items)}</div>' for h, items in content)
                parts.append(f'<div class="ai-cols">{cols}</div>')
        cards.append(f'      <div class="card ai-ref"><h3>{inline(head)}</h3>{"".join(parts)}</div>\n')
    return ('  <section aria-labelledby="refH">\n    <h2 id="refH">Reference</h2>\n'
            '    <div class="ai-refs">\n' + ''.join(cards) + '    </div>\n  </section>\n')


def render_lesson(L, lessons, phases):
    lid, title = L['id'], L['title']
    body_frag = fragment(lid, 'body.html')
    script_frag = fragment(lid, 'script.js')
    style_frag = fragment(lid, 'style.css')
    lab_body, lab_script = ('', '') if body_frag else render_lab(L)
    steps = []
    for s in L['steps']:
        block = ''
        if s.get('code'):
            block = panel(s['code'], s.get('do', ''))
        expect = f'<p class="note"><b>You should see.</b> {inline(s["expect"])}</p>' if s.get('expect') else ''
        checks = ('<ul class="ai-list">' + ''.join(f'<li>{inline(c)}</li>' for c in s.get('checks', [])) + '</ul>') if s.get('checks') else ''
        steps.append(f"""      <article class="card ai-step">
        <h3>{inline(s['title'])}</h3>
        <p class="do">{inline(s['do'])}</p>
        {block}
        {expect}
        {checks}
      </article>
""")
    cheat = ''.join(f'      <li><span class="if">{inline(a)}</span><span class="arrow">→</span><span class="then">{inline(b)}</span></li>\n' for a, b in L['cheat'])
    quiz = ''.join(f'      <details><summary>{inline(q)}<span class="go">Show answer</span></summary>\n        <div class="ans"><p><b>Answer.</b> {inline(a)}</p></div></details>\n' for q, a in L['quiz'])
    walk = walkthrough_script(L) if L.get('flow') else ''
    reference = render_reference(L.get('concepts'))
    return f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="icon" href="../assets/img/logo.svg?v=1" type="image/svg+xml">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(L['summary'], quote=True)}">
<link rel="stylesheet" href="../assets/css/theme.css?v=20261122">
<link rel="stylesheet" href="../assets/css/base.css?v=20261122">
<link rel="stylesheet" href="../assets/css/explainer.css?v=20261122">
<script src="../assets/js/theme.js?v=20261122"></script>
<script src="../assets/js/explainer-kit.js?v=20261122"></script>
<style>
{CODE_CSS}  .ai-step {{ display: grid; gap: var(--space-sm); min-width: 0; }}
  .ai-step h3, .ai-step .do {{ margin: 0; }}
  .ai-list {{ margin: 0; padding-left: var(--space-md); display: grid; gap: var(--space-3xs); }}
  .ai-list .mono, .ai-step .do .mono, .note .mono {{ overflow-wrap: anywhere; }}
  .ai-guide {{ display: grid; gap: var(--space-md); min-width: 0; }}
  .ai-refs {{ display: grid; gap: var(--space-sm); min-width: 0; }}
  .ai-cols {{ display: grid; gap: var(--space-sm); min-width: 0; grid-template-columns: minmax(0, 1fr); }}
  @media (min-width: 760px) {{ .ai-cols {{ grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); }} }}
  .ai-col {{ min-width: 0; padding-top: var(--space-xs); border-top: 2px solid var(--line); }}
  .ai-col h4 {{ margin: 0 0 var(--space-2xs); }}
{style_frag}
</style>
</head>
<body class="wb">
{sidebar(lid, lessons, phases)}

<div class="wrap explainer">
  <div class="topbar">
    <a class="wordmark" href="../index.html" aria-label="See How It Works, home"><span>See How</span><span>It Works</span></a>
    <a class="back" href="index.html">Back to AI roadmap</a>
    <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch theme"></button>
  </div>

  <header>
    <p class="crumbs">{inline(L['crumb'])}</p>
    <h1>{inline(title)}</h1>
    {ul(L['lede'], 'lede')}
  </header>

  <section aria-labelledby="storyH">
    <h2 class="stage-title" id="storyH">Walkthrough: {inline(L.get('flow_title', 'the idea in steps'))}</h2>
    <div class="stage-kind">Use Next ▶ to go one step at a time, or Play all</div>
    <div class="story" id="story">
      <div class="scroll ai-story-scroll"><svg class="diagram nf-canvas ai-story-svg" id="storySvg" viewBox="0 0 {DIAGRAMS[L['id']].get('vb', [760, 370])[0]} {DIAGRAMS[L['id']].get('vb', [760, 370])[1]}" role="img" aria-label="{html.escape(L.get('flow_title', 'The flow'), quote=True)}"></svg></div>
    </div>
  </section>

  <h2 class="part-title">Try it yourself</h2>
  <p class="sub">Experiment first, then build the piece yourself, step by step.</p>
{body_frag}{lab_body}
  <section aria-labelledby="buildH">
    <h2 class="stage-title" id="buildH">Build it</h2>
    <div class="stage-kind">{inline(L['build_intro'])}</div>
    <div class="ai-guide">
{''.join(steps)}    </div>
  </section>

  <section aria-labelledby="doneH">
    <h2 id="doneH">Done when</h2>
    <div class="card">{ul(L['done'], 'ai-list')}</div>
  </section>

{practise_box(lid)}
  <section aria-labelledby="cheatH">
    <h2 id="cheatH">Cheat-sheet</h2>
    <ul class="cheat">
{cheat}    </ul>
  </section>

{reference}
  <section aria-labelledby="quizH">
    <h2 id="quizH">Check yourself</h2>
    <p class="sub">Answer before you open each card.</p>
    <div class="quiz">
{quiz}    </div>
  </section>

  <footer>{inline(L['sources'])}</footer>
</div>

<script>
{walk}{script_frag}{lab_script}
  document.querySelectorAll('[data-copy]').forEach(btn => {{
    btn.addEventListener('click', async () => {{
      const code = btn.closest('.ai-code').querySelector('pre');
      const label = btn.querySelector('span');
      try {{ await navigator.clipboard.writeText(code.textContent); label.textContent = 'Copied'; btn.classList.add('is-done'); }}
      catch (e) {{ label.textContent = 'Select and copy'; }}
      setTimeout(() => {{ label.textContent = 'Copy'; btn.classList.remove('is-done'); }}, 1600);
    }});
  }});
</script>
</body>
</html>
"""


def render_phases(phases, lessons):
    out = []
    for name, blurb, ids in phases:
        rows = []
        for lid in ids:
            L = lessons[lid]
            t = f'<a href="{L["slug"]}.html">{inline(L["title"])}</a><small>{inline(L["short"])}</small>'
            if L['ready']:
                rows.append(f'        <li><span class="id">{lid}</span><span class="t">{t}</span><span class="st">Ready</span></li>')
            else:
                rows.append(f'        <li><span class="id">{lid}</span><span class="t soon">{inline(L["title"])}<small>{inline(L["short"])}</small></span><span class="st soon">Planned</span></li>')
        out.append(f"""    <article class="card ai-phase">
      <h3>{inline(name)}</h3>
      <p class="sub">{inline(blurb)}</p>
      <ol class="ai-list">
{chr(10).join(rows)}
      </ol>
    </article>
""")
    return START + '\n' + ''.join(out) + '  ' + END


def render_index(phases, lessons):
    """The AI roadmap, in the same hub format as the other subjects' roadmaps."""
    all_ids = [x for _, _, ids in phases for x in ids]
    ready = [x for x in all_ids if lessons[x]['ready']]
    pct = round(len(ready) * 100 / len(all_ids)) if all_ids else 0
    nxt = next((x for x in all_ids if not lessons[x]['ready']), None)
    n_steps = sum(len(lessons[x].get('steps') or []) for x in ready)
    # progress and the "built only" filter matter only while some lessons are still to come
    meter = seg = ''
    if nxt:
        meter = (f'      <div class="meter">\n        <div class="row"><span>Lessons built</span><span>{len(ready)} of {len(all_ids)}</span></div>\n'
                 f'        <div class="track"><i style="width:{pct}%"></i></div>\n      </div>\n')
        seg = ('    <div class="seg" role="group" aria-label="Filter">\n'
               '      <button type="button" data-f="all" aria-pressed="true">All lessons</button>\n'
               '      <button type="button" data-f="live" aria-pressed="false">Built only</button>\n    </div>\n')
    parts = []
    n = 0
    for i, (name, blurb, ids) in enumerate(phases, 1):
        cards = []
        for lid in ids:
            n += 1
            L = lessons[lid]
            if L['ready']:
                cards.append(f'<a class="day-card live" href="{L["slug"]}.html"><span class="day">{lid}</span><span class="topic">{inline(L["title"])}</span><span class="adds">{inline(L["short"])}</span><span class="status">Open explainer</span></a>')
            else:
                cards.append(f'<div class="day-card"><span class="day">{lid}</span><span class="topic">{inline(L["title"])}</span><span class="adds">{inline(L["short"])}</span><span class="status">Coming soon</span></div>')
        parts.append(f'<section class="phase" id="p{i}"><div class="phase-head"><span class="num">Phase {i}</span><h2>{inline(name.split(" · ", 1)[-1])}</h2></div><div class="week"><div class="day-grid">' + ''.join(cards) + '</div></div></section>')
    return f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="icon" href="../assets/img/logo.svg?v=1" type="image/svg+xml">
<title>Agentic AI</title>
<meta name="description" content="Agentic AI roadmap: LLM basics, LangChain agents, RAG, LangGraph, MCP, evals, production and AWS. {len(all_ids)} lessons, each an interactive explainer with a walkthrough and something to build.">
<link rel="stylesheet" href="../assets/css/theme.css?v=20261122">
<link rel="stylesheet" href="../assets/css/base.css?v=20261122">
<link rel="stylesheet" href="../assets/css/hub.css?v=20261129">
<script src="../assets/js/theme.js?v=20261122"></script>
<style>.day-card .adds{{font-size:12.5px;color:var(--muted);line-height:1.4;margin:var(--space-3xs) 0 var(--space-2xs)}}</style>
</head>
<body class="wb">
{sidebar(None, lessons, phases)}

<div class="wrap">
  <div class="topbar">
    <a class="wordmark" href="../index.html" aria-label="See How It Works, home"><span>See How</span><span>It Works</span></a>
    <a class="back" href="../index.html">All subjects</a>
    <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch theme"></button>
  </div>

  <header class="hero">
    <div>
      <p class="crumbs">Agentic AI / Python first / LangChain and LangGraph</p>
      <h1>Agentic AI</h1>
      <p class="lede">{len(all_ids)} lessons, in build order: how a model reads a token, then agents with LangChain, RAG, LangGraph, MCP, evals, and agents deployed on AWS. Each lesson is an interactive explainer with a walkthrough, something to try, and something to build.</p>
    </div>
    <div class="stats">
      <div class="stat"><b>{len(all_ids)}</b><span>Lessons</span></div>
      <div class="stat"><b>{len(phases)}</b><span>Phases</span></div>
      <div class="stat"><b>{n_steps}</b><span>Build steps, each with a check</span></div>
{meter}    </div>
  </header>

  <div class="toolbar" id="toolbar">
    <input class="search" id="q" type="search" placeholder="Search lessons, e.g. RAG, LangGraph, MCP" aria-label="Search lessons">
{seg}  </div>

  <main id="parts">
{''.join(parts)}
  </main>

  <section class="howto" aria-label="How to use">
    <div class="box"><h4>One lesson, one format</h4><p>Every lesson opens with a walkthrough, then a try-it section, a build with a check after each step, a done-when list, a cheat-sheet and a quiz.</p></div>
    <div class="box"><h4>Build in order</h4><p>Each phase uses ideas from the one before, so go in order. The build steps mostly run offline; the few that need a model key say so.</p></div>
    <div class="box"><h4>Design before you build</h4><p>The <a href="agent-builder-playbook.html">Agent builder playbook</a> takes a vague problem to an enterprise-ready agent in 12 steps, with a DESIGN.md worksheet and practice drills.</p></div>
    <div class="box"><h4>Then build without help</h4><p>The <a href="workshop.html">Agent workshop</a> has {len(PROBLEMS)} problems with acceptance tests that run offline, staged hints and reference solutions.</p></div>
  </section>

  <!-- Generated from tools/ai_lessons by tools/build_ai.py: edit the lesson files, not this page. -->
  <footer>Each lesson’s footer says what was run and with which versions. The newer steps were run with LangChain 1.5, LangGraph 1.2, the MCP Python SDK 2.3 and boto3 1.44, using a scripted model where a step needs a key; the .NET steps were written against the official documentation.</footer>
</div>
<script>
const $ = id => document.getElementById(id);
let filter = 'all', query = '';
function apply() {{
  const q = query.trim().toLowerCase();
  document.querySelectorAll('.phase').forEach(sec => {{
    let shown = 0;
    sec.querySelectorAll('.day-card').forEach(card => {{
      const text = card.textContent.toLowerCase();
      const ok = (filter === 'all' || card.classList.contains('live')) && (!q || text.includes(q));
      card.hidden = !ok;
      if (ok) shown++;
    }});
    sec.hidden = shown === 0;
  }});
}}
$('q').addEventListener('input', e => {{ query = e.target.value; apply(); }});
document.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => {{
  filter = b.dataset.f;
  document.querySelectorAll('.seg button').forEach(x => x.setAttribute('aria-pressed', x === b));
  apply();
}}));
</script>
</body>
</html>
"""


def load_lessons():
    from ai_lessons import roadmap
    lessons = {}
    for lid in roadmap.ORDER:
        title, short, slug = roadmap.TITLES[lid]
        L = {'id': lid, 'title': title, 'short': short, 'slug': slug, 'ready': False}
        try:
            mod = importlib.import_module('ai_lessons.ai' + lid[2:].zfill(2))
        except ModuleNotFoundError:
            mod = None
        if mod is not None:
            L.update(mod.LESSON)
            L['ready'] = True
        lessons[lid] = L
    return lessons, roadmap.PHASES


def main():
    lessons, phases = load_lessons()
    written = []
    for lid, L in lessons.items():
        if not L['ready']:
            continue
        path = os.path.join(AI, L['slug'] + '.html')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(render_lesson(L, lessons, phases))
        written.append(path)
    ws = os.path.join(AI, 'workshop.html')
    with open(ws, 'w', encoding='utf-8') as f:
        f.write(render_workshop(lessons, phases))
    written.append(ws)
    written += copy_workshop_files()
    # The playbook page is hand-built; only its sidebar is refreshed here.
    pb = os.path.join(AI, 'agent-builder-playbook.html')
    if os.path.exists(pb):
        src = open(pb, encoding='utf-8').read()
        src = re.sub(r'<!-- shell:start -->.*?<!-- shell:end -->', lambda m: sidebar('PLAYBOOK', lessons, phases), src, count=1, flags=re.S)
        with open(pb, 'w', encoding='utf-8') as f:
            f.write(src)
        written.append(pb)
    idx = os.path.join(AI, 'index.html')
    with open(idx, 'w', encoding='utf-8') as f:
        f.write(render_index(phases, lessons))
    written.append(idx)
    for p in written:
        print('wrote', os.path.relpath(p, ROOT))


if __name__ == '__main__':
    main()
