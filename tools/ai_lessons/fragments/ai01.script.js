  /* ===== Context window meter ===== */
  (function () {
    const $ = id => document.getElementById(id);
    let limit = 128000;
    const fmt = n => Kit.fmt(n);
    function draw() {
      const tokens = Math.ceil($('ctxText').value.length / 4);
      const pct = Math.min(100, (tokens / limit) * 100);
      $('ctxBar').style.setProperty('--p', (pct / 100).toFixed(4));
      const left = limit - tokens;
      const over = left < 0;
      $('ctxOut').classList.toggle('over', over);
      $('ctxOut').textContent = over
        ? `≈ ${fmt(tokens)} tokens. Over the window by ${fmt(-left)}. Trim it.`
        : `≈ ${fmt(tokens)} of ${fmt(limit)} tokens used, about ${fmt(left)} left for the answer and tool results.`;
    }
    Kit.seg($('ctxSeg'), v => { limit = +v; draw(); });
    $('ctxText').addEventListener('input', draw);
    draw();
  })();

  /* ===== Temperature ===== */
  (function () {
    const $ = id => document.getElementById(id);
    // Toy scores for "The cat sat on the ___" (teaching numbers, not a real model).
    const TOKENS = [['mat', 3.0], ['floor', 2.2], ['sofa', 1.6], ['roof', 0.9], ['moon', 0.1], ['keyboard', -0.6]];
    const bars = $('bars');
    const rows = TOKENS.map(([w]) => {
      const li = document.createElement('li'); li.className = 'ai-bar';
      li.innerHTML = `<span class="w">${w}</span><span class="track"><span class="fill"></span></span><span class="p"></span>`;
      bars.appendChild(li); return li;
    });
    function probs(T) {
      const s = TOKENS.map(([, x]) => Math.exp(x / T));
      const z = s.reduce((a, b) => a + b, 0);
      return s.map(v => v / z);
    }
    let greedy = false;
    function draw() {
      const T = greedy ? 0.1 : +$('temp').value;
      $('tempVal').textContent = T.toFixed(1);
      const p = probs(T);
      const top = p.indexOf(Math.max(...p));
      rows.forEach((li, i) => {
        li.classList.toggle('top', i === top);
        li.querySelector('.fill').style.setProperty('--p', p[i].toFixed(4));
        li.querySelector('.p').textContent = (p[i] * 100).toFixed(0) + '%';
      });
      $('tempWhy').textContent = T < 0.5
        ? 'Almost always "mat". Consistent, but the same phrasing every time.'
        : T < 1.2
          ? 'The top choices stay likely, and other words get a fair chance.'
          : 'Flatter odds: unlikely words, such as "keyboard", start to appear.';
    }
    $('temp').addEventListener('input', () => { greedy = false; draw(); });
    $('greedy').addEventListener('click', () => { greedy = true; $('temp').value = 0.1; draw(); });
    draw();
  })();
