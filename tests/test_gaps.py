import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from resume_analyzer import pipeline as pl                         # noqa: E402
from resume_analyzer.gaps import Gap, analyse_gaps, fit_score      # noqa: E402
from resume_analyzer.matching import EmbeddingMatcher              # noqa: E402


def run(resume, matcher=None):
    return pl.analyze(pl.read_sample_resume(resume), resume,
                      pl.read_sample_jd("jd_backend_engineer.txt"), matcher)


def fake_encoder(texts):       # stand-in: tests plumbing, not model quality
    return np.array([[len(t), t.count("a") + 1, t.count("e") + 1] for t in texts])


class TestGaps(unittest.TestCase):
    def test_one_gap_per_requirement(self):
        r = run("resume_ananya.pdf")
        gaps = analyse_gaps(r.matches, r.profile)
        self.assertEqual(len(gaps), len(r.jd.requirements))
        self.assertTrue(all(g.status in ("strong", "partial", "missing") and g.reasons for g in gaps))

    def test_stronger_resume_scores_higher(self):
        a, b = run("resume_ananya.pdf"), run("resume_simran.pdf")
        self.assertGreater(fit_score(analyse_gaps(a.matches, a.profile)),
                           fit_score(analyse_gaps(b.matches, b.profile)))

    def test_fit_score_weights(self):
        self.assertEqual(fit_score([Gap("a", "must", "strong"), Gap("b", "nice", "missing")]), 66.7)
        self.assertEqual(fit_score([]), 0.0)

    def test_embedding_matcher_plumbing(self):
        r = run("resume_ananya.pdf", EmbeddingMatcher(encoder=fake_encoder))
        self.assertEqual(r.matcher_name, "embedding")
        self.assertTrue(all(0 <= m.best_score <= 1.000001 for m in r.matches))


if __name__ == "__main__":
    unittest.main()
