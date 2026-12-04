"""Step 10: explainable report with template-based recommendations (no LLM)."""
from .gaps import analyse_gaps, fit_score
from .quality import assess, total

_TIPS = {"Section completeness": "Add the missing sections",
         "Action verbs": "Start bullets with verbs such as Built, Reduced or Designed",
         "Measurable results": "Add real figures (time saved, users, accuracy) to bullets",
         "Length and clarity": "Adjust the length and keep bullets under 30 words"}


def build_report(result):
    """Takes a pipeline.AnalysisResult and returns a plain dict."""
    gaps = analyse_gaps(result.matches, result.profile, result.matcher_name)
    checks = assess(result.sentences)
    recs = []
    for g in sorted(gaps, key=lambda g: g.priority != "must"):
        if g.status != "strong":
            verb = "Show evidence for" if g.status == "missing" else "Strengthen"
            recs.append(f"[{g.priority}] {verb} \"{g.requirement}\" ({'; '.join(g.reasons)}). "
                        "Only add what you have really done.")
    recs += [f"{_TIPS[c.name]}: {c.reason}." for c in checks if c.score < 18]
    return {"gaps": gaps, "checks": checks, "fit": fit_score(gaps), "quality": total(checks),
            "recommendations": recs}


def to_markdown(result, report=None):
    r = report or build_report(result)
    out = [f"# Resume report: {result.profile.name or 'Candidate'} vs {result.jd.title or 'Job'}",
           f"Matcher: {result.matcher_name}", "",
           f"- Job fit: **{r['fit']}/100**", f"- Resume quality: **{r['quality']}/100**",
           "", "## Quality rubric"]
    out += [f"- {c.name}: {c.score}/25. {c.reason}" for c in r["checks"]]
    out += ["", "## Requirements"]
    for g in r["gaps"]:
        out.append(f"- **{g.status.upper()}** [{g.priority}] {g.requirement}")
        out += [f"  - {x}" for x in g.reasons] + [f"  - Evidence: {x}" for x in g.evidence]
    out += ["", "## Recommendations"] + [f"- {x}" for x in r["recommendations"]]
    return "\n".join(out) + "\n"
