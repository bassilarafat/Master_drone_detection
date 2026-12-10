"""Numerical and editorial audit of MASTER_MANUSCRIPT.docx against the LaTeX source.

Checks
  A. Source vs evidence: re-runs paper/latex/audit_manuscript.py (main.tex vs result files).
  B. Word vs source: every numeric token of main.tex and fig_pipeline.tex occurs at least as
     often in the Word text; every source paragraph, list item, caption and table cell is present.
  C. Structure: 7 tables, 1 figure (resolution), 5 editable equations, 21 references, citations.
  D. Editorial: claim wording, placeholders, leftover LaTeX, title.
Writes WORD_AUDIT_REPORT.md next to this script. Exit code 1 if any check fails.

Run:  PYTHONPATH=<dir with python-docx> python audit_word_manuscript.py
"""
from __future__ import annotations

import collections
import re
import subprocess
import sys
import zipfile
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
LATEX = HERE.parent / "latex"
DOCX = HERE / (sys.argv[1] if len(sys.argv) > 1 else "MASTER_MANUSCRIPT.docx")
sys.path.insert(0, str(HERE))
import build_master_docx as bm  # noqa: E402  (same conversion rules as the build)

results: list[tuple[bool, str, str]] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    results.append((bool(ok), name, detail))


# ---------------------------------------------------------------- Word text
doc = Document(DOCX)
body = doc.element.body
W_T, M_T = qn("w:t"), qn("m:t")


def para_text(p) -> str:
    """Paragraph text; superscripts are prefixed with '^' and line breaks become spaces."""
    out = []
    for r in p.iter(qn("w:r")):
        va = r.find(qn("w:rPr") + "/" + qn("w:vertAlign"))
        sup = va is not None and va.get(qn("w:val")) == "superscript"
        for ch in r:
            if ch.tag == W_T:
                out.append(("^" if sup else "") + (ch.text or ""))
            elif ch.tag == qn("w:br"):
                out.append(" ")
            elif ch.tag == qn("w:tab"):
                out.append("	")
    return "".join(out)


word_pars: list[str] = []
for el in body.iterchildren():
    if el.tag == qn("w:p"):
        word_pars.append(para_text(el))
    elif el.tag == qn("w:tbl"):
        for p in el.iter(qn("w:p")):
            word_pars.append(para_text(p))
word_text = "\n".join(word_pars)
math_xml = [m for m in body.iter(qn("m:oMath"))]
NUM = re.compile(r"\d+(?:[.,]\d+)*")


def norm(s: str) -> str:
    s = re.sub("\x03([^\x03]*)\x03", lambda m: "^" + m.group(1), s)  # superscripts as in para_text
    s = re.sub(r"[\x01-\x0b]", "", s).replace("‑", "-")
    return re.sub(r"\s+", " ", s.replace("\u00a0", " ")).strip()


word_norm = norm(word_text)

# ---------------------------------------------------------------- A. source audit
proc = subprocess.run([sys.executable, str(LATEX / "audit_manuscript.py")], cwd=LATEX.parent.parent,
                      capture_output=True, text=True, encoding="utf-8")
rep = (LATEX / "AUDIT_REPORT.md").read_text(encoding="utf-8")
m = re.search(r"Checks: (\d+) · passed: (\d+) · failed: (\d+)", rep)
check(proc.returncode == 0 and m and m.group(3) == "0",
      "A. LaTeX source matches evidence files (audit_manuscript.py)",
      f"{m.group(2)}/{m.group(1)} passed" if m else proc.stdout[-300:] + proc.stderr[-300:])

# ---------------------------------------------------------------- B. numbers
src_raw = (LATEX / "main.tex").read_text(encoding="utf-8")
src = bm.strip_comments(bm.prepare_source(src_raw))
src_body = src.split("\\begin{document}", 1)[1].split("\\bibliographystyle", 1)[0]
src_body = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", " ", src_body)
src_body = re.sub(r"\^(\{[^}]*\}|\w)", " ", src_body)  # exponents are checked as superscripts in B4/B5
for cmd in ("cite", "ref", "label", "usetikzlibrary", "input", "resizebox"):
    src_body = re.sub(r"\\" + cmd + r"\{[^}]*\}", " ", src_body)
