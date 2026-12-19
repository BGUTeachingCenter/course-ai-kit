#!/usr/bin/env python3
"""בניית לומדה: כל src/lessonN.js הופך לקובץ HTML עצמאי (המנוע והעיצוב בפנים).

שימוש:
    python3 skills/lessons/engine/build.py materials/lessons/<name>

תיקיית הלומדה:
    <name>/src/lomda.json    שם הלומדה ורשימת הפרקים (לדף התפריט ול-SCORM)
    <name>/src/lesson1.js …  התוכן של כל פרק
יוצא: <name>/lesson1.html …, ו-<name>/index.html (תפריט).
העיצוב: course/theme.css של הריפו (shared/themes/) נכנס לכל דף. לומדה שרוצה מראה משלה: Lomda.css(':root{--t-...}').
"""
import html, json, pathlib, re, sys

ENGINE = pathlib.Path(__file__).resolve().parent
tpl = (ENGINE / 'template.html').read_text(encoding='utf-8')
css = (ENGINE / 'style.css').read_text(encoding='utf-8')
eng = (ENGINE / 'engine.js').read_text(encoding='utf-8')


def find_theme(start):
    for d in [start, *start.parents]:
        f = d / 'course' / 'theme.css'
        if f.exists():
            return f
    return None


def theme_block(lomda_dir):
    f = find_theme(lomda_dir) or find_theme(ENGINE)
    if not f:
        return ''
    return '<style id="course-theme">\n' + f.read_text(encoding='utf-8') + '</style>'


def build_menu(meta, out, theme):
    cards = '\n'.join(
        f'<a href="{l["file"]}.html"><div class="n">{html.escape(l["badge"])}</div>'
        f'<h3>{html.escape(l["title"])}</h3><div>{html.escape(l["desc"])}</div></a>'
        for l in meta['lessons'])
    sub = html.escape(meta.get('subtitle', ''))
    page = f'''<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(meta["title"])}</title>
<link href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700&display=swap" rel="stylesheet">
<style>{css}</style>{theme}</head><body>
<header class="top"><div class="brand"><span class="badge">לומדה</span><span>{html.escape(meta["title"])}{": " + sub if sub else ""}</span></div></header>
<main><div class="card" style="margin-bottom:16px"><h2>{html.escape(meta["title"])}</h2><p>{html.escape(meta.get("intro", ""))}</p></div>
<div class="hub">{cards}</div></main></body></html>
'''
    (out / 'index.html').write_text(page, encoding='utf-8')


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1]).resolve()
    src = out / 'src'
    lessons = sorted(src.glob('lesson*.js'))
    if not lessons:
        sys.exit(f'אין קבצי lesson*.js ב-{src}')
    theme = theme_block(out)
    for f in lessons:
        les = f.read_text(encoding='utf-8')
        m = re.search(r"title:\s*'([^']+)'", les)
        page = (tpl.replace('{{CSS}}', css).replace('{{ENGINE}}', eng)
                   .replace('{{LESSON}}', les).replace('{{THEME}}', theme).replace('{{TITLE}}', m.group(1) if m else f.stem))
        (out / f'{f.stem}.html').write_text(page, encoding='utf-8')
    if (src / 'lomda.json').exists():
        build_menu(json.loads((src / 'lomda.json').read_text(encoding='utf-8')), out, theme)
    print(f'נבנו {len(lessons)} פרקים ב-{out}')


if __name__ == '__main__':
    main()
