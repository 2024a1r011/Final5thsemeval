import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from resume_analyzer import pipeline as pl                      # noqa: E402
from resume_analyzer.report import build_report, to_markdown    # noqa: E402


def run(name):
    return pl.analyze(pl.read_sample_resume(name), name, pl.read_sample_jd("jd_backend_engineer.txt"))


class TestReport(unittest.TestCase):
    def test_quality_bounds_and_order(self):
        a, b = build_report(run("resume_ananya.pdf")), build_report(run("resume_simran.pdf"))
        for c in a["checks"] + b["checks"]:
            self.assertTrue(0 <= c.score <= 25)
        self.assertGreater(a["quality"], b["quality"])

    def test_markdown(self):
        text = to_markdown(run("resume_rohan.pdf"))
        for heading in ("## Quality rubric", "## Requirements", "## Recommendations"):
            self.assertIn(heading, text)


if __name__ == "__main__":
    unittest.main()
