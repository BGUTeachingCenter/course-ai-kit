#!/usr/bin/env python3
"""תצוגה של כמה כיוונים עיצוביים זה לצד זה, כדי שהמרצה יבחר.

שימוש:  python3 shared/themes/preview.py lab blueprint warm > preview.html
        (שמות מהקטלוג, או נתיב לקובץ css, למשל course/theme.css)
הפלט: קובץ HTML אחד. להציג כארטיפקט אם הכלי תומך, או לפתוח בדפדפן.
"""
import html
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent

SAMPLE = '''
<div class="tp-top"><span class="tp-badge">פרק 2</span><span>הסתברות מותנית</span><span class="tp-pc">מסך 3 מתוך 10</span></div>
<div class="tp-body">
  <div class="tp-card">
    <div class="tp-kicker">🎯 תרגול</div>
    <h3>מה הסיכוי שיירד גשם, אם ידוע שיש עננים?</h3>
    <p>מתוך 100 ימים, ב-40 היו עננים, ובשלושים מהם ירד גשם.</p>
    <div class="tp-math">Pr(A | B) = 30/40 = 0.75</div>
    <button class="tp-opt tp-right">✔ 0.75: מצמצמים את העולם לימים עם עננים</button>
    <button class="tp-opt tp-wrong">✘ 0.30: זה Pr(A ∩ B), לא המותנית</button>
    <div class="tp-row"><button class="tp-btn">הבא ←</button><button class="tp-ghost">→ הקודם</button><span class="tp-chip">רמז</span></div>
    <label class="tp-sl">שיעור הימים עם עננים <input type="range" value="40"> <b>40%</b></label>
  </div>
</div>'''

CSS = '''
body{margin:0;font-family:Arial,sans-serif;background:#d1d5db;direction:rtl}
.wrap{display:flex;flex-wrap:wrap;gap:18px;padding:18px;justify-content:center}
.tp{flex:1 1 300px;max-width:420px;min-width:0;border-radius:12px;overflow:hidden;box-shadow:0 4px 16px rgba(0,0,0,.15);
  background-color:var(--t-bg);background-image:var(--t-motif);background-size:var(--t-motif-size);color:var(--t-ink);font-family:var(--t-font);font-size:15px;line-height:1.6}
.tp-name{background:#fff;color:#111;padding:10px 14px;font-family:Arial,sans-serif;border-bottom:1px solid #ccc}
.tp-name b{font-size:1.1em} .tp-name small{display:block;color:#555}
.tp-top{display:flex;gap:10px;align-items:center;background:var(--t-top-bg);color:var(--t-top-ink);border-bottom:var(--t-top-border);padding:9px 12px;font-family:var(--t-font-head)}
.tp-badge{background:var(--t-accent);color:var(--t-on-accent);border-radius:999px;padding:0 10px;font-size:.85em}
.tp-pc{margin-inline-start:auto;font-size:.8em;opacity:.85}
.tp-body{padding:16px 14px}
.tp-card{background:var(--t-surface);border:var(--t-card-border);border-inline-start:var(--t-card-accent);border-radius:var(--t-radius);box-shadow:var(--t-shadow);padding:var(--t-card-pad)}
.tp-kicker{color:var(--t-kicker-color);text-transform:var(--t-kicker-transform);font-size:.8em;font-weight:700;letter-spacing:.04em}
.tp-card h3{font-family:var(--t-font-head);font-size:var(--t-head-size);font-weight:var(--t-head-weight);text-align:var(--t-head-align);border-bottom:var(--t-head-deco);padding-bottom:.15em;margin:.15em 0 .45em;line-height:1.25}
.tp-card p{margin:.3em 0}
.tp-math{direction:ltr;text-align:center;font-family:"Cambria Math","Times New Roman",serif;color:var(--t-math);font-size:1.15em;margin:8px 0}
.tp-opt{display:block;width:100%;text-align:right;font:inherit;border-radius:min(var(--t-radius),12px);padding:7px 10px;margin:6px 0;border:1.5px solid}
.tp-right{background:var(--t-good-soft);color:var(--t-good);border-color:var(--t-good)}
.tp-wrong{background:var(--t-bad-soft);color:var(--t-bad);border-color:var(--t-bad)}
.tp-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0 4px}
.tp-btn{font:inherit;font-weight:700;background:var(--t-btn-bg);color:var(--t-btn-ink);border:var(--t-btn-border);border-radius:var(--t-btn-radius);padding:7px 18px}
.tp-ghost{font:inherit;background:transparent;color:var(--t-ink);border:1.5px solid var(--t-line);border-radius:var(--t-btn-radius);padding:6px 14px}
.tp-chip{background:var(--t-accent-soft);color:var(--t-ink);border-radius:999px;padding:2px 12px;font-size:.9em}
.tp-sl{display:flex;gap:8px;align-items:center;font-size:.9em;color:var(--t-muted);margin-top:8px}
.tp-sl input{flex:1;accent-color:var(--t-accent)}
.tp-sl b{color:var(--t-ink);direction:ltr}
'''


def load(arg):
    p = pathlib.Path(arg)
    if not p.exists():
        p = HERE / f'{arg}.css'
    css = p.read_text(encoding='utf-8')
    m = re.search(r'/\*\s*כיוון עיצובי:\s*(.+?)\n\s*(.+?)\n', css)
    name, desc = (m.group(1), m.group(2)) if m else (p.stem, '')
    imports = re.findall(r'@import url\([^)]*\);', css)
    body = re.search(r':root\s*\{(.*?)\}', css, re.S).group(1)
    return name, desc, imports, body


def main(args):
    imports, rules, panels = [], [], []
    for i, a in enumerate(args, 1):
        name, desc, imp, body = load(a)
        imports += [x for x in imp if x not in imports]
        rules.append(f'.t{i}{{{body}}}')
        panels.append(f'<section class="tp t{i}"><div class="tp-name"><b>{i}. {html.escape(name)}</b>'
                      f'<small>{html.escape(desc)}</small></div>{SAMPLE}</section>')
    print('<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width,initial-scale=1"><title>כיוונים עיצוביים</title>'
          f'<style>{"".join(imports)}\n{CSS}\n{"".join(rules)}</style></head><body>'
          f'<div class="wrap">{"".join(panels)}</div></body></html>')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