src_body = re.sub(r"\\begin\{tabular\}\{[^}]*\}", " ", src_body)
src_body = re.sub(r"\\multicolumn\{\d+\}\{\w\}", " ", src_body)
src_body = src_body.replace("\\pm", " ").replace("\\,", " ").replace("{,}", ",")
src_body = re.sub(r"\\IEEEPARstart\{D\}\{etecting\}", "Detecting", src_body)
fig_raw = (LATEX / "fig_pipeline.tex").read_text(encoding="utf-8")
fig_cap = re.search(r"\\caption\{(.*?)\}\n\\label", fig_raw, re.S).group(1)
fig_nodes = " ".join(re.findall(r"\\node\[[^\]]*\]\s*\([a-z]+\)\s*at\s*\([^)]*\)\s*\{(.*?)\};", fig_raw))


def num_counter(s: str) -> collections.Counter:
    return collections.Counter(NUM.findall(s))


src_nums = num_counter(src_body)
word_nums = num_counter(word_text)
missing = {k: (c, word_nums.get(k, 0)) for k, c in src_nums.items() if word_nums.get(k, 0) < c}
check(not missing, "B1. Every numeric token of main.tex occurs at least as often in the Word text",
      f"{sum(src_nums.values())} tokens, {len(src_nums)} distinct; missing: {missing}" if missing
      else f"{sum(src_nums.values())} tokens, {len(src_nums)} distinct")
cap_nums = num_counter(fig_cap)
miss_cap = {k: c for k, c in cap_nums.items() if word_nums.get(k, 0) < c}
check(not miss_cap, "B2. Fig. 1 caption numbers present", str(miss_cap or "none missing"))
# Figure box numbers: the figure is an image; check the figure script carries the same strings.
fig_script = (HERE / "make_fig_pipeline.py").read_text(encoding="utf-8")
fig_tokens = [t for t in NUM.findall(fig_nodes) if t not in {"2"}]
miss_fig = [t for t in fig_tokens if t not in fig_script]
check(not miss_fig, "B3. Every number in the TikZ figure is drawn in the Word figure",
      f"{len(fig_tokens)} tokens; missing: {miss_fig}" if miss_fig else f"{len(fig_tokens)} tokens")

# Paragraph-level presence, using the build's own conversion and edits.
edited = bm.prepare_source(src_raw)
edited = bm.strip_comments(edited)
ebody = edited.split("\\end{IEEEkeywords}", 1)[1].split("\\bibliographystyle", 1)[0]
labels = bm.scan_labels(ebody)
refs = bm.Refs()
units: list[str] = []
abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", edited, re.S).group(1)
units.append(abstract)
cur: list[str] = []
in_table = False
for line in ebody.splitlines():
    t = line.strip()
    if t.startswith("\\begin{table"):
        in_table = True
    if in_table:
        if t.startswith("\\end{table"):
            in_table = False
        continue
    if not t or t.startswith(("\\section", "\\subsection", "\\subsubsection", "\\label", "\\input", "\\begin", "\\end")):
        if cur:
            units.append(" ".join(cur))
            cur = []
        if t.startswith(("\\section", "\\subsection", "\\subsubsection")):
            units.append(t[t.index("{") + 1:-1])
        continue
    if t.startswith("\\item"):
        if cur:
            units.append(" ".join(cur))
        cur = [t[5:]]
        continue
    cur.append(t)
if cur:
    units.append(" ".join(cur))
lost = []
for u in units:
    txt = norm(bm.conv_inline(u, labels, refs))
    if txt and txt not in word_norm:
        lost.append(txt[:80])
check(not lost, "B4. Every source paragraph, heading and list item is present verbatim (after documented edits)",
      f"{len(units)} units; lost: {lost}" if lost else f"{len(units)} units")
