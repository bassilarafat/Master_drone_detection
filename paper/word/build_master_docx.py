"""Build paper/word/MASTER_MANUSCRIPT.docx from the LaTeX manuscript.

Source of truth: paper/latex/main.tex (unchanged since commit d7a4ebf0),
paper/latex/fig_pipeline.tex (caption) and paper/latex/references.bib.
The converter keeps every paragraph, table, list and figure of main.tex.
Editorial changes for the Word master (sampling-assumption qualifiers,
equations, placeholders, data-availability wording) are listed in EDITS and
INSERTS below and documented in REVISION_NOTES.md.

Run:  PYTHONPATH=<dir with python-docx> python build_master_docx.py
Needs fig_pipeline.png (make_fig_pipeline.py).
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
LATEX = HERE.parent / "latex"
import os
import sys

OUT = HERE / (sys.argv[1] if len(sys.argv) > 1 else "MASTER_MANUSCRIPT.docx")
FIG = HERE / "fig_pipeline.png"

FONT = "Times New Roman"
TEXT_W_CM = 15.92  # A4 21.0 cm minus 2 x 2.54 cm

# Control characters used as inline markup after LaTeX conversion.
B, I, SUP, SUB, HL = "\x01", "\x02", "\x03", "\x04", "\x05"
CITE_OPEN, CITE_CLOSE = "\x06", "\x07"
LINEBREAK = "\x0b"
NB = "\u00a0"

# ---------------------------------------------------------------------------
# Editorial changes applied to the LaTeX source text before conversion.
# Each old string must occur exactly once.  PH{...} marks a placeholder.
# ---------------------------------------------------------------------------
EDITS = [
    # 1. Abstract: qualify the audit bound by its sampling design.
    ("when both reviewers must agree (simultaneous 95\\% upper bound 11.3\\%)",
     "when both reviewers must agree (simultaneous 95\\% upper bound 11.3\\% under stratified random sampling of scene-group pairs)"),
    # 2. Single Test evaluation: state the bootstrap's resampling assumption.
    ("and seed variation is reported separately as a standard deviation.",
     "and seed variation is reported separately as a standard deviation. The bootstrap treats the Test scene groups as independent, exchangeable resampling units; it does not model seed variation or dependence between scene groups, including the audit-linked groups analysed next."),
    # 3. Results: point to the sampling assumptions.
    ("Their simultaneous 95\\% upper bounds are 11.3\\% and 20.2\\%.",
     "Under the sampling assumptions of Section~\\ref{sec:audit}, their simultaneous 95\\% upper bounds are 11.3\\% and 20.2\\%."),
    # 4. Table 7 caption.
    ("UB: one-sided 95\\% exact upper bound on the confirmed rate.",
     "UB: one-sided 95\\% exact upper bound on the confirmed rate, assuming simple random sampling of units within the stratum."),
    # 5. Limitations, audit design.
    ("Inclusion probabilities are approximate because 164 units were skipped to avoid image reuse.",
     "Inclusion probabilities are approximate because 164 units were skipped to avoid image reuse. All sampling bounds assume simple random sampling of units within strata and treat the reviewers' labels as the outcome without modelling reviewer error (Section~\\ref{sec:audit})."),
    # 6. Conclusion: estimand and assumptions.
    ("(an estimated 0.02\\% of boundary pairs, simultaneous 95\\% upper bound 11.3\\%), and 5.6\\% (upper bound 20.2\\%) when unresolved judgements are counted.",
     "(an estimated 0.02\\% of boundary scene-group pairs, simultaneous 95\\% upper bound 11.3\\%), and 5.6\\% (upper bound 20.2\\%) when unresolved judgements are counted. These bounds hold under the sampling assumptions stated in Section~\\ref{sec:audit}."),
    # 7. Author block: placeholders.
    ("\\thanks{Corresponding author: B.~M.~M.~Arafat. [Contact e-mail and further author fields pending confirmation.]}",
     "\\thanks{Corresponding author: B.~M.~M.~Arafat. PH{corresponding e-mail address}}"),
    # 8. Data availability: follows the release decision of commit a87ec14d.
    ("Split file lists, construction code, gate reports, the human-audit protocol, reviewer decision files and analysis scripts will be released with the paper. [Repository URL pending.]",
     "Split file lists, construction code, gate reports, the human-audit protocol, the sampling and analysis scripts, the review tool and the aggregate audit results will be released with the paper at PH{repository URL}. Individual reviewer decision files will be released only if both reviewers consent PH{consent status}. Review packages containing dataset images are not released."),
    # 9. Acknowledgment: placeholders.
    ("The author thanks the two independent reviewers who performed the blinded scene audit. [Further acknowledgments and funding information pending.]",
     "The author thanks the two independent reviewers who performed the blinded scene audit. PH{confirm that both reviewers agree to be acknowledged, anonymously or by name} PH{further acknowledgments}"),
    # 15. Native image resolution (06_results/manuscript_facts_20261207/facts.json).
    ("Image and annotation bytes are unchanged from Clean\\_v1.",
     "Image and annotation bytes are unchanged from Clean\\_v1. Native resolution is 1920$\\times$1080 for 7,397 images (78.3\\%) and 1280$\\times$720 for 1,782 (18.9\\%); the other 272 images (2.9\\%) have 197 different sizes. The long side is at least 1,280\\,px for 97.6\\% of the images. At an input size of 960\\,px the dominant 1920$\\times$1080 frames are therefore downsampled by a factor of 2, and at 1280\\,px by a factor of 1.5, while 1280$\\times$720 frames are used at native size."),
    # 16. Rounding of paired differences.
    ("Paired differences are computed within seed.",
     "Paired differences are computed within seed from unrounded values, so they can differ by 0.01\\pp{} from differences of the rounded means in the tables."),
    # 17. Per-reviewer rates (06_results/manuscript_facts_20261207/facts.json).
    ("so this bound overstates leakage.",
     "so this bound overstates leakage. Because Reviewer~A labelled every unresolved pair as the same scene, each reviewer's own weighted rate coincides with one definition: 5.6\\% for Reviewer~A (simultaneous upper bound 20.2\\%) and 0.02\\% for Reviewer~B (11.3\\%), under the same sampling assumptions. This pattern is consistent with a systematic difference in the reviewers' thresholds for \\emph{same scene} rather than random disagreement, and the two single-reviewer rates bracket the estimate."),
    # 18. Discussion: resolution adds native detail.
    ("whereas a larger input gives every stride more pixels per object.",
     "whereas a larger input gives every stride more pixels per object. Because 97.6\\% of the images have a long side of at least 1,280\\,px, these are native pixels rather than interpolated ones."),
    # 19. Introduction (third round, 2026-12-09): separate the leakage argument
    # from the selection argument; the Val->Test non-transfer is within Clean_v2.
    ("Second, when a design change is judged from a single training run, seed variation can be mistaken for an effect.",
     "Second, a design change is usually selected on one held-out split from a single training run. Seed variation can then be mistaken for an effect, and a gain seen on the selection split may not hold on another split, even one built without leakage. The two issues call for different remedies: the first for a split that keeps scenes together, the second for several seeds and a separate split on which a selected design is confirmed."),
    ("controlled, three-seed protocol with a single test evaluation. Fig.~\\ref{fig:pipeline} summarizes the study.",
     "controlled, three-seed protocol with a single test evaluation. Fig.~\\ref{fig:pipeline} summarizes the study. The comparison illustrates the second issue. The P2 head's Validation gain in mAP50 was positive for all three seeds, with a scene-bootstrap interval that excluded zero, yet on the sealed Test split its mean mAP50 was lower than the baseline's and the interval included zero. The 1280\\,px input improved mAP50 and Tiny-object recall over the 960\\,px baseline on both splits, with intervals that excluded zero."),
    ("so any cross-split comparison mixes leakage with population change (Section~\\ref{sec:hist}). Our claims concern",
     "so any cross-split comparison mixes leakage with population change (Section~\\ref{sec:hist}). The reconstruction does not depend on such an estimate. Once training and test images are known to share scenes, test accuracy can no longer be read as accuracy in unseen scenes, whatever the size of the inflation. The Validation--Test non-transfer described above occurred within \\cleanv{}, so it is evidence about design selection, not about leakage. Our claims concern"),
    # 20. Contributions (third round): the audit supports the split; the
    # non-transfer finding and the recommendations become contribution 3.
    ("The construction, its failed intermediate gates and its final gate are documented.\n\\item \\textbf{A blinded two-reviewer audit of the final split boundaries.} The audit uses stratified sampling, positive controls, exact binomial bounds and inter-reviewer agreement. It is reported without forced consensus, with a primary estimate and a conservative sensitivity analysis.",
     "The construction, its failed intermediate gates and its final gate are documented. A blinded two-reviewer audit of the final boundaries estimates the residual overlap, using stratified sampling, positive controls, exact binomial bounds and inter-reviewer agreement. It is reported without forced consensus, with a primary estimate and a conservative sensitivity analysis."),
    ("and accuracy is reported together with operation counts and measured latency.\n\\end{enumerate}",
     "and accuracy is reported together with operation counts and measured latency. On this benchmark, the larger input improved accuracy more than the P2 head.\n"
     "\\item \\textbf{A documented case of Validation--Test non-transfer, with practice recommendations.} A design gain selected on Validation did not hold on a sealed Test split built by the same protocol. We describe this case and give recommendations for building and auditing splits of video-derived detection datasets (Section~\\ref{sec:practice}).\n\\end{enumerate}"),
    ("\\subsection{Practice Recommendations}\n",
     "\\subsection{Practice Recommendations}\n\\label{sec:practice}\n"),
    # 21. Abstract (third round, 2026-12-09): same framing as EDITS 19-20.
    ("and design changes are often judged from one training run. We re-examine both practices on DUT-Anti-UAV.",
     "and design changes are often selected on one held-out split from one training run. We re-examine both practices on DUT-Anti-UAV."),
    ("539 exact duplicates in the original test set. We reconstruct",
     "539 exact duplicates in the original test set, so accuracy on that test set cannot be read as accuracy in unseen scenes. We reconstruct"),
    ("Two blinded reviewers audited 245 sampled boundary pairs and 89 positive controls, jointly confirmed 3 boundary pairs as the same scene, and disagreed on 30 more.",
     "A blinded two-reviewer audit of 245 sampled boundary pairs, with 89 positive controls, measured the residual overlap: the reviewers jointly confirmed 3 pairs as the same scene and disagreed on 30 more."),
    ("The P2 head raised mean Tiny-object recall from 66.90\\% to 69.38\\% but not mAP50 (81.04\\% vs.\\ 80.30\\%).",
     "The P2 head's mAP50 gain on Validation, positive for all three seeds, did not transfer to the sealed Test split (baseline 81.04\\%, P2 80.30\\%); its mean Tiny-object recall on Test rose from 66.90\\% to 69.38\\%, but that interval included zero."),
    ("for both gains over 960\\,px excluded zero. Both conclusions held after removing the Test scene groups linked by audited pairs.",
     "for both gains over 960\\,px excluded zero on Validation and Test. Both Test conclusions held after removing the Test scene groups linked by audited pairs. As this case shows, a design gain selected on one split can fail on another even without leakage, so a selected design should be confirmed on a separate split."),
    # 22. Abstract cut to 248 words (2026-12-09). Applies after EDITS 1 and 21;
    # drops the 282,293-pair gate count and the 3/30
    # pair counts (all still in the body). No number changed.
    ("Small-UAV detectors are often compared on public splits whose training and test images share scenes, and design changes are often selected on one held-out split from one training run. We re-examine both practices on DUT-Anti-UAV. An audit of the original splits found 322 scene groups crossing split boundaries (8,177 images) and 539 exact duplicates in the original test set, so accuracy on that test set cannot be read as accuracy in unseen scenes. We reconstruct the dataset as \\cleanv{}, a scene-grouped split built from self-supervised retrieval and background-masked geometric verification; its automatic boundary gate passed on 282,293 cross-split pairs. A blinded two-reviewer audit of 245 sampled boundary pairs, with 89 positive controls, measured the residual overlap: the reviewers jointly confirmed 3 pairs as the same scene and disagreed on 30 more. The estimated boundary-wide same-scene rate is 0.02\\% when both reviewers must agree (simultaneous 95\\% upper bound 11.3\\% under stratified random sampling of scene-group pairs) and 5.6\\% when any single same-scene judgement counts (upper bound 20.2\\%). On \\cleanv{} we compare YOLO26-s at 960\\,px, the same model with a stride-4 (P2) head, and the unmodified model at 1280\\,px, with identical settings, three seeds and one hash-verified test evaluation. Only the backbone was initialized from COCO weights, so absolute accuracy is not comparable with fully pretrained detectors. The P2 head's mAP50 gain on Validation, positive for all three seeds, did not transfer to the sealed Test split (baseline 81.04\\%, P2 80.30\\%); its mean Tiny-object recall on Test rose from 66.90\\% to 69.38\\%, but that interval included zero. Increasing the input to 1280\\,px gave the highest mAP50 (84.39\\%) and Tiny recall (71.87\\%), and the 95\\% scene-bootstrap intervals for both gains over 960\\,px excluded zero on Validation and Test. Both Test conclusions held after removing the Test scene groups linked by audited pairs. As this case shows, a design gain selected on one split can fail on another even without leakage, so a selected design should be confirmed on a separate split. We release split lists, code and the full audit trail.",
     "Small-UAV detectors are often compared on public splits whose training and test images share scenes, and design changes are often selected on one held-out split from one training run. We re-examine both on DUT-Anti-UAV. An audit of the original splits found 322 scene groups crossing split boundaries (8,177 images) and 539 exact test-set duplicates, so original test accuracy does not measure unseen scenes. We reconstruct the dataset as \\cleanv{}, a scene-grouped split built from self-supervised retrieval and background-masked geometric verification. A blinded two-reviewer audit of 245 sampled boundary pairs, with 89 positive controls, measured the residual overlap: an estimated 0.02\\% of boundary scene-group pairs when both reviewers must agree (simultaneous 95\\% upper bound 11.3\\% under stratified sampling) and 5.6\\% when either reviewer's judgement counts (upper bound 20.2\\%). On \\cleanv{} we compare YOLO26-s at 960\\,px, with an added stride-4 (P2) head, and at 1280\\,px, with identical settings, backbone-only COCO initialization, three seeds and one sealed Test evaluation. The P2 head's mAP50 gain on Validation, positive in all seeds, did not transfer to Test (baseline 81.04\\%, P2 80.30\\%), and its Tiny-recall gain (66.90\\% to 69.38\\%) had an interval that included zero. The 1280\\,px input gave the highest mAP50 (84.39\\%) and Tiny recall (71.87\\%); the 95\\% scene-bootstrap intervals for both gains over 960\\,px excluded zero on Validation and Test. Both Test conclusions held after removing audit-linked scene groups. A Validation-selected gain can thus fail on Test even without leakage. We release splits, code and the audit trail."),
    # 10. Table 4: size-stratified recall as three rows (same values, single-column layout).
    ("\\multicolumn{8}{l}{\\quad E0@960: 83.27 $\\pm$ 0.66 / 85.42 $\\pm$ 1.38 / 85.42 $\\pm$ 3.25;\\quad E1-P2@960: 83.76 $\\pm$ 1.53 / 82.99 $\\pm$ 2.87 / 83.85 $\\pm$ 3.25;\\quad E0@1280: 85.78 $\\pm$ 1.67 / 83.16 $\\pm$ 3.39 / 82.81 $\\pm$ 4.69} \\\\",
     "E0@960 & \\multicolumn{7}{l}{83.27 $\\pm$ 0.66 / 85.42 $\\pm$ 1.38 / 85.42 $\\pm$ 3.25} \\\\\n"
     "E1-P2@960 & \\multicolumn{7}{l}{83.76 $\\pm$ 1.53 / 82.99 $\\pm$ 2.87 / 83.85 $\\pm$ 3.25} \\\\\n"
     "E0@1280 & \\multicolumn{7}{l}{85.78 $\\pm$ 1.67 / 83.16 $\\pm$ 3.39 / 82.81 $\\pm$ 4.69} \\\\"),
]

# ---------------------------------------------------------------------------
# References: formatted from references.bib (IEEE-like numbered style).
# Anti-UAV DOI added (author-verified); Clopper-Pearson canonical DOI from Crossref.
# ---------------------------------------------------------------------------
REFS = {
    "zhao2022dut": f"J. Zhao, J. Zhang, D. Li, and D. Wang, \u201cVision-based anti-UAV detection and tracking,\u201d {I}arXiv preprint arXiv:2205.10851{I}, 2022. Accepted by IEEE Transactions on Intelligent Transportation Systems. doi: 10.48550/arXiv.2205.10851.",
    "kapoor2023leakage": f"S. Kapoor and A. Narayanan, \u201cLeakage and the reproducibility crisis in machine-learning-based science,\u201d {I}Patterns{I}, vol. 4, no. 9, Art. no. 100804, 2023, doi: 10.1016/j.patter.2023.100804.",
    "oquab2023dinov2": f"M. Oquab {I}et al.{I}, \u201cDINOv2: Learning robust visual features without supervision,\u201d {I}arXiv preprint arXiv:2304.07193{I}, 2023, doi: 10.48550/arXiv.2304.07193.",
    "lowe2004sift": f"D. G. Lowe, \u201cDistinctive image features from scale-invariant keypoints,\u201d {I}International Journal of Computer Vision{I}, vol. 60, no. 2, pp. 91\u2013110, 2004, doi: 10.1023/B:VISI.0000029664.99615.94.",
    "arandjelovic2012rootsift": f"R. Arandjelovi\u0107 and A. Zisserman, \u201cThree things everyone should know to improve object retrieval,\u201d in {I}Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR){I}, 2012, pp. 2911\u20132918, doi: 10.1109/CVPR.2012.6248018.",
    "fischler1981ransac": f"M. A. Fischler and R. C. Bolles, \u201cRandom sample consensus: A paradigm for model fitting with applications to image analysis and automated cartography,\u201d {I}Communications of the ACM{I}, vol. 24, no. 6, pp. 381\u2013395, 1981, doi: 10.1145/358669.358692.",
    "cohen1960kappa": f"J. Cohen, \u201cA coefficient of agreement for nominal scales,\u201d {I}Educational and Psychological Measurement{I}, vol. 20, no. 1, pp. 37\u201346, 1960, doi: 10.1177/001316446002000104.",
    "clopper1934binomial": f"C. J. Clopper and E. S. Pearson, \u201cThe use of confidence or fiducial limits illustrated in the case of the binomial,\u201d {I}Biometrika{I}, vol. 26, no. 4, pp. 404\u2013413, 1934, doi: 10.1093/biomet/26.4.404.",
    "elsayed2025lerfnet": f"M. Elsayed, M. Reda, A. S. Mashaly, and A. S. Amein, \u201cLERFNet: An enlarged effective receptive field backbone network for enhancing visual drone detection,\u201d {I}The Visual Computer{I}, vol. 41, no. 4, pp. 2219\u20132232, 2025, doi: 10.1007/s00371-024-03527-8.",
    "zhang2026spae": f"R. Zhang and X. Fu, \u201cSPAE-YOLOv8 for onboard real-time perception: Lightweight small UAV detection from air-to-air perspectives,\u201d {I}Sensors{I}, vol. 26, no. 11, Art. no. 3424, 2026, doi: 10.3390/s26113424.",
    "chen2025hierlight": f"D. Chen, Y. Hu, and L. Zhang, \u201cHierLight-YOLO: A hierarchical and lightweight object detection network for UAV photography,\u201d {I}arXiv preprint arXiv:2509.22365{I}, 2025, doi: 10.48550/arXiv.2509.22365.",
    "chen2026sdd": f"P. Chen, H. Sa, Y. Hu, Y. Cheng, and J. Wang, \u201cSDD-YOLO: A small-target detection framework for ground-to-air anti-UAV surveillance with edge-efficient deployment,\u201d {I}arXiv preprint arXiv:2603.25218{I}, 2026, doi: 10.48550/arXiv.2603.25218.",
    "chan2026mambapsa": f"S.-W. Chan {I}et al.{I}, \u201cMambaPSA: A Mamba-based replacement for C2PSA in YOLO26,\u201d {I}arXiv preprint arXiv:2607.12681{I}, 2026, doi: 10.48550/arXiv.2607.12681.",
    "dong2025securing": f"Y. Dong {I}et al.{I}, \u201cSecuring the skies: A comprehensive survey on anti-UAV methods, benchmarking, and future directions,\u201d {I}arXiv preprint arXiv:2504.11967{I}, 2025. Accepted to the CVPR 2025 Anti-UAV Workshop. doi: 10.48550/arXiv.2504.11967.",
    "ultralytics": f"Ultralytics, \u201cUltralytics YOLO (version 8.4.157),\u201d software. [Online]. Available: https://github.com/ultralytics/ultralytics",
    "akyon2022sahi": f"F. C. Akyon, S. O. Altinuc, and A. Temizel, \u201cSlicing aided hyper inference and fine-tuning for small object detection,\u201d in {I}Proc. IEEE Int. Conf. Image Processing (ICIP){I}, 2022, pp. 966\u2013970, doi: 10.1109/ICIP46576.2022.9897990.",
    "zhu2021tph": f"X. Zhu, S. Lyu, X. Wang, and Q. Zhao, \u201cTPH-YOLOv5: Improved YOLOv5 based on transformer prediction head for object detection on drone-captured scenarios,\u201d in {I}Proc. IEEE/CVF Int. Conf. Computer Vision Workshops (ICCVW){I}, 2021, pp. 2778\u20132788.",
    "zhu2022visdrone": f"P. Zhu {I}et al.{I}, \u201cDetection and tracking meet drones challenge,\u201d {I}IEEE Transactions on Pattern Analysis and Machine Intelligence{I}, vol. 44, no. 11, pp. 7380\u20137399, 2022, doi: 10.1109/TPAMI.2021.3119563.",
    "jiang2023antiuav": f"N. Jiang {I}et al.{I}, \u201cAnti-UAV: A large-scale benchmark for vision-based UAV tracking,\u201d {I}IEEE Transactions on Multimedia{I}, vol. 25, pp. 486\u2013500, 2023, doi: 10.1109/TMM.2021.3128047.",
    "barz2020cifair": f"B. Barz and J. Denzler, \u201cDo we train on test data? Purging CIFAR of near-duplicates,\u201d {I}Journal of Imaging{I}, vol. 6, no. 6, Art. no. 41, 2020, doi: 10.3390/jimaging6060041.",
    "recht2019imagenet": f"B. Recht, R. Roelofs, L. Schmidt, and V. Shankar, \u201cDo ImageNet classifiers generalize to ImageNet?\u201d in {I}Proc. 36th Int. Conf. Machine Learning (ICML){I}, PMLR, vol. 97, 2019, pp. 5389\u20135400.",
}


# ---------------------------------------------------------------------------
# OMML helpers (editable Word equations)
# ---------------------------------------------------------------------------
def _esc(t: str) -> str:
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mr(t: str, plain: bool = False) -> str:
    rpr = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
    return f'<m:r>{rpr}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t xml:space="preserve">{_esc(t)}</m:t></m:r>'


def msub(base: str, sub: str) -> str:
    return f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>"


def msup(base: str, sup: str) -> str:
    return f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>"


def mfrac(num: str, den: str, bar: bool = True) -> str:
    fpr = {True: "", False: '<m:fPr><m:type m:val="noBar"/></m:fPr>',
           "lin": '<m:fPr><m:type m:val="lin"/></m:fPr>'}[bar]
    return f"<m:f>{fpr}<m:num>{num}</m:num><m:den>{den}</m:den></m:f>"


def mhat(base: str) -> str:
    return f'<m:acc><m:accPr><m:chr m:val="\u0302"/></m:accPr><m:e>{base}</m:e></m:acc>'


def msum(sub: str, body: str, sup: str | None = None) -> str:
    hide = "" if sup is not None else '<m:supHide m:val="1"/>'
    return (f'<m:nary><m:naryPr><m:chr m:val="\u2211"/><m:limLoc m:val="undOvr"/>{hide}</m:naryPr>'
            f"<m:sub>{sub}</m:sub><m:sup>{sup or ''}</m:sup><m:e>{body}</m:e></m:nary>")


def mparen(inner: str) -> str:
    return f"<m:d><m:e>{inner}</m:e></m:d>"


def omath(content: str) -> str:
    return f"<m:oMath {nsdecls('m', 'w')}>{content}</m:oMath>"


def v(x: str, h: str = "h") -> str:  # x_h
    return msub(mr(x), mr(h))


EQUATIONS = {
    1: v("U") + mr("=") + mr("1", True) + mr("\u2212") + msup(mr("\u03b1"), mfrac(mr("1", True), v("n"), bar="lin")),
    2: mhat(mr("p")) + mr("=") + msum(mr("h\u2208H"), v("w") + msub(mhat(mr("p")), mr("h")))
       + mr(",\u2003", True) + v("w") + mr("=") + mfrac(v("N"), msum(mr("g\u2208H"), v("N", "g"))),
    3: msum(mr("j=0"), mparen(mfrac(v("n"), mr("j"), bar=False))
            + msup(mr("u"), mr("j")) + msup(mparen(mr("1", True) + mr("\u2212") + mr("u")), v("n") + mr("\u2212") + mr("j")),
            sup=v("k")) + mr("=") + mr("\u03b2"),
    4: msub(mr("U"), mr("sim", True)) + mr("=") + v("w", "C") + msub(mhat(mr("p")), mr("C"))
       + mr("+") + msum(mr("h\u2208S"), v("w") + v("U") + mparen(mr("\u03b1") + mr("/", True) + mr("K"))),
    5: mr("\u03ba") + mr("=") + mfrac(msub(mr("p"), mr("o")) + mr("\u2212") + msub(mr("p"), mr("e")),
                                   mr("1", True) + mr("\u2212") + msub(mr("p"), mr("e"))),
}


def it(x: str) -> str:
    return f"{I}{x}{I}"


def sub_(x: str, s: str) -> str:
    return f"{I}{x}{I}{SUB}{s}{SUB}"


ALPHA, BETA, KAPPA, PHAT = it("α"), it("β"), it("κ"), it("p̂")

# Inserted blocks: after the paragraph whose LaTeX source starts with the key.
# Items are ("p", markup) paragraphs or ("eq", n) equations.
INSERTS = {
    "Both reviewers received one identical package": [
        ("p", f"{B}Reviewers.{B} Reviewer A is a personal acquaintance of the author {HL}[PLACEHOLDER: Reviewer A background, e.g., field and experience]{HL}. Reviewer B is {HL}[PLACEHOLDER: relationship to the author and background]{HL}. Neither reviewer took part in building Clean_v2 or saw its pipeline outputs {HL}[PLACEHOLDER: confirm]{HL}, and neither was paid {HL}[PLACEHOLDER: confirm]{HL}. Reviewer A worked on the author’s computer {HL}[PLACEHOLDER: confirm that the author did not observe or influence the decisions]{HL}. Both reviewers received the same written labelling guide in the review tool and were asked to spend about 20–30 s per pair; no separate calibration on practice examples was recorded {HL}[PLACEHOLDER: state any training that took place]{HL}. The reviewers were told that the task was to judge whether two images show the same scene {HL}[PLACEHOLDER: confirm whether they knew the study hypothesis or the purpose of the split]{HL}. They were instructed not to discuss pairs with each other before both reviews were complete."),
    ],
    "We reviewed every boundary pair": [
        ("p", f"For a stratum in which none of the {sub_('n', 'h')} sampled units yields a same-scene pair, the exact one-sided upper bound at confidence 1\u00a0\u2212\u00a0{ALPHA} is"),
        ("eq", 1),
        ("pc", f"which gives 5.0% for {sub_('n', 'h')}\u00a0=\u00a059 and 9.5% for {sub_('n', 'h')}\u00a0=\u00a030 at {ALPHA}\u00a0=\u00a00.05."),
    ],
    "The primary outcome counts a pair": [
        ("p", f"Formally, let {it('H')} contain the census stratum {it('C')} (geometry borderline) and the set {it('S')} of the four sampled boundary strata (low local texture; cosine \u2265\u00a00.80; cosine 0.70\u20130.80; cosine <\u00a00.70), so that {it('K')}\u00a0=\u00a0|{it('S')}|\u00a0=\u00a04. Let {sub_('N', 'h')} be the number of population units in stratum {it('h')}, and let {PHAT}{SUB}{it('h')}{SUB}\u00a0=\u00a0{sub_('k', 'h')}/{sub_('n', 'h')} be its observed rate, where {sub_('k', 'h')} of the {sub_('n', 'h')} reviewed pairs meet the outcome definition. The AI-reviewed census stratum has no separate population units and is not weighted. The boundary-wide rate is"),
        ("eq", 2),
        ("pc", f"For a sampled stratum, {sub_('U', 'h')}({BETA}) denotes the exact Clopper\u2013Pearson one-sided upper bound at confidence 1\u00a0\u2212\u00a0{BETA}, that is, the value {it('u')} that solves"),
        ("eq", 3),
        ("pc", "and the simultaneous upper bound is"),
        ("eq", 4),
        ("pc", f"with {ALPHA}\u00a0=\u00a00.05. By the Bonferroni inequality, the four stratum bounds hold together with probability at least 95%, and the weighted rate then lies below {it('U')}{SUB}sim{SUB}. Cohen\u2019s {KAPPA} compares the observed agreement {sub_('p', 'o')} with the agreement {sub_('p', 'e')} expected from the two reviewers\u2019 marginal label frequencies:"),
        ("eq", 5),
        ("p", f"{B}Sampling assumptions.{B} The per-stratum bounds, the weighted rate and its simultaneous bound are valid under the following assumptions. (i) Within each sampled stratum, units were drawn by simple random sampling; the binomial model treats the draws as independent and ignores the finite-population correction, which makes the bounds slightly conservative. (ii) Inclusion probabilities are only approximately equal, because 164 units were skipped to avoid image reuse. (iii) In each sampled stratum, a unit is represented by one randomly drawn image pair, so the weighted rate estimates the share of boundary scene-group pairs whose representative image pair would be judged the same scene; it is not a rate over all 282,293 image pairs. (iv) The reviewers\u2019 labels are taken as the outcome under each definition, without a model of reviewer error. (v) Census strata are treated as fixed and contribute their observed rates. (vi) The population contains only pairs proposed by retrieval, so overlap that retrieval never proposed lies outside every bound."),
    ],
}


# ---------------------------------------------------------------------------
# LaTeX inline conversion
# ---------------------------------------------------------------------------
def strip_comments(s: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in s.splitlines())


def brace_arg(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{'; return (content, index after closing brace)."""
    assert s[i] == "{", s[i:i + 30]
    depth, j = 0, i
    while True:
        if s[j] == "{" and s[j - 1] != "\\":
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1


