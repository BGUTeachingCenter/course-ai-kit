#!/usr/bin/env python3
"""בדיקת ניגודיות לקובץ עיצוב (כיוון מהקטלוג או course/theme.css).

שימוש:  python3 shared/themes/check_theme.py course/theme.css [עוד קבצים...]
כל זוג טקסט/רקע צריך יחס ניגודיות 4.5:1 לפחות (shared/style.md).
"""
import re
import sys

PAIRS = [  # (טקסט, רקע, איפה זה מופיע)
    ('ink', 'bg', 'טקסט רגיל על הרקע'),
    ('ink', 'surface', 'טקסט רגיל בכרטיס'),
    ('muted', 'surface', 'טקסט משני בכרטיס'),
    ('muted', 'bg', 'טקסט משני על הרקע'),
    ('on-primary', 'primary', 'טקסט על פס עליון / כפתור ראשי'),
    ('on-accent', 'accent', 'טקסט על כפתור הדגשה'),
    ('accent', 'surface', 'קישור או הדגשה בכרטיס'),
    ('ink', 'accent-soft', 'טקסט על רקע הדגשה רך'),
    ('good', 'good-soft', 'משוב נכון'),
    ('bad', 'bad-soft', 'משוב שגוי'),
    ('math', 'surface', 'נוסחה בכרטיס'),
    ('top-ink', 'top-bg', 'טקסט בפס העליון'),
    ('btn-ink', 'btn-bg', 'טקסט על הכפתור הראשי (רקע שקוף = על הכרטיס)'),
    ('kicker-color', 'surface', 'תווית מעל הכותרת'),
]


def lum(hexc):
    hexc = hexc.lstrip('#')
    if len(hexc) == 3:
        hexc = ''.join(c * 2 for c in hexc)
    rgb = [int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check(path):
    css = open(path, encoding='utf-8').read()
    v = dict(re.findall(r'--t-([a-z-]+):\s*(#[0-9a-fA-F]{3,6})\b', css))
    if re.search(r'--t-btn-bg:\s*transparent', css) and 'surface' in v:
        v['btn-bg'] = v['surface']
    bad = 0
    print(f'== {path}')
    for fg, bg, where in PAIRS:
        if fg not in v or bg not in v:
            print(f'   ?  {where}: חסר --t-{fg} או --t-{bg}')
            bad += 1
            continue
        r = ratio(v[fg], v[bg])
        ok = r >= 4.5
        bad += not ok
        print(f"  {'✓' if ok else '✗'} {r:5.2f}  {where} (--t-{fg} על --t-{bg})")
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    total = sum(check(p) for p in sys.argv[1:])
    print('הכול עובר.' if not total else f'{total} זוגות מתחת ל-4.5:1. לכהות את הטקסט או להבהיר את הרקע.')
    sys.exit(1 if total else 0)
