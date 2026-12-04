"""At-a-glance dashboard as one HTML string. Shows only values the pipeline computes."""
from html import escape

from .pipeline import format_duration
from .quality import _METRIC, _VERBS

_COL = {"strong": "#22b982", "partial": "#e7a93b", "missing": "#c93b55"}
_CSS = """<style>
.rd{color:#e8ecf3;font-family:sans-serif}
.rd .row{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px}
.rd .card{background:#222a38;border:1px solid #333d4f;border-radius:10px;padding:16px;flex:1;min-width:280px}
.rd h4{margin:0 0 10px;padding:0;color:#e8ecf3;font-size:17px}
.rd .big{font-size:30px;font-weight:700}
.rd .chip{display:inline-block;background:#313b4d;border-radius:12px;padding:3px 10px;margin:3px;font-size:13px}
.rd .bar{background:#3a4456;border-radius:4px;height:7px;margin:4px 0 12px}
.rd .bar div{height:7px;border-radius:4px}
.rd .item{display:flex;gap:10px;align-items:center;margin-bottom:6px;font-size:13px}
.rd .tag{border-radius:4px;padding:2px 0;width:66px;min-width:66px;text-align:center;color:#101520;font-weight:700}
.rd .small{color:#9aa6ba;font-size:12px}
</style>"""


def _bar(label, fraction, color, note):
    return (f'<div>{escape(label)} <span class="small">{escape(note)}</span></div>'
            f'<div class="bar"><div style="width:{100 * fraction:.0f}%;background:{color}"></div></div>')


def _gauge(value):
    return ('<svg width="170" height="95" viewBox="0 0 170 95">'
            '<path d="M15 85 A70 70 0 0 1 155 85" fill="none" stroke="#3a4456" stroke-width="22"/>'
            '<path d="M15 85 A70 70 0 0 1 155 85" fill="none" stroke="#22b982" stroke-width="22" '
            f'pathLength="100" stroke-dasharray="{value:.1f} 100"/></svg>')


def weak_bullets(sentences, limit=5):
    out = []
    for s in sentences:
        if s.kind != "bullet" or s.section not in ("experience", "projects") or not s.text.split():
            continue
        issues = []
        if s.text.split()[0].lower().strip(",.:") not in _VERBS:
            issues.append("start with an action verb")
        if not _METRIC.search(s.text):
            issues.append("add a real measurable result")
        if issues:
            out.append((s.text, " and ".join(issues)))
    return sorted(out, key=lambda x: -len(x[1]))[:limit]


def render(result, report):
    prof, jd = result.profile, result.jd
    top = ", ".join(s.skill for s in sorted(
        prof.skills, key=lambda s: s.strength != "demonstrated")[:4]) or "none found"
    chips = "".join(f'<span class="chip">{escape(c)}</span>' for c in (
        f"Experience: {format_duration(prof.total_experience_months)}",
        f"Degree: {prof.highest_degree or 'not found'}", f"Top skills: {top}"))
    head = (f'<div class="row"><div class="card">{_gauge(report["fit"])}</div>'
            f'<div class="card"><div class="big">Job fit: <span style="color:#22b982">{report["fit"]:.0f}%</span></div>'
            f'<div>{escape(prof.name or "Candidate")} vs {escape(jd.title or "Job")}</div>{chips}</div></div>')
    gaps = report["gaps"]
    grid = "".join(
        f'<div class="item"><span class="tag" style="background:{_COL[g.status]}">{g.status}</span>'
        f'<span>{escape(g.requirement)} <span class="small">({g.priority})</span></span></div>' for g in gaps)
    n = max(len(gaps), 1)
    summary = "".join(_bar(k.title(), sum(g.status == k for g in gaps) / n, c,
                           f"{sum(g.status == k for g in gaps)} of {len(gaps)}") for k, c in _COL.items())
    quality = "".join(_bar(c.name, c.score / 25, "#22b982" if c.score >= 18 else "#e7a93b",
                           f"{c.score:g}/25") for c in report["checks"])
    ns = max(len(prof.skills), 1)
    backing = "".join(
        _bar(k.title(), sum(s.strength == k for s in prof.skills) / ns, c,
             f"{sum(s.strength == k for s in prof.skills)} skills")
        for k, c in (("demonstrated", "#22b982"), ("supported", "#5b8def"), ("claimed", "#e7a93b")))
    weak = "".join(f'<div style="margin-bottom:10px">• {escape(t)}<div class="small">Suggestion: {escape(i)}</div></div>'
                   for t, i in weak_bullets(result.sentences)) or "No weak bullets found by these checks."
    html = (f'{_CSS}<div class="rd">{head}'
            f'<div class="row"><div class="card" style="flex:2"><h4>Skill gap map</h4>{grid}</div>'
            f'<div class="card"><h4>Requirement summary</h4>{summary}<h4>Skill evidence</h4>{backing}</div></div>'
            f'<div class="row"><div class="card" style="flex:2"><h4>Bullets to improve</h4>{weak}</div>'
            f'<div class="card"><h4>Resume quality: {report["quality"]:.0f}/100</h4>{quality}</div></div></div>')
    return html.replace("\n", "")