def replace_cmd(s: str, cmd: str, fn, nargs: int = 1) -> str:
    out, i = [], 0
    pat = "\\" + cmd + "{"
    while True:
        k = s.find(pat, i)
        if k < 0:
            out.append(s[i:])
            return "".join(out)
        out.append(s[i:k])
        j = k + len(cmd) + 1
        args = []
        for _ in range(nargs):
            a, j = brace_arg(s, j)
            args.append(a)
        out.append(fn(*args))
        i = j


def conv_math(m: str) -> str:
    m = m.replace("^\\ast", f"{SUP}\u2217{SUP}")
    m = m.replace("\\pm", " \u00b1 ").replace("\\times", "\u00d7").replace("\\geq", "\u2265 ")
    m = m.replace("\\leq", "\u2264").replace("\\kappa", f"{I}\u03ba{I}").replace("\\alpha", f"{I}\u03b1{I}")
    m = m.replace("-", "\u2212")
    m = re.sub(r"\^\{([^}]*)\}", lambda x: SUP + x.group(1) + SUP, m)
    m = re.sub(r"\^(\w)", lambda x: SUP + x.group(1) + SUP, m)
    m = re.sub(r"_(\w)", lambda x: SUB + x.group(1) + SUB, m)
    m = re.sub(r"\s*=\s*", " = ", m)
    m = re.sub(r"(?<![A-Za-z])([kn])(?![A-Za-z])", lambda x: I + x.group(1) + I, m)
    return m


