# 오디오 전처리 — ffmpeg 기반
# 1) MP4/MP3/WAV → 16kHz mono WAV 정규화
# 2) 장시간 파일은 무음(silencedetect) 기반 분할 (발화 중간 절단 금지)
import logging
import os
import re
import subprocess

logger = logging.getLogger(__name__)


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    logger.info("실행: %s", " ".join(cmd))
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def normalize(src: str, dst_wav: str):
    """원본 음성/영상 → 16kHz mono WAV"""
    _run([
        "ffmpeg", "-y", "-i", src,
        "-vn", "-ac", "1", "-ar", "16000", "-sample_fmt", "s16",
        dst_wav,
    ])


def duration_seconds(path: str) -> float:
    out = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path,
    ])
    return float(out.stdout.strip())


def detect_silences(wav: str, noise_db: float = -35.0, min_silence: float = 0.6) -> list[tuple[float, float]]:
    """무음 구간 (start, end) 목록 반환"""
    proc = subprocess.run(
        ["ffmpeg", "-i", wav, "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    text = proc.stderr
    starts = [float(m) for m in re.findall(r"silence_start:\s*([\d.]+)", text)]
    ends = [float(m) for m in re.findall(r"silence_end:\s*([\d.]+)", text)]
    return list(zip(starts, ends))


def plan_chunks(total: float, silences: list[tuple[float, float]], max_chunk: float) -> list[tuple[float, float]]:
    """max_chunk 이하가 되도록 무음 구간의 중앙에서 분할 지점 선정.

    적절한 무음이 없으면 부득이하게 max_chunk 지점에서 절단한다.
    """
    if total <= max_chunk:
        return [(0.0, total)]

    chunks = []
    start = 0.0
    while total - start > max_chunk:
        limit = start + max_chunk
        # start 이후 ~ limit 이내의 무음 중 가장 늦은 것을 분할 지점으로
        candidates = [s for s in silences if start + max_chunk * 0.3 < (s[0] + s[1]) / 2 <= limit]
        cut = (candidates[-1][0] + candidates[-1][1]) / 2 if candidates else limit
        chunks.append((start, cut))
        start = cut
    chunks.append((start, total))
    return chunks


def extract_chunk(wav: str, start: float, end: float, dst: str):
    _run([
        "ffmpeg", "-y", "-i", wav,
        "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
        "-c", "copy", dst,
    ])


def prepare_audio(src: str, work_dir: str, max_chunk_seconds: int) -> list[dict]:
    """전처리 전체 수행. [{path, offset}] 반환 (offset: 청크 시작 초)"""
    os.makedirs(work_dir, exist_ok=True)
    norm = os.path.join(work_dir, "normalized.wav")
    normalize(src, norm)

    total = duration_seconds(norm)
    logger.info("정규화 완료: %.1f초", total)

    if total <= max_chunk_seconds:
        return [{"path": norm, "offset": 0.0}]

    silences = detect_silences(norm)
    plan = plan_chunks(total, silences, float(max_chunk_seconds))
    logger.info("청크 분할: %d개", len(plan))

    result = []
    for i, (s, e) in enumerate(plan):
        dst = os.path.join(work_dir, f"chunk_{i:04d}.wav")
        extract_chunk(norm, s, e, dst)
        result.append({"path": dst, "offset": s})
    return result
