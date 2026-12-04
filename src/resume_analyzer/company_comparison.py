"""Compare several assessed postings and find skill gaps they share."""


def comparison_rows(assessments):
    return [{"Company": a.posting.company, "Role": a.posting.role, "Score": a.score,
             "Strong": a.count("strong"), "Partial": a.count("partial"),
             "Missing": a.count("missing")}
            for a in sorted(assessments, key=lambda a: -a.score)]


def skill_gaps(assessments):
    """Every posting skill (or any-of group) that is missing or not demonstrated."""
    found = {}
    for a in assessments:
        for req in a.result.jd.requirements:
            for group in req.skill_groups:
                records = [r for r in (a.result.profile.get_skill(n) for n in group) if r]
                if any(r.strength == "demonstrated" for r in records):
                    continue
                key = " / ".join(sorted(group))
                item = found.setdefault(key, {"skill": key, "postings": {}, "must": False,
                                              "status": "partial" if records else "missing",
                                              "requirements": []})
                name = f"{a.posting.company} ({a.posting.role})"
                item["postings"][id(a)] = name
                item["must"] |= req.priority == "must"
                if req.text not in item["requirements"]:
                    item["requirements"].append(req.text)
    out = [{**v, "postings": list(v["postings"].values())} for v in found.values()]
    return sorted(out, key=lambda v: (-len(v["postings"]), not v["must"], v["skill"]))


def common_gaps(assessments, min_postings=2):
    return [g for g in skill_gaps(assessments) if len(g["postings"]) >= min_postings]
