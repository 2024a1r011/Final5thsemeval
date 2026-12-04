"""Load company job postings from data/company_jobs/<Company>/*.txt."""
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List

from .jd import parse_job_description

ROOT = Path(__file__).resolve().parent.parent.parent / "data"
JOBS_DIR = ROOT / "company_jobs"
METADATA = ROOT / "company_metadata.json"
_META_KEYS = ("company", "role", "posting link", "date copied", "status", "synthetic")
_SECTIONS = ("responsibilities", "requirements", "preferred skills")


@dataclass
class Posting:
    company: str
    role: str
    body: str                     # only the matched sections, no link/date metadata
    link: str = ""
    date_copied: str = ""
    status: str = "unknown"
    synthetic: bool = False
    path: str = ""
    warnings: List[str] = field(default_factory=list)

    @property
    def label(self):
        tags = [self.date_copied or "undated"]
        if self.status in ("expired", "archived"):
            tags.append(self.status)
        if self.synthetic:
            tags.append("SYNTHETIC")
        name = Path(self.path).stem if self.path else "custom"
        return f"{self.company} | {self.role} | {', '.join(tags)} [{name}]"


def parse_posting(text, path=""):
    """Raise ValueError if the file cannot be used."""
    meta, body, in_body = {}, [], False
    for line in text.lstrip("﻿").splitlines():
        head = line.split(":", 1)[0].strip().lower()
        if head in _SECTIONS:
            in_body = True
        if in_body:
            body.append(line)
        elif ":" in line and head in _META_KEYS:
            meta[head] = line.split(":", 1)[1].strip()
    missing = [k for k in ("company", "role") if not meta.get(k)]
    if missing:
        raise ValueError("missing header: " + ", ".join(missing))
    body = "\n".join(body)
    post = Posting(meta["company"], meta["role"], body, meta.get("posting link", ""),
                   meta.get("date copied", ""), meta.get("status", "").lower() or "unknown",
                   meta.get("synthetic", "").lower() == "yes", str(path))
    if not body or not parse_job_description(body).requirements:
        raise ValueError("no requirements found under Responsibilities / Requirements / "
                         "Preferred Skills")
    if post.date_copied:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", post.date_copied):
                raise ValueError
            date.fromisoformat(post.date_copied)
        except ValueError:
            post.warnings.append("Date Copied is not a valid YYYY-MM-DD date")
            post.date_copied = ""
    if not post.synthetic:
        if not post.date_copied:
            post.warnings.append("undated posting")
        if not post.link.startswith("http"):
            post.warnings.append("no posting link: source cannot be verified")
    return post


def load_postings(directory=JOBS_DIR, include_synthetic=False):
    """Return (postings, errors). A bad file never stops the others loading."""
    postings, errors = [], []
    for path in sorted(Path(directory).glob("*/*.txt")):
        try:
            p = parse_posting(path.read_text(encoding="utf-8-sig"), path)
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{path.parent.name}/{path.name}: {exc}")
            continue
        if include_synthetic or not p.synthetic:
            postings.append(p)
    return postings, errors


def load_metadata(path=METADATA):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"companies": [], "scoring": {}}


def companies(postings, meta=None):
    meta = meta or load_metadata()
    return list(dict.fromkeys(meta.get("companies", []) + sorted(p.company for p in postings)))


def select(postings, company_names=None, roles=None):
    return [p for p in postings
            if (not company_names or p.company in company_names) and (not roles or p.role in roles)]


def custom_posting(text, company="Custom", role="Custom role"):
    if not parse_job_description(text).requirements:
        raise ValueError("No requirements found. Add Responsibilities / Requirements headings.")
    return Posting(company, role, text, status="custom")
