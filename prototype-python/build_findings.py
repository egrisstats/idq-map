"""
What cognitive testing found: the findings page (a mock-up).

WHAT THIS PAGE IS
The 19 identification questions as they were tested in Kenya (Kakuma) and
Nigeria (Benue), a first read of the first Rwanda (Mahama) session and of the
first Brazil (Foz do Iguacu) session, the wording changes drafted from that testing, and the
evidence behind each change. It is a MOCK-UP: the proposed wording has not been
reviewed by the cognitive testing specialist and has not been tested, and the
Nigeria findings are an AI draft from machine transcripts. The page says so in
its first lines and must keep saying so until that review has happened.

WHY IT HAS NO DATA STEP
Unlike the other pages, nothing here is computed from the source databases. The
content is the charting of the interviews, already reduced to notes and counts
and carried inside findings_page.html. That file was drafted as a stand-alone
page and is kept whole, so a copy edit is made there and this script only
dresses it in the shared EGRISS layer.

WHAT MUST NOT GO INTO findings_page.html
No recording or respondent identifiers (the page numbers interviews in its own
order), no interviewer names, and no record-level rows from licensed microdata.
check() refuses to build if an identifier pattern turns up.

    python3 build_findings.py            # writes outputs/idq_testing_findings.html
"""
import re
import sys
from pathlib import Path

import egriss_theme as EG

HERE = Path(__file__).resolve().parent
SRC = HERE / "findings_page.html"
NAME = "idq_testing_findings.html"

ID_PATTERNS = r"\b(?:EN|SW|FR|RW|AR)_[0-9a-f]{6,}\b|\bO[CD]\d\d\b|\bUS\d\d\b|\bGO\d\d\b|\bRW\d\d\b|\bBRS?\d\d\b"


def check(html):
    found = sorted(set(re.findall(ID_PATTERNS, html)))
    if found:
        raise SystemExit("REFUSING to build %s: interview identifiers in the page: %s"
                         % (NAME, ", ".join(found[:5])))


def render():
    page = SRC.read_text(encoding="utf-8")
    check(page)
    return (page
            .replace("__EGRISSFONTS__", EG.FONTS)
            .replace("__EGRISSTOKENS__", EG.TOKENS)
            .replace("__EGRISSBASE__", EG.BASE)
            .replace("__EGRISSMAST__", EG.masthead(
                here="findings.html",
                eyebrow="Testing · Mock-up",
                title="How the questions held up in testing",
                lede="All 19 questions of the module, in 8 blocks and in the order they were "
                     "asked. Each shows the wording that was tested in Kenya, Nigeria, Rwanda and Brazil, the "
                     "changes drafted from testing, and the evidence for them. Numbers are "
                     "small: they show where to look, not how often it would happen in a survey."))
            .replace("__EGRISSFOOT__", EG.sitefoot(
                "A mock-up for the task team. The proposed wording is a first draft, not "
                "reviewed and not tested &middot; "
                '<a href="questions.html">build a questionnaire</a>')))


def main():
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
    else:
        from paths import OUT
        out = OUT / NAME
    out.write_text(render(), encoding="utf-8")
    print("wrote %s (%.2f MB)" % (out, out.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
