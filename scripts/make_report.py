"""python scripts/make_report.py <resume> <job_description.txt> [output.md]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from resume_analyzer import pipeline as pl                  # noqa: E402
from resume_analyzer.report import to_markdown              # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
resume, jd = Path(sys.argv[1]), Path(sys.argv[2])
out = Path(sys.argv[3] if len(sys.argv) > 3 else "report.md")
res = pl.analyze(resume.read_bytes(), resume.name, jd.read_text(encoding="utf-8"))
out.write_text(to_markdown(res), encoding="utf-8")
print("Wrote", out)
