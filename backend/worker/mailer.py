# SMTP 완료/실패 통보 메일 — 텍스트+HTML 멀티파트
# 사내 SMTP 인증(SMTP_USER/SMTP_PASSWORD)과 STARTTLS를 선택적으로 지원한다.
# SMTP_HOST 미설정(개발 환경) 시 발송을 건너뛰고 로그로 대체한다.
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate

from app.config import settings

logger = logging.getLogger(__name__)

BUTTON_STYLE = (
    "display:inline-block;padding:10px 18px;margin:4px 6px 4px 0;"
    "background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;"
    "color:#1d4ed8;text-decoration:none;font-weight:bold;font-size:14px;"
)


def _send(to: str, subject: str, text: str, html: str | None = None):
    if not settings.smtp_host:
        logger.warning("SMTP_HOST 미설정 — 메일 발송 생략. 수신자=%s 제목=%s\n%s", to, subject, text)
        return

    if html:
        msg = MIMEMultipart("alternative")
        msg.attach(MIMEText(text, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
    else:
        msg = MIMEText(text, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Date"] = formatdate(localtime=True)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
        if settings.smtp_starttls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.sendmail(settings.smtp_from, [to], msg.as_string())
    logger.info("메일 발송 완료: %s (%s)", to, subject)


def send_done(to: str, job_name: str, urls: dict):
    text = (
        f"요청하신 회의록 변환이 완료되었습니다.\n\n"
        f"작업명: {job_name}\n\n"
        f"다운로드 (사내망에서만 접근 가능):\n"
        f"  - 전사문 TXT:  {urls['raw_txt']}\n"
        f"  - 전사문 DOCX: {urls['raw_docx']}\n"
        f"  - 요약 TXT:  {urls['summary_txt']}\n"
        f"  - 요약 DOCX: {urls['summary_docx']}\n\n"
        f"※ 산출물은 {settings.retention_days}일 보관 후 자동 삭제됩니다.\n"
    )
    html = f"""\
<div style="font-family:'Malgun Gothic',sans-serif;max-width:560px;color:#1f2937">
  <h2 style="margin:0 0 4px">🎙️ 회의록 변환 완료</h2>
  <p style="margin:4px 0 16px;font-size:15px"><b>{job_name}</b></p>
  <p style="margin:0 0 6px;font-size:13px;color:#6b7280">전사문 (화자별 전체 발언)</p>
  <p style="margin:0 0 14px">
    <a href="{urls['raw_txt']}" style="{BUTTON_STYLE}">📄 전사문.txt</a>
    <a href="{urls['raw_docx']}" style="{BUTTON_STYLE}">📄 전사문.docx</a>
  </p>
  <p style="margin:0 0 6px;font-size:13px;color:#6b7280">요약 (안건별 논의·결정·후속조치)</p>
  <p style="margin:0 0 18px">
    <a href="{urls['summary_txt']}" style="{BUTTON_STYLE}">📋 요약.txt</a>
    <a href="{urls['summary_docx']}" style="{BUTTON_STYLE}">📋 요약.docx</a>
  </p>
  <p style="font-size:12px;color:#9ca3af">
    링크는 사내망에서만 열립니다 · 산출물은 {settings.retention_days}일 보관 후 자동 삭제됩니다
  </p>
</div>"""
    _send(to, f"[회의록 변환 완료] {job_name}", text, html)


def send_failed(to: str, job_name: str, reason: str):
    text = (
        f"요청하신 회의록 변환이 실패했습니다.\n\n"
        f"작업명: {job_name}\n"
        f"실패 사유: {reason}\n\n"
        f"변환 화면에서 [재시도] 버튼으로 다시 시도할 수 있습니다.\n"
        f"반복 실패 시 관리자에게 문의해 주세요.\n"
    )
    html = f"""\
<div style="font-family:'Malgun Gothic',sans-serif;max-width:560px;color:#1f2937">
  <h2 style="margin:0 0 4px">⚠️ 회의록 변환 실패</h2>
  <p style="margin:4px 0 12px;font-size:15px"><b>{job_name}</b></p>
  <p style="margin:0 0 14px;padding:10px 14px;background:#fef2f2;border:1px solid #fecaca;
            border-radius:8px;font-size:14px;color:#b91c1c">{reason}</p>
  <p style="font-size:13px;color:#6b7280">
    변환 화면에서 <b>재시도</b> 버튼으로 다시 시도할 수 있습니다.
    반복 실패 시 관리자에게 문의해 주세요.
  </p>
</div>"""
    _send(to, f"[회의록 변환 실패] {job_name}", text, html)
