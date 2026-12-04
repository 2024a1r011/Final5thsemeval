# Final evaluation notes

## Run
    pip install -r requirements.txt
    pip install -r requirements-later.txt     (embeddings; downloads a model on first use)
    python -m unittest discover -s tests
    python scripts/eval_all.py
    python scripts/eval_matching.py
    python -m streamlit run app.py

## Results so far (TF-IDF, 72 labeled requirements)
- Matching: Hit@1 0.680, Hit@3 0.760, MRR 0.717, AUROC 0.837
- Missing-requirement detection: accuracy 0.806 (majority guess 0.694), precision 0.643,
  recall 0.818, F1 0.720
- Embedding results: see below.

## Limitations
- Small, team-labeled, largely synthetic test data.
- Strong vs partial, quality scores and recommendations are not evaluated.
- Thresholds and rubric weights are hand-chosen. Embedding thresholds are untuned.
- Degree check ignores field of study; years check uses total experience.
- Recommendations are templates; no LLM.

## Demo order
Strong resume vs backend JD, then Gap analysis, then Final report, then a weak resume.

## Embedding results (run locally by the team)
Hit@1 0.800, Hit@3 0.940, MRR 0.881, AUROC 0.887.
Missing-requirement detection: accuracy 0.819, F1 0.745.

## Target Roles (demonstration only)
Not covered by the benchmarks above. See README for method and limitations.
