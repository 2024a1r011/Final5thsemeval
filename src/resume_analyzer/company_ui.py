"""Streamlit drawing code for the Target Roles tab."""
import streamlit as st

from . import company_jobs as cj
from .career_readiness import assess
from .career_roadmap import build_roadmap
from .company_comparison import common_gaps, comparison_rows


def _chosen(value):
    return value if isinstance(value, list) else []


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def draw(resume_bytes, resume_name, matcher_loader):
    st.subheader("Target Roles")
    st.caption("Paste up to three job postings you care about. Scores show how well your resume "
               "aligns with each posting. They are not a chance of being hired.")
    selected = []
    for i in range(1, 4):
        with st.expander(f"Target role {i}", expanded=i == 1):
            company = _text(st.text_input("Company name", key=f"tr_company{i}"))
            role = _text(st.text_input("Role name", key=f"tr_role{i}"))
            text = _text(st.text_area("Job posting (use Responsibilities / Requirements / "
                                      "Preferred Skills headings)", key=f"tr_text{i}"))
        if text:
            try:
                selected.append(cj.custom_posting(text, company or f"Target {i}",
                                                  role or "Role"))
            except ValueError as exc:
                st.warning(f"Target role {i}: {exc}")

    demo = st.checkbox("Show synthetic demo postings (not real jobs)", value=False,
                       key="dc_demo") is True
    postings, errors = cj.load_postings(include_synthetic=demo)
    for e in errors:
        st.warning("Could not load " + e)
    if postings:
        labels = {p.label: p for p in postings}
        wanted = _chosen(st.multiselect("Demo and saved postings", list(labels),
                                        key="dc_postings"))
        selected += [labels[x] for x in wanted if x in labels]
    if not selected:
        st.info("Paste a job posting or select a demo posting to see your readiness.")
        return
    try:
        matcher = matcher_loader()
        results = [assess(resume_bytes, resume_name, p, matcher) for p in selected]
    except Exception as exc:
        st.error(f"Could not assess the postings: {exc}")
        return

    view = st.radio("View", ["Career readiness", "Company comparison", "Roadmap"],
                    horizontal=True, key="dc_view")
    if view == "Company comparison":
        if len(results) < 2:
            st.info("Select two or more postings to compare.")
            return
        rows = comparison_rows(results)
        for r in rows:
            st.write(f"**{r['Company']} | {r['Role']}**: {r['Score']}/100")
            st.progress(r["Score"] / 100)
        st.table(rows)
        st.markdown("**Common skill gaps**")
        gaps = common_gaps(results)
        if not gaps:
            st.write("No skill gap is shared by two or more of these postings.")
        for g in gaps:
            st.write(f"- **{g['skill']}** ({g['status']}): {', '.join(g['postings'])}")
    elif view == "Roadmap":
        items = build_roadmap(results)
        if not items:
            st.success("No missing or partial requirements found for these postings.")
        for level in ("High", "Medium", "Lower"):
            group = [i for i in items if i["priority"] == level]
            if group:
                st.markdown(f"### {level} priority")
            for i in group:
                with st.expander(f"{i['skill']} ({i['status']}) | {i['why'][:90]}"):
                    st.write("**Why:** " + i["why"])
                    st.write("**Practice project:** " + i["project"])
                    st.write("**Evidence to produce:** " + i["evidence"])
    else:
        for a in results:
            p = a.posting
            st.markdown(f"## {p.company} | {p.role}")
            if p.synthetic:
                st.warning("Synthetic demo posting. Not a real job at any company.")
            for w in p.warnings:
                st.warning(w)
            if p.status in ("expired", "archived"):
                st.warning(f"This posting is marked {p.status}.")
            st.caption(f"Date copied: {p.date_copied or 'unknown'} | Source: {p.link or 'not given'}")
            st.metric("Career Readiness Score", f"{a.score:.0f} / 100")
            st.progress(a.score / 100)
            st.write(a.explanation())
            skills = a.skill_assessment()
            for col, (key, title) in zip(st.columns(3), (("strong", "Demonstrated"),
                                         ("partial", "Partly backed"), ("missing", "Missing"))):
                with col:
                    st.markdown(f"**{title}**")
                    st.write(", ".join(skills[key]) or "none")
            st.markdown("**Requirement analysis**")
            for gap, m in zip(a.gaps, a.result.matches):
                with st.expander(f"{gap.status.upper()} | {gap.priority} | {gap.requirement}"):
                    for line in gap.reasons:
                        st.write("- " + line)
                    st.caption(f"Best {a.result.matcher_name} similarity: {m.best_score:.2f}")
                    for line in gap.evidence:
                        st.info(line)
            st.caption("See the Roadmap view for what to work on. Never add skills you do not have.")