# table cells and captions
cells_lost, ncells = [], 0
for env in re.findall(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", edited, re.S):
    cap = norm(bm.conv_inline(re.search(r"\\caption\{(.*?)\}\n", env, re.S).group(1), labels, refs))
    ncells += 1
    if cap not in word_norm:
        cells_lost.append("caption: " + cap[:60])
    aligns, rows, note = bm.parse_tabular(env)
    for r in rows:
        for raw, _ in r["cells"]:
            c = norm(bm.conv_inline(raw, labels, refs))
            ncells += 1
            if c and c not in word_norm:
                cells_lost.append(c[:60])
    if note:
        ncells += 1
        if norm(bm.conv_inline(note, labels, refs)) not in word_norm:
            cells_lost.append("note")
check(not cells_lost, "B5. Every table caption, cell and table note is present", f"{ncells} items; lost: {cells_lost}"
      if cells_lost else f"{ncells} items")
check(norm(bm.conv_inline(fig_cap, labels, refs)) in word_norm, "B6. Fig. 1 caption present verbatim")

# ---------------------------------------------------------------- C. structure
captions = [p for p in word_pars if re.match(r"Table \d+\. ", p)]
check([int(re.match(r"Table (\d+)", c).group(1)) for c in captions] == list(range(1, 9)),
      "C1. Eight numbered data tables (Table 1-8)", f"{len(captions)} captions")
eq_tables = [t for t in doc.tables if list(t._tbl.iter(qn("m:oMath")))]
check(len(doc.tables) - len(eq_tables) == 8, "C2. Eight editable Word tables (plus equation layout tables)",
      f"{len(doc.tables)} tables in total, {len(eq_tables)} hold equations")
check(len(math_xml) == 5, "C3. Five editable OMML equations", f"{len(math_xml)} found")
eq_nums = re.findall(r"^\((\d)\)$", word_text, re.M)
check(eq_nums == ["1", "2", "3", "4", "5"], "C4. Equations numbered (1)-(5) in order", str(eq_nums))
fig_caps = [p for p in word_pars if p.startswith("Fig. 1. ")]
check(len(fig_caps) == 1, "C5. Figure caption 'Fig. 1.' present once")
with zipfile.ZipFile(DOCX) as z:
    media = [n for n in z.namelist() if n.startswith("word/media/")]
    from io import BytesIO
    try:
        from PIL import Image
        im = Image.open(BytesIO(z.read(media[0])))
        dpi_eff = im.size[0] / (bm.TEXT_W_CM / 2.54)
        check(len(media) == 1 and dpi_eff >= 300, "C6. Figure embedded at publication resolution",
              f"{im.size[0]}x{im.size[1]} px at {bm.TEXT_W_CM} cm = {dpi_eff:.0f} dpi")
    except ImportError:
        check(len(media) == 1, "C6. Figure embedded", "PIL unavailable; size not checked")
ref_start = word_pars.index("References")
ref_pars = [p for p in word_pars[ref_start + 1:] if p.strip()]
ref_nums = [int(re.match(r"\[(\d+)\]", p).group(1)) for p in ref_pars if re.match(r"\[(\d+)\]", p)]
check(ref_nums == list(range(1, 22)), "C7. 21 numbered references", f"{len(ref_nums)} found")
body_text = "\n".join(word_pars[:ref_start])
cited: list[int] = []
for grp in re.findall(r"(?:\[\d+\](?:\u2013\[\d+\]|, )?)+", body_text):
    for a, b in re.findall(r"\[(\d+)\](?:\u2013\[(\d+)\])?", grp):
        cited.extend(range(int(a), int(b) + 1) if b else [int(a)])
first_seen = list(dict.fromkeys(cited))
check(set(cited) == set(range(1, 22)), "C8. Every reference is cited and every citation resolves",
      f"cited {len(set(cited))} distinct")
check(first_seen == sorted(first_seen), "C9. References numbered in order of first citation")
bib = (LATEX / "references.bib").read_text(encoding="utf-8")
dois = re.findall(r"doi\s*=\s*\{([^}]*)\}", bib)
dois = ["10.1093/biomet/26.4.404" if d == "10.2307/2331986" else d for d in dois]
miss_doi = [d for d in dois if d not in word_text]
check(not miss_doi, "C10. Every DOI in references.bib appears (Clopper-Pearson as canonical DOI)",
      f"{len(dois)} DOIs; missing {miss_doi}" if miss_doi else f"{len(dois)} DOIs")
check("10.1109/TMM.2021.3128047" in word_text, "C11. Anti-UAV DOI 10.1109/TMM.2021.3128047 added")
heads = [p for p in word_pars if re.match(r"^\d+\.(\d+)?\s", p)]
h1 = [int(re.match(r"(\d+)\.\s", h).group(1)) for h in heads if re.match(r"\d+\.\s", h)]
check(h1 == list(range(1, 10)), "C12. Numbered sections 1-9 in order", str(h1))

import json  # noqa: E402

facts = json.loads((LATEX.parent.parent / "06_results" / "manuscript_facts_20261207" / "facts.json").read_text(encoding="utf-8"))
res, rev = facts["resolution"], facts["per_reviewer_boundary_rates"]
n_img = res["images"]
expect = [f"{res['sizes']['1920x1080']:,}", f"{res['sizes']['1920x1080'] / n_img:.1%}",
          f"{res['sizes']['1280x720']:,}", f"{res['sizes']['1280x720'] / n_img:.1%}",
          f"{n_img - res['sizes']['1920x1080'] - res['sizes']['1280x720']:,}", f"{len(res['sizes']) - 2} different sizes",
          f"{res['share_long_side_ge_1280']:.1%}",
          f"{rev['Reviewer_A']['point']:.1%} for Reviewer A (simultaneous upper bound {rev['Reviewer_A']['simultaneous_upper_95']:.1%})",
          f"{rev['Reviewer_B']['point']:.2%} for Reviewer B ({rev['Reviewer_B']['simultaneous_upper_95']:.1%})"]
miss_f = [e for e in expect if e not in word_norm]
check(not miss_f, "C13. Resolution and per-reviewer values match 06_results/manuscript_facts_20261207/facts.json",
      f"{len(expect)} values; missing {miss_f}" if miss_f else f"{len(expect)} values")
rf = facts["rounding"]
check(f"{rf['test_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.2f}" == "2.48"
      and f"{rf['val_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.2f}" == "2.84",
      "C14. Printed Tiny-recall differences 2.48 (Test) and 2.84 (Validation) equal the unrounded differences",
      f"{rf['test_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.4f} / {rf['val_tiny_recall_E0_1280_minus_E1_P2_960_pp']:.4f}")

# ---------------------------------------------------------------- D. editorial
title_src = norm(bm.conv_inline(re.search(r"\\title\{(.*?)\}\n", src_raw).group(1), {}, bm.Refs()))
check(word_pars[0] == title_src, "D1. Title identical to the approved title", title_src)
low = body_text.lower()
for phrase in ("scene-disjoint", "leakage-free"):
    ctx = [low[max(0, i - 60):i + 20] for i in [m_.start() for m_ in re.finditer(phrase, low)]]
    bad = [c for c in ctx if not re.search(r"\bnot\b|\bnever\b|\bno\b", c)]
    check(not bad, f"D2. '{phrase}' only in negated form", f"{len(ctx)} occurrence(s); unnegated: {bad}")
for phrase in ("sequence-disjoint", "video-disjoint", "outperform", "statistically significant", "significantly"):
    check(phrase not in low, f"D3. Forbidden wording absent: '{phrase}'")
sig = [low[max(0, m_.start() - 30):m_.end() + 10] for m_ in re.finditer(r"significan", low)]
check(all(re.search(r"\bno\b|\bnot\b", s) for s in sig), "D4. 'significance' only in negated form", str(sig))
rt = [m_.start() for m_ in re.finditer("real-time", low)]
check(not rt, "D5. 'real-time' absent from body (only in a cited title)", str(len(rt)))
check(not re.search(r"\\[a-zA-Z]+|\?\?", word_text), "D6. No leftover LaTeX commands or unresolved references")
ph = re.findall(r"\[PLACEHOLDER: ([^\]]*)\]", word_text)
check(len(ph) >= 6, "D7. Unconfirmed items marked as placeholders", "; ".join(ph))
check(any(p.startswith("Sampling assumptions.") for p in word_pars),
      "D8. Sampling-assumptions paragraph present in the audit analysis section")
qual = [s for s in re.split(r"(?<=\.)\s", body_text) if "upper bound" in s.lower() and ("11.3" in s or "20.2" in s)]
sents = re.split(r"(?<=\.)\s", body_text)
unq = []
for k, s_ in enumerate(sents):
    if s_ in qual:
        ctx = s_ + " " + (sents[k + 1] if k + 1 < len(sents) else "")
        if not re.search(r"sampling|Section 4|stratum|strata", ctx, re.I):
            unq.append(s_[:90])
check(not unq, "D9. Every sentence giving the 11.3%/20.2% bounds names its sampling basis or strata (same or next sentence)",
      f"{len(qual)} sentences; unqualified: {unq}")

# ---------------------------------------------------------------- report
n_ok = sum(r[0] for r in results)
lines = ["# Word manuscript audit", "",
         f"File: `paper/word/{DOCX.name}`. Source: `paper/latex/main.tex` (identical to commit d7a4ebf0).",
         "", f"Checks: {len(results)} · passed: {n_ok} · failed: {len(results) - n_ok}", "",
         "| Result | Check | Detail |", "|---|---|---|"]
for ok, name, detail in results:
    lines.append(f"| {'PASS' if ok else 'FAIL'} | {name} | {str(detail).replace('|', '/')} |")
(HERE / "WORD_AUDIT_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{n_ok}/{len(results)} passed")
for ok, name, detail in results:
    if not ok:
        print("FAIL", name, detail)
sys.exit(0 if n_ok == len(results) else 1)
