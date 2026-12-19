/* ===== Lomda engine: screens, activities, widgets, SCORM hook ===== */
(function () {
'use strict';

/* ---------- content helpers (global, used by lesson files) ---------- */
/* דמויות (לא חובה): בקובץ הלומדה, window.LOMDA_CHARS = { id: { name, emoji, color?, bubble? } } לפני Lomda.start.
   color = רקע העיגול של הדמות, bubble = רקע בועת הדיבור. לומדה בלי דמויות פשוט לא משתמשת ב-say(). */
const CHARS = new Proxy({}, { get: (_, k) => (window.LOMDA_CHARS || {})[k] || { name: k, emoji: '💬' } });
/* Hebrew words inside a formula are isolated so the LTR formula keeps its order (e.g. Pr(A | B)) */
const heb = s => String(s).replace(/[\u0590-\u05FF]+(?:[ \-][\u0590-\u05FF]+)*/g, w => '<bdi>' + w + '</bdi>');
window.m   = s => '<span class="m">' + heb(s) + '</span>';
window.mb  = s => '<div class="mblock"><span class="m">' + heb(s) + '</span></div>';
window.defs = arr => '<div class="defs">' + arr.map(d => '<span>' + window.m(d[0] + ' =') + ' "' + d[1] + '"</span>').join('') + '</div>';
window.ov  = s => '<span class="ov">' + s + '</span>';
window.say = (who, t) => {
  const c = CHARS[who];
  const av = c.color ? ' style="background:' + c.color + '"' : '';
  const bub = c.bubble ? ' style="background:' + c.bubble + '"' : '';
  return '<div class="say ' + who + '"><div class="av" aria-hidden="true"' + av + '>' + c.emoji +
    '</div><div class="bub"' + bub + '><div class="who">' + c.name + '</div>' + t + '</div></div>';
};
window.box = (kind, title, html) =>
  '<div class="box ' + kind + '">' + (title ? '<div class="box-t">' + title + '</div>' : '') + html + '</div>';

/* ---------- utils ---------- */
function h(tag, attrs, html) {
  const e = document.createElement(tag);
  if (attrs) for (const k in attrs) {
    const v = attrs[k];
    if (k === 'class') e.className = v;
    else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  if (html != null) e.innerHTML = html;
  return e;
}
function shuffle(arr, seed) {
  const a = arr.slice();
  let s = seed || Math.floor(Math.random() * 1e9);
  const rnd = () => { s = (s * 1664525 + 1013904223) % 4294967296; return s / 4294967296; };
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}
const fmt = (x, d) => String(+x.toFixed(d == null ? 3 : d));
function parseNum(raw) {
  let s = String(raw).trim().replace(/\s/g, '').replace(',', '.');
  let pct = false;
  if (s.endsWith('%')) { pct = true; s = s.slice(0, -1); }
  let v;
  if (s.includes('/')) { const p = s.split('/'); v = parseFloat(p[0]) / parseFloat(p[1]); }
  else v = parseFloat(s);
  if (!isFinite(v)) return NaN;
  return pct ? v / 100 : v;
}

/* ---------- SCORM 1.2 / 2004 adapter (no-op outside an LMS) ---------- */
const SCORM = {
  api: null, v: null,
  find() {
    const scan = start => {
      let w = start;
      for (let n = 0; w && n < 12; n++) {
        try {
          if (w.API_1484_11) { this.api = w.API_1484_11; this.v = '2004'; return true; }
          if (w.API) { this.api = w.API; this.v = '12'; return true; }
        } catch (e) { /* cross-origin */ }
        if (w.parent === w) break;
        w = w.parent;
      }
      return false;
    };
    if (!scan(window)) { try { if (window.opener) scan(window.opener); } catch (e) {} }
  },
  init() {
    this.find();
    if (!this.api) return;
    try { this.v === '2004' ? this.api.Initialize('') : this.api.LMSInitialize(''); } catch (e) { this.api = null; return; }
    const st = this.v === '2004' ? this.get('', 'cmi.completion_status') : this.get('cmi.core.lesson_status', '');
    if (st !== 'completed' && st !== 'passed') this.set('cmi.core.lesson_status', 'cmi.completion_status', 'incomplete');
    this.set('cmi.core.exit', 'cmi.exit', 'suspend');
  },
  get(k12, k04) {
    if (!this.api) return '';
    try { return this.v === '2004' ? this.api.GetValue(k04) : this.api.LMSGetValue(k12); } catch (e) { return ''; }
  },
  set(k12, k04, val) {
    if (!this.api) return;
    try { this.v === '2004' ? this.api.SetValue(k04, String(val)) : this.api.LMSSetValue(k12, String(val)); } catch (e) {}
  },
  commit() { if (!this.api) return; try { this.v === '2004' ? this.api.Commit('') : this.api.LMSCommit(''); } catch (e) {} },
  finish() {
    if (!this.api) return;
    try { this.commit(); this.v === '2004' ? this.api.Terminate('') : this.api.LMSFinish(''); } catch (e) {}
    this.api = null;
  },
  location(i) { this.set('cmi.core.lesson_location', 'cmi.location', i); },
  suspend(str) { this.set('cmi.suspend_data', 'cmi.suspend_data', str); this.commit(); },
  score(pct) {
    /* חזרה על הבוחן: נשמר הציון הגבוה. ניסיון חוזר עם ציון נמוך יותר לא דורס אותו. */
    const prev = parseFloat(this.get('cmi.core.score.raw', 'cmi.score.raw'));
    if (!isNaN(prev) && prev >= pct) return;
    this.set('cmi.core.score.min', 'cmi.score.min', 0);
    this.set('cmi.core.score.max', 'cmi.score.max', 100);
    this.set('cmi.core.score.raw', 'cmi.score.raw', pct);
    if (this.v === '2004') this.set('', 'cmi.score.scaled', (pct / 100).toFixed(2));
    this.commit();
  },
  complete() {
    this.set('cmi.core.lesson_status', 'cmi.completion_status', 'completed');
    this.set('cmi.core.exit', 'cmi.exit', '');
    this.commit();
  }
};

/* ---------- activities ---------- */
const ACT = {};

/* Multiple choice. a = {q, options:[{t, ok, fb}]}  or  {items:[...]} */
ACT.mcq = (box, a, done) => {
  const items = a.items || [a];
  let solved = 0;
  if (a.instr) box.append(h('div', { class: 'instr' }, a.instr));
  items.forEach((it, idx) => {
    if (idx) box.append(h('hr', { class: 'item-sep' }));
    box.append(h('div', { class: 'q' }, it.q));
    const opts = h('div', { class: 'opts' });
    const fb = h('div', { class: 'fb' });
    (it.noShuffle ? it.options : shuffle(it.options)).forEach(o => {
      const b = h('button', { class: 'opt' }, o.t);
      b.onclick = () => {
        fb.className = 'fb ' + (o.ok ? 'good' : 'bad');
        fb.innerHTML = o.fb || (o.ok ? 'נכון! 🎉' : 'לא בדיוק — נסו שוב.');
        if (o.ok) {
          b.classList.add('right');
          opts.querySelectorAll('.opt').forEach(x => x.disabled = true);
          if (++solved === items.length) done();
        } else b.classList.add('wrong');
      };
      opts.append(b);
    });
    box.append(opts, fb);
  });
};

/* Build a subset of Ω by clicking outcomes. a = {omega:[{id,label}], tasks:[{prompt, answer:[ids], name, fb}]} */
ACT.subset = (box, a, done) => {
  let t = 0;
  const sel = new Set();
  const prompt = h('div', { class: 'q' });
  const chips = h('div', { class: 'chips' });
  const view = h('div', { class: 'setview' });
  const fb = h('div', { class: 'fb' });
  const btn = h('button', { class: 'btn' }, 'בדיקה');
  const actions = h('div', { class: 'row-actions' }); actions.append(btn);
  const chipEls = {};
  a.omega.forEach(o => {
    const c = h('button', { class: 'chip', 'aria-pressed': 'false' }, o.label);
    c.onclick = () => {
      if (btn.dataset.state === 'next') return;
      sel.has(o.id) ? sel.delete(o.id) : sel.add(o.id);
      c.classList.toggle('on'); c.setAttribute('aria-pressed', sel.has(o.id));
      fb.className = 'fb'; fb.innerHTML = '';
      showSet();
    };
    chipEls[o.id] = c; chips.append(c);
  });
  function showSet() {
    const name = a.tasks[t].name || 'A';
    const labels = a.omega.filter(o => sel.has(o.id)).map(o => o.label);
    view.innerHTML = m(name + ' = ' + (labels.length ? '{' + labels.join(', ') + '}' : '∅'));
  }
  function load() {
    sel.clear();
    Object.values(chipEls).forEach(c => { c.classList.remove('on'); c.setAttribute('aria-pressed', 'false'); });
    prompt.innerHTML = '<span style="color:var(--muted)">משימה ' + (t + 1) + ' מתוך ' + a.tasks.length + ':</span> ' + a.tasks[t].prompt;
    fb.className = 'fb'; fb.innerHTML = '';
    btn.textContent = 'בדיקה'; btn.dataset.state = 'check';
    showSet();
  }
  btn.onclick = () => {
    if (btn.dataset.state === 'next') { t++; load(); return; }
    if (btn.dataset.state === 'done') return;
    const ans = new Set(a.tasks[t].answer);
    const extra = [...sel].filter(x => !ans.has(x)).length;
    const missing = [...ans].filter(x => !sel.has(x)).length;
    if (!extra && !missing) {
      fb.className = 'fb good';
      fb.innerHTML = '✔ מצוין! ' + (a.tasks[t].fb || '');
      if (t < a.tasks.length - 1) { btn.textContent = 'למשימה הבאה'; btn.dataset.state = 'next'; }
      else { btn.textContent = 'סיימתם את כל המשימות 🎉'; btn.dataset.state = 'done'; btn.disabled = true; done(); }
    } else {
      const parts = [];
      if (extra) parts.push('יש ' + extra + ' תוצאות מיותרות');
      if (missing) parts.push('חסרות ' + missing + ' תוצאות');
      fb.className = 'fb bad';
      fb.innerHTML = 'עוד לא. ' + parts.join(' ו') + '. שאלו את עצמכם לגבי כל תוצאה: "אם זה מה שהלקוח הזמין — האם התשובה היא כן?"';
    }
  };
  if (a.instr) box.append(h('div', { class: 'instr' }, a.instr));
  box.append(prompt, chips, view, actions, fb);
  load();
};

/* Classify statements. a = {labels:[..], items:[{t, ans (index), ex, hint}]} */
ACT.classify = (box, a, done) => {
  let ok = 0;
  if (a.instr) box.append(h('div', { class: 'instr' }, a.instr));
  a.items.forEach(it => {
    const row = h('div', { class: 'cl' });
    const txt = h('div', { class: 'txt' }, it.t);
    const btns = h('div', { class: 'btns' });
    const ex = h('div', { class: 'ex' });
    a.labels.forEach((lab, li) => {
      const b = h('button', {}, lab);
      b.onclick = () => {
        if (li === it.ans) {
          row.classList.remove('no'); row.classList.add('ok'); b.classList.add('picked');
          btns.querySelectorAll('button').forEach(x => x.disabled = true);
          ex.innerHTML = it.ex || '';
          if (++ok === a.items.length) done();
        } else {
          row.classList.remove('no'); void row.offsetWidth; row.classList.add('no');
          ex.innerHTML = '✗ ' + (it.hint || 'לא בדיוק — חשבו שוב.');
        }
      };
      btns.append(b);
    });
    row.append(txt, btns, ex);
    box.append(row);
  });
};

/* Translate Hebrew to notation. a = {pool:[strings], items:[{t, ans, ex}]} */
ACT.translate = (box, a, done) => {
  if (a.instr) box.append(h('div', { class: 'instr' }, a.instr));
  const rows = a.items.map(it => {
    const row = h('div', { class: 'tr' });
    const sel = h('select', { 'aria-label': 'בחירת סימון' });
    sel.append(h('option', { value: '' }, 'בחרו…'));
    const pool = shuffle(a.pool.includes(it.ans) ? a.pool : a.pool.concat([it.ans]), 7);
    pool.forEach(p => { const o = h('option', { value: p }); o.textContent = p; sel.append(o); });
    const ex = h('div', { class: 'ex' });
    sel.onchange = () => { row.classList.remove('ok', 'no'); ex.innerHTML = ''; };
    row.append(h('div', { class: 'txt' }, it.t), sel, ex);
    box.append(row);
    return { row, sel, ex, it };
  });
  const fb = h('div', { class: 'fb' });
  const btn = h('button', { class: 'btn' }, 'בדיקה');
  const act = h('div', { class: 'row-actions' }); act.append(btn);
  box.append(act, fb);
  btn.onclick = () => {
    let good = 0;
    rows.forEach(r => {
      const right = r.sel.value === r.it.ans;
      r.row.classList.toggle('ok', right);
      r.row.classList.toggle('no', !right);
      r.ex.innerHTML = right ? (r.it.ex || '') : '';
      if (right) { good++; r.sel.disabled = true; }
    });
    if (good === rows.length) { fb.className = 'fb good'; fb.innerHTML = '✔ כל התרגומים נכונים! ' + (a.fb || ''); btn.disabled = true; done(); }
    else { fb.className = 'fb bad'; fb.innerHTML = good + ' מתוך ' + rows.length + ' נכונים. תקנו את השורות האדומות ובדקו שוב.'; }
  };
};

/* Numeric answers. a = {items:[{q, answer, tol, hint, ex}]} */
ACT.numeric = (box, a, done) => {
  let solved = 0;
  if (a.instr) box.append(h('div', { class: 'instr' }, a.instr));
  a.items.forEach((it, idx) => {
    if (idx) box.append(h('hr', { class: 'item-sep' }));
    box.append(h('div', { class: 'q' }, it.q));
    const wrap = h('div', { class: 'num' });
    const inp = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'למשל 0.25', 'aria-label': 'תשובה' });
    const b = h('button', { class: 'btn small' }, 'בדיקה');
    const fb = h('div', { class: 'fb' });
    let tries = 0;
    const check = () => {
      const v = parseNum(inp.value);
      if (isNaN(v)) { fb.className = 'fb bad'; fb.innerHTML = 'הקלידו מספר (אפשר גם שבר כמו 3/4 או אחוזים כמו 75%).'; return; }
      if (Math.abs(v - it.answer) <= (it.tol || 0.005)) {
        fb.className = 'fb good'; fb.innerHTML = '✔ נכון! ' + (it.ex || '');
        inp.disabled = true; b.disabled = true;
        if (++solved === a.items.length) done();
      } else {
        tries++;
        fb.className = 'fb bad';
        fb.innerHTML = 'לא בדיוק. ' + (tries >= 1 && it.hint ? '💡 ' + it.hint : '');
        if (tries >= 3 && it.ex) {
          fb.innerHTML += '<div style="margin-top:6px"><b>הפתרון:</b> ' + it.ex + '</div>';
          inp.value = fmt(it.answer, 4);
        }
      }
    };
    b.onclick = check;
    inp.addEventListener('keydown', e => { if (e.key === 'Enter') check(); });
    wrap.append(inp, b);
    box.append(wrap, fb);
  });
};

/* Final quiz: one attempt per question, scored. a = {items:[{q, options:[..], answer, ex}]} */
ACT.quiz = (box, a, done, ctx) => {
  let i = 0, score = 0;
  const n = a.items.length;
  const run = () => {
    box.innerHTML = '';
    if (i >= n) {
      const pct = Math.round(100 * score / n);
      box.append(h('div', { class: 'score' }, score + ' / ' + n));
      /* הודעות סיום: אפשר להחליף בקובץ הלומדה עם a.endMsgs = [מושלם, 70 ומעלה, מתחת ל-70] */
      const em = a.endMsgs || ['מושלם! 🏆',
        'יפה מאוד! שווה להציץ שוב בשאלות שפספסתם.',
        'שווה לחזור על המסכים הקודמים ולנסות שוב.'];
      const msg = pct === 100 ? em[0] : pct >= 70 ? em[1] : em[2];
      box.append(h('p', { style: 'text-align:center' }, msg));
      const again = h('button', { class: 'btn ghost' }, 'לנסות שוב את הבוחן');
      again.onclick = () => { i = 0; score = 0; run(); };
      const act = h('div', { class: 'row-actions' }); act.append(again); box.append(act);
      ctx.reportScore(pct);
      done();
      return;
    }
    const it = a.items[i];
    box.append(h('div', { class: 'qhead' }, '<span>שאלה ' + (i + 1) + ' מתוך ' + n + '</span><span>ניקוד: ' + score + '</span>'));
    box.append(h('div', { class: 'q' }, it.q));
    const opts = h('div');
    const fb = h('div', { class: 'fb' });
    const nextB = h('button', { class: 'btn', style: 'display:none' }, i < n - 1 ? 'לשאלה הבאה' : 'לתוצאות');
    nextB.onclick = () => { i++; run(); };
    const order = shuffle(it.options.map((t, k) => ({ t, k })));
    order.forEach(o => {
      const b = h('button', { class: 'opt' }, o.t);
      b.onclick = () => {
        const right = o.k === it.answer;
        if (right) score++;
        opts.querySelectorAll('.opt').forEach((x, xi) => {
          x.disabled = true;
          if (order[xi].k === it.answer) x.classList.add('right');
        });
        if (!right) b.classList.add('wrong');
        fb.className = 'fb ' + (right ? 'good' : 'bad');
        fb.innerHTML = (right ? '✔ נכון! ' : '✗ לא נכון. ') + (it.ex || '');
        nextB.style.display = '';
      };
      opts.append(b);
    });
    const act = h('div', { class: 'row-actions' }); act.append(nextB);
    box.append(opts, fb, act);
  };
  run();
};

/* Custom widgets */
ACT.widget = (box, a, done) => {
  if (!WIDGETS[a.name]) { box.append(h('div', { class: 'fb bad' }, 'הווידג\'ט "' + a.name + '" לא הוגדר בקובץ הלומדה (Lomda.widget).')); return; }
  WIDGETS[a.name](box, a, done);
};
/* ווידג'טים: נכתבים בקובץ הלומדה, לא כאן (המנוע משותף לכל הקורסים).
   Lomda.widget('name', (box, a, done) => { ... done(); })  ומשתמשים בו במסך: activity: { kind: 'widget', name: 'name', ... }
   כלים זמינים: Lomda.util.h / shuffle / fmt / parseNum, ו-Lomda.css('...') לעיצוב של הווידג'ט. */
const WIDGETS = {};

/* ---------- player ---------- */
let L, cur = 0, doneSet = new Set(), review = false, stage, nextB, prevB, hint, barI, pc;

function storeKey() { return 'lomda-' + L.id; }
function save() {
  const data = JSON.stringify({ cur, done: [...doneSet] });
  SCORM.location(cur);
  SCORM.suspend(data);
  try { localStorage.setItem(storeKey(), data); } catch (e) {}
}
function load() {
  let raw = SCORM.get('cmi.suspend_data', 'cmi.suspend_data');
  if (!raw) { try { raw = localStorage.getItem(storeKey()); } catch (e) {} }
  if (!raw) return;
  try { const d = JSON.parse(raw); cur = Math.min(d.cur || 0, L.screens.length - 1); doneSet = new Set(d.done || []); } catch (e) {}
}
function canNext() {
  const s = L.screens[cur];
  return review || !s.activity || s.activity.optional || doneSet.has(cur);
}
function updateNav() {
  const n = L.screens.length;
  prevB.disabled = cur === 0;
  const last = cur === n - 1;
  nextB.textContent = last ? 'סיום ✓' : 'הבא ←';
  nextB.disabled = !canNext() || (last && !L.nextHref);
  if (last && L.nextHref) nextB.textContent = L.nextLabel || 'לפרק הבא ←';
  hint.textContent = canNext() ? '' : 'השלימו את התרגול כדי להמשיך';
  barI.style.width = (100 * (cur + 1) / n) + '%';
  pc.textContent = 'מסך ' + (cur + 1) + ' מתוך ' + n;
}
function render(i) {
  cur = i;
  const s = L.screens[i];
  stage.innerHTML = '';
  const card = h('article', { class: 'card t-' + (s.type || 'concept') });
  const kick = { story: '📖 סיפור', concept: '💡 מושג', activity: '🎯 תרגול', quiz: '🏁 בוחן סיום', summary: '📋 סיכום' }[s.type] || '';
  card.append(h('div', { class: 'kicker' }, kick));
  card.append(h('h2', {}, s.title));
  if (s.html) card.append(h('div', { class: 'body' }, s.html));
  let rev = null;
  if (s.reveal) rev = h('div', { class: 'body reveal' + (doneSet.has(i) ? ' show' : '') }, s.reveal);
  if (s.activity) {
    const a = h('div', { class: 'activity' });
    card.append(a);
    ACT[s.activity.kind](a, s.activity, () => {
      doneSet.add(i); if (rev) rev.classList.add('show'); updateNav(); save();
    }, { reportScore: pct => SCORM.score(pct) });
  }
  if (s.after) card.append(h('div', { class: 'body' }, s.after));
  if (rev) card.append(rev);
  stage.append(card);
  updateNav();
  window.scrollTo(0, 0);
  if (i === L.screens.length - 1) { doneSet.add(i); SCORM.complete(); }
  save();
}

window.Lomda = {
  widget(name, fn) { WIDGETS[name] = fn; },
  util: { h, shuffle, fmt, parseNum },
  css(s) { document.head.append(h('style', null, s)); },
  start(lesson) {
    L = lesson;
    /* מצב בדיקה למרצה: מוסיפים ?review=1 לכתובת, ואפשר לעבור בין מסכים בלי לפתור. אין כפתור גלוי לסטודנטים. */
    review = /[?&]review=1/.test(location.search);
    document.title = L.title;
    document.querySelector('.badge').textContent = L.badge;
    document.querySelector('.ltitle').textContent = L.title;
    stage = document.getElementById('stage');
    nextB = document.getElementById('next');
    prevB = document.getElementById('prev');
    hint = document.getElementById('gatehint');
    barI = document.querySelector('.bar i');
    pc = document.querySelector('.pc');
    SCORM.init();
    load();
    nextB.onclick = () => {
      if (!canNext()) return;
      if (cur < L.screens.length - 1) render(cur + 1);
      else if (L.nextHref) location.href = L.nextHref;
    };
    prevB.onclick = () => { if (cur > 0) render(cur - 1); };
    document.getElementById('restart').onclick = () => { doneSet = new Set(); render(0); };
    window.addEventListener('beforeunload', () => SCORM.finish());
    window.addEventListener('pagehide', () => SCORM.finish());
    render(cur);
  }
};
})();
