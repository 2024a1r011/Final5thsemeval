import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
from resume_analyzer import company_jobs as cj, pipeline as pl      # noqa: E402
from resume_analyzer.career_readiness import assess, score          # noqa: E402
from resume_analyzer.career_roadmap import build_roadmap            # noqa: E402
from resume_analyzer.company_comparison import common_gaps, comparison_rows  # noqa: E402
from resume_analyzer.gaps import Gap                                # noqa: E402


def demo():
    return cj.load_postings(include_synthetic=True)[0]


def run(resume="resume_ananya.pdf"):
    data = pl.read_sample_resume(resume)
    return [assess(data, resume, p) for p in demo() if p.synthetic]


class TestCareer(unittest.TestCase):
    def test_synthetic_hidden_by_default(self):
        self.assertFalse(any(p.synthetic for p in cj.load_postings()[0]))
        self.assertEqual(sum(p.synthetic for p in demo()), 2)
        self.assertIn("Google", cj.companies([]))

    def test_parsing_keeps_priority_and_drops_metadata(self):
        p = cj.select(demo(), ["DemoCo A (synthetic)"], ["Backend Developer"])[0]
        reqs = pl.parse_job_description(p.body).requirements
        self.assertEqual({r.priority for r in reqs}, {"must", "nice"})
        self.assertNotIn("Date Copied", p.body)
        self.assertEqual(len(reqs), 6)

    def test_malformed_and_missing(self):
        with self.assertRaises(ValueError):
            cj.parse_posting("Requirements:\n- Python")
        with self.assertRaises(ValueError):
            cj.parse_posting("Company: X\nRole: Y")
        with self.assertRaises(ValueError):
            cj.custom_posting("")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "X").mkdir()
            (Path(d) / "X" / "bad.txt").write_bytes(b"\xff\xfe\x00bad")
            (Path(d) / "X" / "ok.txt").write_text(
                "Company: X\nRole: Y\nDate Copied: 2026-99-99\nRequirements:\n- Python\n")
            posts, errors = cj.load_postings(d)
        self.assertEqual((len(posts), len(errors)), (1, 1))
        self.assertTrue(posts[0].warnings)
        self.assertEqual(cj.load_postings("/does/not/exist"), ([], []))

    def test_score(self):
        gaps = [Gap("a", "must", "strong"), Gap("b", "must", "missing"), Gap("c", "nice", "partial")]
        self.assertEqual(score(gaps), 50.0)
        self.assertEqual(score([]), 0.0)

    def test_matching_and_classification(self):
        for a in run():
            self.assertEqual(len(a.gaps), len(a.result.jd.requirements))
            self.assertTrue(0 <= a.score <= 100)
            self.assertTrue({g.status for g in a.gaps} <= {"strong", "partial", "missing"})

    def test_comparison_gaps_roadmap(self):
        results = run("resume_simran.pdf")
        rows = comparison_rows(results)
        self.assertEqual(len(rows), 2)
        self.assertGreaterEqual(rows[0]["Score"], rows[1]["Score"])
        gaps = common_gaps(results)
        self.assertTrue(any("Docker" in g["skill"] for g in gaps))
        self.assertTrue(all(len(g["postings"]) >= 2 for g in gaps))
        self.assertEqual(common_gaps(results[:1]), [])
        items = build_roadmap(results)
        self.assertTrue(any(i["priority"] == "High" for i in items))

    def test_ui_with_selection(self):
        from test_app_smoke import fake_streamlit
        for view in ("Career readiness", "Company comparison", "Roadmap"):
            st = fake_streamlit()
            st.checkbox.side_effect = lambda label, *a, **k: k.get("key") == "dc_demo"
            st.multiselect.side_effect = lambda label, options, **k: list(options)
            st.radio.side_effect = lambda *a, **k: view
            with patch.dict(sys.modules, {"streamlit": st}):
                from resume_analyzer import company_ui
                company_ui.st = st
                company_ui.draw(pl.read_sample_resume("resume_ananya.pdf"), "resume_ananya.pdf",
                                lambda: None)
            st.error.assert_not_called()
            self.assertTrue(st.progress.called or st.expander.called)

    def test_ui_pasted_roles(self):
        from test_app_smoke import fake_streamlit
        text = "Requirements:\n- Strong Python.\n- Experience with Docker."
        st = fake_streamlit(pasted=text)
        st.radio.side_effect = lambda *a, **k: "Company comparison"
        with patch.dict(sys.modules, {"streamlit": st}):
            from resume_analyzer import company_ui
            company_ui.st = st
            company_ui.draw(pl.read_sample_resume("resume_ananya.pdf"), "resume_ananya.pdf",
                            lambda: None)
        st.error.assert_not_called()
        self.assertEqual(len(st.table.call_args.args[0]), 3)


if __name__ == "__main__":
    unittest.main()
