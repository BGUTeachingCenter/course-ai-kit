#!/usr/bin/env python3
"""בדיקה מהירה של מצגת לפני משוב פדגוגי.

שימוש:  python3 skills/presentations/check_deck.py deck.pptx

לכל שקף: מספר מילים, גופן הכי קטן שמוגדר במפורש, תמונות בלי טקסט חלופי,
האם יש הערות דובר, והאם השקף נראה כמו שאלה לכיתה (סימן שאלה בכותרת או בגוף).
אלה נתונים לעזרה, לא ציון. צריך לקרוא גם את התוכן.
"""
import sys
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt

MAX_WORDS = 40      # מעל זה השקף כנראה עמוס
MIN_FONT_PT = 18    # shared/style.md


def walk(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(sh.shapes)
        else:
            yield sh


def shape_text(sh):
    parts, sizes = [], []
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            parts.append(p.text)
            for r in p.runs:
                if r.font.size:
                    sizes.append(r.font.size.pt)
    if getattr(sh, "has_table", False) and sh.has_table:
        for row in sh.table.rows:
            for cell in row.cells:
                for p in cell.text_frame.paragraphs:
                    parts.append(p.text)
                    for r in p.runs:
                        if r.font.size:
                            sizes.append(r.font.size.pt)
    return " ".join(parts), sizes


def main(path):
    prs = Presentation(path)
    rows, question_slides = [], []
    for i, slide in enumerate(prs.slides, 1):
        title = slide.shapes.title.text.strip() if slide.shapes.title is not None else ""
        words, sizes, no_alt, images = 0, [], 0, 0
        has_q = "?" in title
        for sh in walk(slide.shapes):
            text, s = shape_text(sh)
            words += len(text.split())
            sizes += s
            has_q = has_q or "?" in text
            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                images += 1
                descr = sh._element.xpath("./p:nvPicPr/p:cNvPr/@descr")
                d = descr[0].strip().lower() if descr else ""
                # ריק, או שם קובץ שהכלי הכניס אוטומטית ("image1.png") = אין טקסט חלופי
                if not d or d.endswith((".png", ".jpg", ".jpeg", ".gif", ".emf", ".wmf", ".svg")):
                    no_alt += 1
        notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        flags = []
        if words > MAX_WORDS:
            flags.append(f"עמוס ({words} מילים)")
        if sizes and min(sizes) < MIN_FONT_PT:
            flags.append(f"גופן {min(sizes):g}")
        if no_alt:
            flags.append(f"{no_alt} תמונות בלי טקסט חלופי")
        if has_q:
            question_slides.append(i)
        rows.append((i, title[:50], words, min(sizes) if sizes else None,
                     images, "כן" if notes else "-", "שאלה" if has_q else "", "; ".join(flags)))

    print(f"{'#':>3} | {'מילים':>5} | {'גופן מינ.':>8} | {'תמונות':>6} | {'הערות':>5} | {'':4} | כותרת  ⟵  הערות לבדיקה")
    for i, t, w, s, img, n, q, f in rows:
        s_txt = f"{s:g}" if s else "?"
        print(f"{i:>3} | {w:>5} | {s_txt:>8} | {img:>6} | {n:>5} | {q:4} | {t}" + (f"  ⟵  {f}" if f else ""))

    n = len(rows)
    print()
    print(f"שקפים: {n}. ממוצע מילים לשקף: {sum(r[2] for r in rows) / max(n, 1):.0f}.")
    print(f"שקפים עמוסים (מעל {MAX_WORDS} מילים): {sum(1 for r in rows if r[2] > MAX_WORDS)}.")
    print(f"שקפים עם הערות דובר: {sum(1 for r in rows if r[5] == 'כן')}.")
    print(f"שקפים שנראים כמו שאלה: {question_slides or 'אין'}"
          " (בדוק אם יש שאלה לכיתה כל 10–15 דקות).")
    print("גופן '?' = לא מוגדר בשקף עצמו (נלקח מהתבנית). בדוק בעין.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
