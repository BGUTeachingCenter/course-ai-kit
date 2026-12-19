#!/usr/bin/env python3
"""אריזת קובץ HTML אחד כחבילת SCORM 1.2 להעלאה למודל.

שימוש:
    python3 package_scorm.py <file.html> "<כותרת>" [--complete-on-open]

יוצר <file>-scorm.zip ליד הקובץ.
- בלי --complete-on-open: התוצר מדווח בעצמו (window.scorm.complete(), window.scorm.score(0-100)).
- עם --complete-on-open: הפעילות מסומנת "הושלמה" ברגע שנפתחת (לסימולציה בלי ציון).
מחוץ למודל window.scorm לא עושה כלום, כך שאותו קובץ עובד גם לבד.
"""
import sys, os, re, zipfile

SHIM = r'''<script>
/* SCORM 1.2 (נוסף באריזה) */
window.scorm = (function () {
  function find(w) { let n = 0; while (w && !w.API && w.parent && w.parent !== w && n++ < 10) w = w.parent; return w && w.API; }
  const api = find(window) || (window.opener && find(window.opener));
  let on = false;
  if (api) { on = String(api.LMSInitialize('')) === 'true'; }
  const set = (k, v) => { if (on) { api.LMSSetValue(k, String(v)); api.LMSCommit(''); } };
  const finish = () => { if (on) { api.LMSFinish(''); on = false; } };
  window.addEventListener('pagehide', finish);
  window.addEventListener('beforeunload', finish);
  return {
    active: on,
    complete() { set('cmi.core.lesson_status', 'completed'); },
    score(pct, pass) { set('cmi.core.score.raw', Math.round(pct)); set('cmi.core.score.min', 0); set('cmi.core.score.max', 100);
      set('cmi.core.lesson_status', pass === undefined ? 'completed' : (pct >= pass ? 'passed' : 'failed')); },
    get(k) { return on ? api.LMSGetValue(k) : ''; }, set
  };
})();
__AUTO__
</script>
'''

MANIFEST = '''<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="{ident}" version="1.0"
  xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
  xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
  xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata><schema>ADL SCORM</schema><schemaversion>1.2</schemaversion></metadata>
  <organizations default="ORG-1">
    <organization identifier="ORG-1"><title>{title}</title>
      <item identifier="ITEM-1" identifierref="RES-1" isvisible="true"><title>{title}</title></item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="RES-1" type="webcontent" adlcp:scormtype="sco" href="index.html"><file href="index.html"/></resource>
  </resources>
</manifest>
'''

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        print(__doc__); sys.exit(1)
    src, title = args
    auto = 'window.scorm.complete();' if '--complete-on-open' in sys.argv else ''
    html = open(src, encoding='utf-8').read()
    shim = SHIM.replace('__AUTO__', auto)
    html = re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + '\n' + shim, html, count=1, flags=re.I)
    base = os.path.splitext(os.path.basename(src))[0]
    ident = 'sco-' + re.sub(r'[^A-Za-z0-9-]', '-', base)
    out = os.path.join(os.path.dirname(os.path.abspath(src)), base + '-scorm.zip')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('imsmanifest.xml', MANIFEST.format(ident=ident, title=esc(title)))
        z.writestr('index.html', html)
    print('נוצר:', out)

if __name__ == '__main__':
    main()