class Refs:
    def __init__(self):
        self.order: list[str] = []

    def num(self, key: str) -> int:
        if key not in self.order:
            self.order.append(key)
        return self.order.index(key) + 1


def fmt_cites(nums: list[int]) -> str:
    nums = sorted(set(nums))
    groups, run = [], [nums[0]]
    for n in nums[1:]:
        if n == run[-1] + 1:
            run.append(n)
        else:
            groups.append(run)
            run = [n]
    groups.append(run)
    parts = []
    for g in groups:
        if len(g) >= 3:
            parts.append(f"[{g[0]}]\u2013[{g[-1]}]")
        else:
            parts.extend(f"[{n}]" for n in g)
    return ", ".join(parts)


def conv_inline(s: str, labels: dict, refs: Refs) -> str:
    s = s.strip()
    s = replace_cmd(s, "IEEEPARstart", lambda a, b: a + b, 2)
    s = s.replace("\\cleanv{}", "Clean\\_v2").replace("\\cleanv", "Clean\\_v2")
    s = s.replace("\\pp{}", NB + "pp").replace("\\pp", NB + "pp")
    s = re.sub(r"PH\{([^}]*)\}", lambda m: f"{HL}[PLACEHOLDER: {m.group(1)}]{HL}", s)
    s = re.sub(r"\$([^$]*)\$", lambda m: conv_math(m.group(1)), s)
    s = replace_cmd(s, "cite", lambda a: CITE_OPEN + fmt_cites([refs.num(k.strip()) for k in a.split(",")]) + CITE_CLOSE)
    s = replace_cmd(s, "ref", lambda a: labels[a])
    s = replace_cmd(s, "emph", lambda a: I + a + I)
    s = replace_cmd(s, "textbf", lambda a: B + a + B)
    s = replace_cmd(s, "texttt", lambda a: a)
    s = replace_cmd(s, "multicolumn", lambda a, b, c: c, 3)
    s = s.replace("\\footnotesize", "").replace("\\quad", " ")
    s = s.replace("vs.\\ ", "vs. ").replace("al.\\ ", "al. ")
    s = s.replace("\\%", "%").replace("\\_", "_").replace("\\&", "&").replace("\\,", NB)
    s = s.replace("~", NB).replace("---", "\u2014").replace("--", "\u2013")
    s = re.sub(r"[ \t\n]+", " ", s)
    s = re.sub(r" {2,}", " ", s)
    assert "\\" not in s and "{" not in s and "}" not in s, s[:200]
    return s


