"""Career readiness = weighted resume-to-posting alignment. NOT a hiring probability."""
from dataclasses import dataclass

from . import pipeline as pl
from .company_jobs import load_metadata
from .gaps import analyse_gaps

DEFAULT_WEIGHTS = {"must": 2, "nice": 1}
DEFAULT_CREDIT = {"strong": 1.0, "partial": 0.5, "missing": 0.0}


@dataclass
class Readiness:
    posting: object
    result: object
    gaps: list
    score: float
    weights: dict
    credit: dict

    def count(self, status):
        return sum(g.status == status for g in self.gaps)

    def explanation(self):
        return (f"{self.count('strong')} strong, {self.count('partial')} partial and "
                f"{self.count('missing')} missing of {len(self.gaps)} requirements. "
                f"Weights: must {self.weights['must']}, preferred {self.weights['nice']}. "
                f"Credit: strong {self.credit['strong']}, partial {self.credit['partial']}, "
                f"missing {self.credit['missing']}.")

    def skill_assessment(self):
        """Skills named in the posting, grouped by how the resume backs them."""
        out = {"strong": [], "partial": [], "missing": []}
        for req in self.result.jd.requirements:
            for group in req.skill_groups:
                records = [r for r in (self.result.profile.get_skill(n) for n in group) if r]
                status = ("missing" if not records else "strong"
                          if any(r.strength == "demonstrated" for r in records) else "partial")
                name = " / ".join(group)
                if name not in out[status]:
                    out[status].append(name)
        return out


def score(gaps, weights=None, credit=None):
    weights, credit = weights or DEFAULT_WEIGHTS, credit or DEFAULT_CREDIT
    total = sum(weights[g.priority] for g in gaps)
    if not total:
        return 0.0
    return round(100 * sum(weights[g.priority] * credit[g.status] for g in gaps) / total, 1)


def assess(resume_bytes, filename, posting, matcher=None, meta=None):
    cfg = (meta or load_metadata()).get("scoring", {})
    weights = {**DEFAULT_WEIGHTS, **cfg.get("importance_weights", {})}
    credit = {**DEFAULT_CREDIT, **cfg.get("status_credit", {})}
    result = pl.analyze(resume_bytes, filename, posting.body, matcher)
    gaps = analyse_gaps(result.matches, result.profile, result.matcher_name)
    return Readiness(posting, result, gaps, score(gaps, weights, credit), weights, credit)
