"""Template-based roadmap built only from the selected postings' gaps."""
from .company_comparison import skill_gaps

_ORDER = {"High": 0, "Medium": 1, "Lower": 2}


def _priority(must, status, n):
    if must and (status == "missing" or n > 1):
        return "High"
    if must or n > 1:
        return "Medium"
    return "Lower"


def _item(skill, must, status, postings, requirements):
    return {"priority": _priority(must, status, len(postings)), "skill": skill, "status": status,
            "count": len(postings),
            "why": f"{'Must-have' if must else 'Preferred'} in {', '.join(postings)}: "
                   f"\"{requirements[0]}\"",
            "project": f"Build or extend a small project where you actually use {skill} "
                       f"to do this: {requirements[0]}",
            "evidence": "A repository with a README, tests or a demo, and a resume bullet "
                        "written only after the work is done, saying what you did and measured."}


def build_roadmap(assessments):
    items = [_item(g["skill"], g["must"], g["status"], g["postings"], g["requirements"])
             for g in skill_gaps(assessments)]
    other = {}                      # requirements that name no known skill
    for a in assessments:
        for req, gap in zip(a.result.jd.requirements, a.gaps):
            if req.skill_groups or gap.status == "strong":
                continue
            o = other.setdefault(req.text, {"must": False, "status": gap.status, "postings": {}})
            o["must"] |= req.priority == "must"
            o["postings"][id(a)] = f"{a.posting.company} ({a.posting.role})"
    items += [_item("the requirement below", o["must"], o["status"],
                    list(o["postings"].values()), [text]) for text, o in other.items()]
    return sorted(items, key=lambda i: (_ORDER[i["priority"]], -i["count"], i["skill"]))