# ---------------------------------------------------------------------------
# docx helpers
# ---------------------------------------------------------------------------
def set_font(style_or_run, size=None, bold=None, italic=None):
    f = style_or_run.font
    f.name = FONT
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    el = style_or_run.element
    rpr = el.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), FONT)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(a)) is not None:
            del rfonts.attrib[qn(a)]


def add_runs(par, markup: str, size=None):
    state = {"b": False, "i": False, "sup": False, "sub": False, "hl": False}
    buf: list[str] = []

    def flush():
        if not buf:
            return
        r = par.add_run("".join(buf))
        r.bold = state["b"] or None
        r.italic = state["i"] or None
        if state["sup"]:
            r.font.superscript = True
        if state["sub"]:
            r.font.subscript = True
        if state["hl"]:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            r.bold = True
        if size:
            r.font.size = Pt(size)
        buf.clear()

    toggles = {B: "b", I: "i", SUP: "sup", SUB: "sub", HL: "hl"}
    for ch in markup:
        if ch in toggles:
            flush()
            state[toggles[ch]] = not state[toggles[ch]]
        elif ch in (CITE_OPEN, CITE_CLOSE):
            continue
        elif ch == LINEBREAK:
            flush()
            r = par.add_run()
            r.add_break(WD_BREAK.LINE)
        else:
            buf.append(ch)
    flush()
    assert not any(state.values()), markup[:120]


