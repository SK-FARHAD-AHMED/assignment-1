"""Shared helpers: settings, folders, saving files, cost log."""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROJECTS = ROOT / "projects"
SECRETS = ROOT / "secrets"

load_dotenv(ROOT / ".env")

_config: dict | None = None


def config() -> dict:
    global _config
    if _config is None:
        with open(ROOT / "config.yaml", encoding="utf-8") as f:
            _config = yaml.safe_load(f)
    return _config


def log(msg: str) -> None:
    print(f"[{dt.datetime.now():%H:%M:%S}] {msg}", flush=True)


def slugify(text: str, max_len: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len].rstrip("-")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    text = path.read_text(encoding="utf-8")
    if not text.strip():          # an empty file (e.g. saved while the disk was full)
        return default
    return json.loads(text)


def write_json(path: Path, obj: Any) -> None:
    """Safe save: write a temp file first, then swap it in, so a full disk or crash
    can never leave the old file empty or half-written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ---------- one folder per video ----------

class Project:
    """Everything for one video lives in projects/<slug>/. Stages skip work
    whose output file already exists, so a crashed run can simply be re-run
    without paying twice."""

    def __init__(self, slug: str):
        self.slug = slug
        self.dir = PROJECTS / slug
        if not self.dir.exists():
            raise SystemExit(f"No project '{slug}'. Run: python run.py list")

    def path(self, name: str) -> Path:
        return self.dir / name

    @property
    def topic(self) -> dict:
        return read_json(self.path("topic.json"))

    @property
    def status(self) -> dict:
        return read_json(self.path("status.json"), {})

    def set_status(self, **kw) -> None:
        st = self.status
        st.update(kw)
        write_json(self.path("status.json"), st)

    @staticmethod
    def create(topic: dict) -> "Project":
        slug = slugify(topic["title"])
        d = PROJECTS / slug
        d.mkdir(parents=True, exist_ok=True)
        write_json(d / "topic.json", topic)
        p = Project(slug)
        p.set_status(created=dt.datetime.now().isoformat(timespec="seconds"))
        return p


def all_projects() -> list[Project]:
    return [Project(p.name) for p in sorted(PROJECTS.iterdir()) if (p / "topic.json").exists()]


# ---------- cost tracking ----------

COST_LOG = DATA / "costs.csv"


def record_cost(service: str, what: str, usd: float, detail: str = "") -> None:
    DATA.mkdir(exist_ok=True)
    new = not COST_LOG.exists()
    with open(COST_LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "service", "what", "usd", "detail"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), service, what, f"{usd:.4f}", detail])


def month_spend() -> dict[str, float]:
    if not COST_LOG.exists():
        return {}
    month = dt.date.today().strftime("%Y-%m")
    totals: dict[str, float] = {}
    with open(COST_LOG, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["time"].startswith(month):
                totals[row["service"]] = totals.get(row["service"], 0) + float(row["usd"])
    return totals


# ---------- media helpers ----------

def media_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{' '.join(cmd)}\n{res.stderr[-2000:]}")


def fmt_timestamp(seconds: float) -> str:
    s = int(seconds)
    h, m, s = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


MEDIA_EXT = {".mp4", ".mp3", ".wav", ".m4a", ".aac", ".mov", ".webm", ".part", ".mkv"}


def free_media(p: "Project") -> int:
    """Delete the big video/audio files of an uploaded video. Keeps scripts, metadata,
    thumbnails, sources and credits (small text and pictures). Returns bytes freed."""
    import shutil
    freed = 0
    for name in ("segments", "frames", "audio_chunks"):
        d = p.path(name)
        if d.is_dir():
            freed += sum(x.stat().st_size for x in d.rglob("*") if x.is_file())
            shutil.rmtree(d, ignore_errors=True)
    for f in p.dir.rglob("*"):
        if f.is_file() and f.suffix.lower() in MEDIA_EXT:
            freed += f.stat().st_size
            f.unlink(missing_ok=True)
        elif f.is_dir() and f.name in ("frames", "img") and f.parent.name.startswith("scene"):
            freed += sum(x.stat().st_size for x in f.rglob("*") if x.is_file())
            shutil.rmtree(f, ignore_errors=True)
    return freed
