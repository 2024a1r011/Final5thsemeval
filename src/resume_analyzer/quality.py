"""Step 9: transparent resume quality rubric, four checks of 25 points each.
Weights and cut-offs are hand-chosen, not validated against human ratings."""
import re
from dataclasses import dataclass

_VERBS = set("""built developed designed implemented created led improved reduced increased automated
deployed optimised optimized analysed analyzed wrote tested managed integrated migrated trained
launched delivered maintained configured collaborated""".split())
_METRIC = re.compile(r"\d+(?:\.\d+)?\s*(?:%|x\b|ms\b|users|requests|records|hours|seconds)|\b\d+\+",
                     re.I)
_CORE = ("education", "experience", "projects", "skills")


@dataclass
class Check:
    name: str
    score: float
    reason: str


def assess(sentences):
    present = {s.section for s in sentences}
    missing = [c for c in _CORE if c not in present]
    bullets = [s.text for s in sentences
               if s.kind == "bullet" and s.section in ("experience", "projects")]
    n = len(bullets)
    verbs = sum(b.split()[0].lower().strip(",.:") in _VERBS for b in bullets if b.split())
    nums = sum(bool(_METRIC.search(b)) for b in bullets)
    words = sum(len(s.text.split()) for s in sentences)
    long_ones = sum(len(b.split()) > 30 for b in bullets)
    length = 15 if 120 <= words <= 900 else 7
    clarity = 10 * (1 - long_ones / n) if n else 0
    return [
        Check("Section completeness", round(25 * (4 - len(missing)) / 4, 1),
              "Missing: " + ", ".join(missing) if missing else "All core sections found"),
        Check("Action verbs", round(25 * verbs / n, 1) if n else 0.0,
              f"{verbs} of {n} experience/project bullets start with a listed action verb"),
        Check("Measurable results", round(25 * min(1, 2 * nums / n), 1) if n else 0.0,
              f"{nums} of {n} bullets contain a measurable figure (full marks at half)"),
        Check("Length and clarity", round(length + clarity, 1),
              f"{words} words, {long_ones} bullets over 30 words"),
    ]


def total(checks):
    return round(sum(c.score for c in checks), 1)