def body_par(doc, markup, style="Normal", indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if HL in markup else align
    if indent and style == "Normal":
        p.paragraph_format.first_line_indent = Cm(0.75)
    add_runs(p, markup)
    return p


def equation(doc, n: int):
    """Display equation: borderless 3-column table [spacer | equation | (n)]."""
    t = doc.add_table(rows=1, cols=3)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    no_table_borders(t)
    widths = [Cm(1.6), Cm(TEXT_W_CM - 3.2), Cm(1.6)]
    for c, w in zip(t.rows[0].cells, widths):
        c.width = w
        c.vertical_alignment = 1  # center
        c.paragraphs[0].paragraph_format.first_line_indent = Cm(0)
        c.paragraphs[0].paragraph_format.space_before = Pt(4)
        c.paragraphs[0].paragraph_format.space_after = Pt(4)
    mid = t.rows[0].cells[1].paragraphs[0]
    mid.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # An m:oMath that is the only content of its paragraph is laid out in display mode.
    mid._p.append(parse_xml(omath(EQUATIONS[n])))
    right = t.rows[0].cells[2].paragraphs[0]
    right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    right.add_run(f"({n})")
    return t


_ORDER = {
    "pPr": "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs "
           "suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd "
           "snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment "
           "textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange",
    "rPr": "rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid "
           "vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl cs "
           "em lang eastAsianLayout specVanish oMath",
    "tblPr": "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing "
             "tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription",
    "tcPr": "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark",
    "sectPr": "headerReference footerReference footnotePr endnotePr type pgSz pgMar paperSrc pgBorders lnNumType "
              "pgNumType cols formProt vAlign noEndnote titlePg textDirection bidi rtlGutter docGrid printerSettings "
              "sectPrChange",
}


def normalize_order(root) -> None:
    """Sort the children of property elements into the order the OOXML schema requires."""
    for tag, seq in _ORDER.items():
        rank = {qn("w:" + n): i for i, n in enumerate(seq.split())}
        for el in root.iter(qn("w:" + tag)):
            kids = list(el)
            # property children are singletons (except header/footer references): keep the last one
            last = {}
            for k in kids:
                key = k.tag if k.tag not in (qn("w:headerReference"), qn("w:footerReference")) else id(k)
                last[key] = k
            keep = [k for k in kids if last.get(k.tag, k) is k or k.tag in (qn("w:headerReference"), qn("w:footerReference"))]
            keep.sort(key=lambda k: rank.get(k.tag, len(rank)))
            for k in kids:
                el.remove(k)
            for k in keep:
                el.append(k)


def cell_border(cell, **edges):
    tcpr = cell._tc.get_or_add_tcPr()
    borders = tcpr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcpr.append(borders)
    for edge, sz in edges.items():
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)


