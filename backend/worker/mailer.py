# SMTP 완료/실패 통보 메일
# SMTP_HOST 미설정(개발 환경) 시 발송을 건너뛰고 로그로 대체한다.
import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import formatdate

logger = logging.getLogger(__name__)


def _send(host: str, port: int, sender: str, to: str, subject: str, body: str):
    if not host:
        logger.warning("SMTP_HOST 미설정 — 메일 발송 생략. 수신자=%s 제목=%s\n%s", to, subject, body)
        return
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to
    msg["Date"] = formatdate(localtime=True)
    with smtplib.SMTP(host, port, timeout=30) as smtp:
        smtp.sendmail(sender, [to], msg.as_string())
    logger.info("메일 발송 완료: %s", to)


def send_done(host: str, port: int, sender: str, to: str, job_name: str, urls: dict):
    body = (
        f"요청하신 회의록 변환 작업이 완료되었습니다.\n\n"
        f"작업명: {job_name}\n\n"
        f"다운로드 (폐쇄망 내부에서만 접근 가능):\n"
        f"  - RAW 전사문 (TXT):  {urls['raw_txt']}\n"
        f"  - RAW 전사문 (DOCX): {urls['raw_docx']}\n"
        f"  - 요약 (TXT):  {urls['summary_txt']}\n"
        f"  - 요약 (DOCX): {urls['summary_docx']}\n\n"
        f"※ 산출물은 30일 보관 후 자동 삭제됩니다.\n"
    )
    _send(host, port, sender, to, f"[STT 회의록] 변환 완료 — {job_name}", body)


def send_failed(host: str, port: int, sender: str, to: str, job_name: str, reason: str):
    body = (
        f"요청하신 회의록 변환 작업이 실패했습니다.\n\n"
        f"작업명: {job_name}\n"
        f"실패 사유: {reason}\n\n"
        f"변환상태 화면에서 [재시도] 버튼으로 다시 시도할 수 있습니다.\n"
        f"반복 실패 시 관리자에게 문의해 주세요.\n"
    )
    _send(host, port, sender, to, f"[STT 회의록] 변환 실패 — {job_name}", body)
