  /* ===== Message builder ===== */
  (function () {
    const $ = id => document.getElementById(id);
    const SYS = 'You triage support tickets. Reply only with the requested fields.';
    const SHOTS = [
      ['user', 'Refund request for a duplicate payment.'], ['assistant', '{"category": "billing", "urgency": 3, "summary": "Duplicate charge", "needs_human": true}'],
      ['user', 'The export button shows a blank file.'], ['assistant', '{"category": "bug", "urgency": 2, "summary": "Export gives empty file", "needs_human": false}']
    ];
    const TICKET = 'I was charged twice this month and nothing works in the app.';
    function draw() {
      const msgs = [];
      if ($('useSys').checked) msgs.push(['system', SYS]);
      if ($('useShots').checked) msgs.push(...SHOTS);
      if ($('useUser').checked) msgs.push(['user', TICKET]);
      if (!msgs.length) { $('msgOut').innerHTML = '<p class="hint">No messages. Tick at least one part.</p>'; return; }
      $('msgOut').innerHTML = msgs.map(([r, t]) => `<div class="ai-msg"><b>${r}</b><pre class="ai-code">${t.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</pre></div>`).join('') +
        `<p class="ai-readout">${msgs.length} messages. ${$('useSys').checked ? '' : 'No rules: the reply shape is a guess. '}${$('useShots').checked ? '' : 'No examples: the labels are a guess. '}</p>`;
    }
    ['useSys', 'useShots', 'useUser'].forEach(id => $(id).addEventListener('change', draw));
    draw();
  })();

  /* ===== JSON checker ===== */
  (function () {
    const $ = id => document.getElementById(id);
    const SAMPLES = {
      good: '{"category": "billing", "urgency": 4, "summary": "Customer charged twice this month", "needs_human": true}',
      fence: '```json\n{"category": "billing", "urgency": 4, "summary": "Customer charged twice", "needs_human": true}\n```',
      string: '{"category": "bug", "urgency": "4", "summary": "App does not load", "needs_human": false}',
      enum: '{"category": "refund", "urgency": 2, "summary": "Wants money back", "needs_human": true}',
      missing: '{"category": "feature", "urgency": 1, "summary": "Dark mode request"}'
    };
    const CATS = ['billing', 'bug', 'feature'];
    const NEED = ['category', 'urgency', 'summary', 'needs_human'];
    function check(text) {
      let o;
      try { o = JSON.parse(text); }
      catch (e) { return ['Not valid JSON. Remove any text or code fence around the object.']; }
      if (o === null || typeof o !== 'object' || Array.isArray(o)) return ['The reply must be one JSON object.'];
      const errs = [];
      NEED.forEach(k => { if (!(k in o)) errs.push(`${k}: field required`); });
      Object.keys(o).forEach(k => { if (!NEED.includes(k)) errs.push(`${k}: extra field not allowed`); });
      if ('category' in o && !CATS.includes(o.category)) errs.push('category: must be billing, bug or feature');
      if ('urgency' in o && !(Number.isInteger(o.urgency) && o.urgency >= 1 && o.urgency <= 5)) errs.push('urgency: must be a whole number from 1 to 5');
      if ('summary' in o && (typeof o.summary !== 'string' || o.summary.length > 120)) errs.push('summary: text of 120 characters or fewer');
      if ('needs_human' in o && typeof o.needs_human !== 'boolean') errs.push('needs_human: must be true or false');
      return errs;
    }
    function draw() {
      const errs = check($('jsonIn').value);
      const ok = errs.length === 0;
      $('jsonVerdict').textContent = ok ? 'Valid. Your code can use this object.' : `${errs.length} problem${errs.length > 1 ? 's' : ''}. Your code must not use this reply as it is.`;
      $('jsonErrs').innerHTML = ok ? '<li class="ok">All four fields match the schema.</li>' : errs.map(e => `<li class="bad">${e.replace(/</g, '&lt;')}</li>`).join('');
    }
    Kit.seg($('jsonSeg'), v => {
      $('jsonIn').value = SAMPLES[v];
      $('jsonSeg').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
      draw();
    });
    $('jsonIn').addEventListener('input', draw);
    $('jsonIn').value = SAMPLES.good;
    draw();
  })();
