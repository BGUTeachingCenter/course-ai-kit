"""Package a built lomda as a SCORM 1.2 zip for Moodle.

One package, one SCO per lesson (Moodle shows them as a table of contents).
In the packaged copy only (the source files are not changed):
  - the admin button and admin mode are removed,
  - the in-page "next chapter" link is dropped (navigation is Moodle's job;
    a plain link would load the next lesson inside the current SCO's session).

Usage (build first):
    python3 skills/lessons/engine/build.py materials/lessons/<name>
    python3 skills/lessons/engine/package_scorm.py materials/lessons/<name>
Output: materials/lessons/<name>/scorm/<name>-scorm12.zip
"""
import json
import pathlib
import re
import sys
import zipfile
from html import escape


ADMIN_CHECK = "try { if (localStorage.getItem('lomda-admin') === '1') review = true; } catch (e) {}"
ADMIN_CSS = '<style>#admin{display:none!important}</style>'


def strip_for_lms(page: str) -> str:
    if ADMIN_CHECK not in page:
        sys.exit('admin check not found in engine; update package_scorm.py')
    page = page.replace(ADMIN_CHECK, '')
    page = re.sub(r"nextHref:\s*'[^']*',?", '', page)
    page = page.replace('</head>', ADMIN_CSS + '</head>', 1)
    return page


def manifest(name: str, meta: dict) -> str:
    items = '\n'.join(
        f'      <item identifier="ITEM-{l["file"]}" identifierref="RES-{l["file"]}">'
        f'<title>{escape(l["badge"] + ": " + l["title"])}</title></item>'
        for l in meta['lessons'])
    res = '\n'.join(
        f'    <resource identifier="RES-{l["file"]}" type="webcontent" adlcp:scormtype="sco" href="{l["file"]}.html">'
        f'<file href="{l["file"]}.html"/></resource>'
        for l in meta['lessons'])
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="lomda-{name}" version="1.0"
  xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
  xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.imsglobal.org/xsd/imsmd_rootv1p2p1 imsmd_rootv1p2p1.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>
  <organizations default="ORG">
    <organization identifier="ORG">
      <title>{escape(meta["title"])}</title>
{items}
    </organization>
  </organizations>
  <resources>
{res}
  </resources>
</manifest>
'''


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = pathlib.Path(sys.argv[1]).resolve()
    name = d.name
    meta = json.loads((d / 'src' / 'lomda.json').read_text(encoding='utf-8'))
    out_dir = d / 'scorm'
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f'{name}-scorm12.zip'
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('imsmanifest.xml', manifest(name, meta))
        for l in meta['lessons']:
            page = (d / f'{l["file"]}.html').read_text(encoding='utf-8')
            z.writestr(f'{l["file"]}.html', strip_for_lms(page))
    print(f'packaged {out} ({len(meta["lessons"])} SCOs)')


if __name__ == '__main__':
    main()
