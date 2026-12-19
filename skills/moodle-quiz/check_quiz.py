#!/usr/bin/env python3
"""בדיקת קובץ Moodle XML לפני העלאה. שימוש: python3 check_quiz.py <file.xml>"""
import sys, re
import xml.etree.ElementTree as ET

def txt(el, path):
    t = el.find(path)
    return (t.text or "").strip() if t is not None else ""

def main(path):
    errors, warns = [], []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        print(f"❌ XML לא תקין: {e}"); return 1
    if root.tag != "quiz":
        errors.append("שורש הקובץ חייב להיות <quiz>")
    qs = [q for q in root.findall("question") if q.get("type") != "category"]
    if not root.findall("question[@type='category']"):
        warns.append("אין קטגוריה: השאלות ייכנסו לקטגוריית ברירת המחדל")
    for q in qs:
        name = txt(q, "name/text") or "(בלי שם)"
        qt = q.get("type")
        body = txt(q, "questiontext/text")
        if not body: errors.append(f"[{name}] אין נוסח שאלה")
        if body and 'dir="rtl"' not in body: warns.append(f"[{name}] נוסח השאלה לא עטוף ב-dir=\"rtl\"")
        answers = q.findall("answer")
        if qt in ("multichoice", "truefalse", "shortanswer", "numerical"):
            if not answers: errors.append(f"[{name}] אין תשובות"); continue
            fr = [float(a.get("fraction", "0")) for a in answers]
            single = txt(q, "single") != "false"
            if qt == "multichoice" and single and fr.count(100) != 1:
                errors.append(f"[{name}] בשאלה עם תשובה אחת צריכה להיות בדיוק תשובה אחת עם fraction=100")
            if qt == "multichoice" and not single and abs(sum(f for f in fr if f > 0) - 100) > 0.5:
                errors.append(f"[{name}] בבחירה מרובה סכום הציונים החיוביים צריך להיות 100")
            if qt != "numerical" and max(fr) < 100:
                errors.append(f"[{name}] אין תשובה נכונה מלאה")
            for i, a in enumerate(answers, 1):
                if not txt(a, "feedback/text"):
                    warns.append(f"[{name}] תשובה {i} בלי משוב")
            if qt == "multichoice" and len(answers) > 1:
                lens = [len(re.sub("<[^>]+>", "", txt(a, "text"))) for a in answers]
                best = fr.index(max(fr))
                others = [l for i, l in enumerate(lens) if i != best]
                if lens[best] > 1.5 * max(others):
                    warns.append(f"[{name}] התשובה הנכונה ארוכה בהרבה מהמסיחים (רמז לסטודנטים)")
    for e in errors: print("❌", e)
    for w in warns: print("⚠️ ", w)
    print(f"{len(qs)} שאלות · {len(errors)} שגיאות · {len(warns)} אזהרות")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
