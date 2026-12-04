"""Step 8: classify each requirement as strong / partial / missing, with reasons.

Requirements naming skills, a degree or years are decided by explicit rules on the
profile. Others fall back to similarity thresholds (hand-chosen, not calibrated).
"""
from dataclasses import dataclass, field
from typing import List

# matcher name -> (partial, strong)
THRESHOLDS = {"tfidf": (0.10, 0.30), "embedding": (0.35, 0.55)}
_DEGREES = ["secondary", "diploma", "bachelor", "master", "phd"]
_POINTS = {"missing": 0.0, "partial": 0.5, "strong": 1.0}


@dataclass
class Gap:
    requirement: str
    priority: str
    status: str
    reasons: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)


def classify(match, profile, matcher_name="tfidf") -> Gap:
    r = match.requirement
    verdicts, reasons, evidence = [], [], []
    for group in r.skill_groups:
        records = [x for x in (profile.get_skill(n) for n in group) if x]
        if not records:
            verdicts.append("missing")
            reasons.append(f"{' or '.join(group)}: not found on the resume")
            continue
        best = next((x for x in records if x.strength == "demonstrated"), records[0])
        verdicts.append("strong" if best.strength == "demonstrated" else "partial")
        reasons.append(f"{best.skill}: {best.strength}")
        mention = next((m for m in best.mentions if m.section in ("experience", "projects")),
                       best.mentions[0] if best.mentions else None)
        if mention:
            evidence.append(mention.text)
    if r.degree_level in _DEGREES:
        have = profile.highest_degree
        ok = have in _DEGREES and _DEGREES.index(have) >= _DEGREES.index(r.degree_level)
        verdicts.append("strong" if ok else "missing")
        reasons.append(f"Degree needed: {r.degree_level}; found: {have or 'none'} "
                       "(field of study is not checked)")
        if ok:
            evidence += [e.text for e in profile.education if e.level == have][:1]
    if r.min_years:
        years = profile.total_experience_months / 12
        verdicts.append("strong" if years >= r.min_years else "partial" if years else "missing")
        reasons.append(f"Years needed: {r.min_years:g}; found about {years:.1f} "
                       "(total experience, not per skill)")
    if verdicts:
        if all(v == "strong" for v in verdicts):
            status = "strong"
        elif all(v == "missing" for v in verdicts):
            status = "missing"
        else:
            status = "partial"
    else:
        low, high = THRESHOLDS.get(matcher_name, THRESHOLDS["tfidf"])
        score = match.best_score
        status = "strong" if score >= high else "partial" if score >= low else "missing"
        reasons.append(f"Judged on text similarity only ({score:.2f}); please check")
    if not evidence and status != "missing":
        evidence = [e.text for e in match.evidence[:1]]
    return Gap(r.text, r.priority, status, reasons, list(dict.fromkeys(evidence)))


def analyse_gaps(matches, profile, matcher_name="tfidf") -> List[Gap]:
    return [classify(m, profile, matcher_name) for m in matches]


def fit_score(gaps) -> float:
    """0-100. Must-have weight 2, nice-to-have 1; strong 1, partial 0.5, missing 0."""
    if not gaps:
        return 0.0
    weights = [2 if g.priority == "must" else 1 for g in gaps]
    return round(100 * sum(w * _POINTS[g.status] for w, g in zip(weights, gaps)) / sum(weights), 1)
