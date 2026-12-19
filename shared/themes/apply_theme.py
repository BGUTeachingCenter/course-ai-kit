#!/usr/bin/env python3
"""הכנסת העיצוב של הקורס לקובץ HTML (סימולציה, משחק, או כל דף עצמאי).

שימוש:  python3 shared/themes/apply_theme.py <file.html> [theme.css]
ברירת מחדל ל-theme: course/theme.css של הריפו.
מוסיף (או מחליף) בלוק <style id="course-theme"> לפני </head>. אפשר להריץ שוב אחרי כל שינוי בעיצוב.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'course' / 'theme.css'
BLOCK = re.compile(r'<style id="course-theme">.*?</style>\n?', re.S)


def theme_block(theme_path=DEFAULT):
    css = pathlib.Path(theme_path).read_text(encoding='utf-8')
    return f'<style id="course-theme">\n{css}</style>\n'


def apply(html, theme_path=DEFAULT):
    block = theme_block(theme_path)
    if BLOCK.search(html):
        return BLOCK.sub(lambda m: block, html, count=1)
    if '</head>' not in html:
        sys.exit('אין </head> בקובץ')
    return html.replace('</head>', block + '</head>', 1)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    f = pathlib.Path(sys.argv[1])
    theme = sys.argv[2] if len(sys.argv) == 3 else DEFAULT
    f.write_text(apply(f.read_text(encoding='utf-8'), theme), encoding='utf-8')
    print(f'העיצוב מ-{theme} הוכנס ל-{f}')
