"""Evaluate Step 8 on the one question the gold data can answer: is there evidence at all?
Predicted 'missing' is compared with requirements labeled as having no evidence.
Strong vs partial is NOT evaluated (no gold labels for it yet)."""
from eval_matching import evaluate, load_gold   # noqa: F401  (also sets sys.path)
from resume_analyzer.gaps import analyse_gaps
from resume_analyzer.matching import TfidfMatcher, load_embedding_matcher


def run(matcher):
    tp = fp = fn = tn = 0
    for c in load_gold():
        gaps = analyse_gaps(matcher.match(c["profile"], c["job"]), c["profile"], matcher.name)
        for req, g in zip(c["job"].requirements, gaps):
            gold, pred = not c["labels"][req.index], g.status == "missing"
            tp += gold and pred
            fp += pred and not gold
            fn += gold and not pred
            tn += not gold and not pred
    n = tp + fp + fn + tn
    p, r = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    return dict(n=n, accuracy=(tp + tn) / n, precision=p, recall=r,
                f1=2 * p * r / max(p + r, 1e-12), majority=max(tp + fn, fp + tn) / n)


if __name__ == "__main__":
    emb, why = load_embedding_matcher()
    for m in [TfidfMatcher()] + ([emb] if emb else []):
        s = run(m)
        print(f"{m.name}: missing-requirement detection on {s['n']} requirements: "
              f"accuracy {s['accuracy']:.3f} (always-guess-majority {s['majority']:.3f}), "
              f"precision {s['precision']:.3f}, recall {s['recall']:.3f}, F1 {s['f1']:.3f}")
    if not emb:
        print(f"embedding not run: {why}")
