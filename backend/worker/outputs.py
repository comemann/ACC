# 산출물 생성 — RAW(txt/docx), 요약(txt/docx)
import os

from docx import Document
from docx.shared import Pt


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def segments_to_lines(segments: list[dict]) -> list[str]:
    """[HH:MM:SS] 화자N: 발언내용 형식으로 변환"""
    return [f"[{fmt_ts(seg['start'])}] {seg['speaker']}: {seg['text']}" for seg in segments]


def _safe_name(name: str) -> str:
    return "".join(c for c in name if c not in '\\/:*?"<>|').strip() or "회의록"


def write_txt(path: str, lines: list[str]):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_docx(path: str, title: str, lines: list[str]):
    doc = Document()
    doc.add_heading(title, level=1)
    for line in lines:
        p = doc.add_paragraph(line)
        p.style.font.size = Pt(10)
    doc.save(path)


def build_outputs(out_dir: str, job_name: str, raw_lines: list[str], summary_text: str) -> dict:
    """4종 산출물 생성 후 경로 dict 반환"""
    os.makedirs(out_dir, exist_ok=True)
    base = _safe_name(job_name)

    paths = {
        "raw_txt": os.path.join(out_dir, f"{base}_RAW.txt"),
        "raw_docx": os.path.join(out_dir, f"{base}_RAW.docx"),
        "summary_txt": os.path.join(out_dir, f"{base}_요약.txt"),
        "summary_docx": os.path.join(out_dir, f"{base}_요약.docx"),
    }
    write_txt(paths["raw_txt"], raw_lines)
    write_docx(paths["raw_docx"], f"{job_name} — 전사문(RAW)", raw_lines)
    write_txt(paths["summary_txt"], summary_text.splitlines())
    write_docx(paths["summary_docx"], f"{job_name} — 요약", summary_text.splitlines())
    return paths