def no_table_borders(table):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblpr.append(borders)


def caption(doc, label: str, markup: str, before: bool):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_together = True
    if not before:
        p.paragraph_format.space_after = Pt(12)
    if before:
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_before = Pt(10)
    add_runs(p, f"{B}{label}.{B} " + markup)
    return p


# ---------------------------------------------------------------------------
# Table parsing and building
# ---------------------------------------------------------------------------
def parse_tabular(env: str):
    spec = re.search(r"\\begin\{tabular\}\{([^}]*)\}", env).group(1)
    aligns = [c for c in spec if c in "lcr"]
    body = env.split("\\toprule", 1)[1].split("\\end{tabular}", 1)[0]
    body, _, after = body.partition("\\bottomrule")
    rows, rule_before = [], False
    for chunk in re.split(r"\\\\", body):
        chunk = chunk.strip()
        while chunk.startswith("\\midrule"):
            rule_before = True
            chunk = chunk[len("\\midrule"):].strip()
        if not chunk:
            continue
        cells = []
        for c in split_cells(chunk):
            c = c.strip()
            m = re.match(r"\\multicolumn\{(\d+)\}\{(\w)\}", c)
            span = int(m.group(1)) if m else 1
            cells.append((c, span))
        rows.append({"cells": cells, "rule": rule_before})
        rule_before = False
    note = after.replace("\\\\", "").strip()
    return aligns, rows, note


def split_cells(chunk: str) -> list[str]:
    out, depth, cur = [], 0, []
    for ch in chunk:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == "&" and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def build_table(doc, env: str, number: int, labels, refs, font_size=10, split_brackets=False, col_cm=None):
    cap = conv_inline(re.search(r"\\caption\{(.*?)\}\n", env, re.S).group(1), labels, refs)
    caption(doc, f"Table {number}", cap, before=True)
    aligns, rows, note = parse_tabular(env)
    ncol = len(aligns)
    table = doc.add_table(rows=len(rows), cols=ncol)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    no_table_borders(table)
    # widths from content length
    lens = [4] * ncol
    conv_rows = []
    for r in rows:
        conv = []
        col = 0
        for raw, span in r["cells"]:
            txt = conv_inline(raw, labels, refs)
            if split_brackets:
                txt = re.sub(r"\[([^\]]*)\]", lambda m: "[" + m.group(1).replace(" ", NB) + "]", txt)
                txt = txt.replace(" [", LINEBREAK + "[").replace("-", "‑").replace(" ± ", NB + "±" + NB)
            conv.append((txt, span, col))
            if span == 1:
                visible = re.sub(r"[\x01-\x0b]", "", txt.split(LINEBREAK)[0])
                lens[col] = max(lens[col], len(visible))
            col += span
        conv_rows.append(conv)
    if col_cm:  # tight cell margins for the wide table
        mar = OxmlElement("w:tblCellMar")
        for side in ("left", "right"):
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:w"), "45")
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        table._tbl.tblPr.append(mar)
        assert len(col_cm) == ncol and abs(sum(col_cm) - TEXT_W_CM) < 0.05
        widths = [Cm(w) for w in col_cm]
    else:
        total = sum(lens)
        widths = [Cm(TEXT_W_CM * w / total) for w in lens]
    for ri, (r, conv) in enumerate(zip(rows, conv_rows)):
        trow = table.rows[ri]
        trow.allow_break_across_pages = False if hasattr(trow, "allow_break_across_pages") else None
        for txt, span, col in conv:
            cell = trow.cells[col]
            if span > 1:
                cell = cell.merge(trow.cells[col + span - 1])
            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True
            a = aligns[col] if span == 1 else "l"
            p.alignment = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER,
                           "r": WD_ALIGN_PARAGRAPH.RIGHT}[a]
            if ri == 0:
                txt = f"{B}{txt}{B}"
            add_runs(p, txt, size=font_size)
    # booktabs rules
    def unique_cells(row):
        seen, out = set(), []
        for c in row.cells:
            if id(c._tc) not in seen:
                seen.add(id(c._tc))
                out.append(c)
        return out

    nrows = len(rows)
    for ri, r in enumerate(rows):
        edges = {}
        if ri == 0 or r["rule"]:
            edges["top"] = 12 if ri == 0 else 6
        if ri == 0:
            edges["bottom"] = 6
        if ri == nrows - 1:
            edges["bottom"] = 12
        if edges:
            for c in unique_cells(table.rows[ri]):
                cell_border(c, **edges)
    # column grid and cell widths (merged cells get the sum of their columns)
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w.twips)))
    for row in table.rows:
        col = 0
        for tc in row._tr.findall(qn("w:tc")):
            span_el = tc.tcPr.find(qn("w:gridSpan")) if tc.tcPr is not None else None
            span = int(span_el.get(qn("w:val"))) if span_el is not None else 1
            tc.width = Cm(sum(w.cm for w in widths[col:col + span]))
            col += span
    if note:
        p = doc.add_paragraph(style="Normal")
        p.paragraph_format.first_line_indent = Cm(0)
        add_runs(p, conv_inline(note, labels, refs), size=9)
    else:
        doc.add_paragraph(style="Normal").paragraph_format.space_after = Pt(0)
    return table


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def setup_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2.54))
    st = doc.styles
    normal = st["Normal"]
    set_font(normal, 12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    for name, size, before, after in (("Heading 1", 14, 18, 6), ("Heading 2", 12, 12, 4), ("Title", 16, 0, 12)):
        s = st[name]
        set_font(s, size, bold=True, italic=False)
        s.font.color.rgb = RGBColor(0, 0, 0)
        pf = s.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.keep_with_next = True
        pf.line_spacing = 1.15
        pf.first_line_indent = Cm(0)
    st["Title"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # remove the Title style's bottom border from the default template
    ppr = st["Title"].element.get_or_add_pPr()
    for b in ppr.findall(qn("w:pBdr")):
        ppr.remove(b)
    cap = st["Caption"]
    set_font(cap, 10, bold=False, italic=False)
    cap.font.color.rgb = RGBColor(0, 0, 0)
    cap.paragraph_format.line_spacing = 1.0
    cap.paragraph_format.space_after = Pt(4)
    for name in ("List Number", "List Bullet"):
        set_font(st[name], 12)
        st[name].paragraph_format.line_spacing = 1.5
        st[name].paragraph_format.space_after = Pt(4)
    # footer page number
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    set_font(run, 10)
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("Leakage-Aware Re-Benchmarking of Small-UAV Detection \u2014 manuscript draft for supervisor review")
    set_font(hr, 9, italic=True)
    return doc


def scan_labels(body: str) -> dict:
    labels, s1, s2, last, tabn = {}, 0, 0, None, 0
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("\\section{"):
            s1, s2, last = s1 + 1, 0, str(s1 + 1)
        elif line.startswith("\\subsection{"):
            s2 += 1
            last = f"{s1}.{s2}"
        elif line.startswith("\\begin{table"):
            tabn += 1
            last = str(tabn)
        elif line.startswith("\\label{"):
            labels[line[7:-1]] = last
    labels["fig:pipeline"] = "1"
    return labels


def main():
    src = (LATEX / "main.tex").read_text(encoding="utf-8")
    for old, new in EDITS:
        assert src.count(old) == 1, f"edit target not unique/found: {old[:60]}"
        src = src.replace(old, new)
    src = strip_comments(src)
    figcap = re.search(r"\\caption\{(.*?)\}\n\\label\{fig:pipeline\}",
                       (LATEX / "fig_pipeline.tex").read_text(encoding="utf-8"), re.S).group(1)

    title = re.search(r"\\title\{(.*?)\}\n", src).group(1)
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", src, re.S).group(1)
    keywords = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", src, re.S).group(1)
    thanks = [brace_arg(src, m.end() - 1)[0] for m in re.finditer(r"\\thanks\{", src)]
    body = src.split("\\end{IEEEkeywords}", 1)[1].split("\\bibliographystyle", 1)[0]
    labels = scan_labels(body)
    refs = Refs()

    doc = setup_document()
    # ---- title page block ----
    doc.add_paragraph(conv_inline(title, labels, refs), style="Title")
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(p, f"{B}Eng. Basel Mamdouh Morsi Arafat{B}{SUP}1,\u2217{SUP}"
                f"  {HL}[PLACEHOLDER: co-authors, if any, and their order]{HL}")
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(p, f"{SUP}1{SUP}Mansoura University, Mansoura, Egypt  {HL}[PLACEHOLDER: faculty / department]{HL}")
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_runs(p, f"{SUP}\u2217{SUP}" + conv_inline(thanks[1], labels, refs)
             + f"  {HL}[PLACEHOLDER: ORCID iD]{HL}")
    # ---- abstract and keywords ----
    doc.add_paragraph("Abstract", style="Heading 1")
    body_par(doc, conv_inline(abstract, labels, refs), indent=False)
    p = doc.add_paragraph(style="Normal")
    add_runs(p, f"{B}Keywords:{B} " + conv_inline(keywords, labels, refs))

    # ---- body ----
    s1 = s2 = 0
    tabn = 0
    lines = body.splitlines()
    i = 0
    para: list[str] = []

    def flush_para():
        nonlocal para
        text = " ".join(x.strip() for x in para).strip()
        para = []
        if not text:
            return
        body_par(doc, conv_inline(text, labels, refs))
        for key, items in INSERTS.items():
            if text.startswith(key):
                INSERTS_DONE.add(key)
                for kind, val in items:
                    if kind == "eq":
                        equation(doc, val)
                    else:
                        body_par(doc, val, indent=(kind == "p"))

    while i < len(lines):
        line = lines[i].strip()
        if not line:
            flush_para()
        elif line.startswith("\\section*{"):
            flush_para()
            doc.add_paragraph(conv_inline(line[10:-1], labels, refs), style="Heading 1")
        elif line.startswith("\\section{"):
            flush_para()
            s1, s2 = s1 + 1, 0
            doc.add_paragraph(f"{s1}.  " + conv_inline(line[9:-1], labels, refs), style="Heading 1")
        elif line.startswith("\\subsection{"):
            flush_para()
            s2 += 1
            doc.add_paragraph(f"{s1}.{s2}  " + conv_inline(line[12:-1], labels, refs), style="Heading 2")
        elif line.startswith("\\label{"):
            pass
        elif line.startswith("\\input{fig_pipeline}"):
            flush_para()
            p = doc.add_paragraph(style="Normal")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(FIG), width=Cm(TEXT_W_CM))
            caption(doc, "Fig. 1", conv_inline(figcap, labels, refs), before=False)
        elif line.startswith("\\begin{enumerate}") or line.startswith("\\begin{itemize}"):
            flush_para()
            style = "List Number" if "enumerate" in line else "List Bullet"
            env_end = "\\end{enumerate}" if "enumerate" in line else "\\end{itemize}"
            items, cur = [], None
            i += 1
            while not lines[i].strip().startswith(env_end):
                t = lines[i].strip()
                if t.startswith("\\item"):
                    if cur is not None:
                        items.append(cur)
                    cur = t[5:].strip()
                elif t:
                    cur += " " + t
                i += 1
            items.append(cur)
            for it_ in items:
                p = doc.add_paragraph(style=style)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                add_runs(p, conv_inline(it_, labels, refs))
        elif line.startswith("\\begin{table"):
            flush_para()
            env = []
            while not lines[i].strip().startswith("\\end{table"):
                env.append(lines[i])
                i += 1
            env = "\n".join(env)
            tabn += 1
            label = re.search(r"\\label\{(.*?)\}", env).group(1)
            build_table(doc, env, tabn, labels, refs,
                        font_size=8.5 if label == "tab:test" else 10,
                        split_brackets=(label == "tab:test"),
                        col_cm=[1.75, 2.15, 2.15, 2.0, 2.0, 2.15, 1.85, 1.85] if label == "tab:test" else None)
        elif line.startswith("\\begin{") or line.startswith("\\end{"):
            pass
        else:
            para.append(line)
        i += 1
    flush_para()
    assert INSERTS_DONE == set(INSERTS), INSERTS_DONE

    # ---- funding placeholder (after Acknowledgment) ----
    doc.add_paragraph("Funding", style="Heading 1")
    body_par(doc, f"{HL}[PLACEHOLDER: funding statement, or \u201cThis research received no external funding.\u201d]{HL}", indent=False)

    # ---- references ----
    assert set(refs.order) == set(REFS), (set(REFS) - set(refs.order), set(refs.order) - set(REFS))
    doc.add_paragraph("References", style="Heading 1")
    for n, key in enumerate(refs.order, 1):
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.line_spacing = 1.15
        pf.space_after = Pt(3)
        pf.left_indent = Cm(0.9)
        pf.first_line_indent = Cm(-0.9)
        pf.tab_stops.add_tab_stop(Cm(0.9))
        add_runs(p, f"[{n}]\t" + REFS[key], size=11)
    doc.core_properties.title = conv_inline(title, labels, refs)
    doc.core_properties.author = "Basel Mamdouh Morsi Arafat"
    # Word 2013+ layout (no "Compatibility Mode")
    settings = doc.settings.element
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat")
        settings.append(compat)
    for cs in compat.findall(qn("w:compatSetting")):
        compat.remove(cs)
    cs = OxmlElement("w:compatSetting")
    for k, val in (("w:name", "compatibilityMode"), ("w:uri", "http://schemas.microsoft.com/office/word"), ("w:val", "15")):
        cs.set(qn(k), val)
    compat.append(cs)
    for part in (doc.element, doc.styles.element, doc.sections[0].header._element, doc.sections[0].footer._element):
        normalize_order(part)
    doc.save(OUT)
    (HERE / "citation_order.txt").write_text("\n".join(f"[{n}] {k}" for n, k in enumerate(refs.order, 1)) + "\n",
                                             encoding="utf-8")
    print(OUT, "references:", len(refs.order), "tables:", tabn)


INSERTS_DONE: set = set()

if __name__ == "__main__":
    main()
