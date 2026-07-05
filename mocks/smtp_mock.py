# 개발용 mock SMTP 서버 — 수신 메일을 로그로 출력하고 /tmp/mails 에 .eml 로 저장한다.
# 사내 SMTP 전환 시 SMTP_HOST/SMTP_PORT 환경변수만 실서버 값으로 바꾸면 된다.
import asyncio
import logging
import os
from datetime import datetime
from email import message_from_bytes
from email.header import decode_header

from aiosmtpd.controller import Controller

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("smtp-mock")

MAIL_DIR = os.environ.get("MAIL_DIR", "/tmp/mails")


def _decode(value: str) -> str:
    parts = decode_header(value or "")
    return "".join(
        p.decode(enc or "utf-8", errors="replace") if isinstance(p, bytes) else p
        for p, enc in parts
    )


class Handler:
    async def handle_DATA(self, server, session, envelope):
        msg = message_from_bytes(envelope.content)
        subject = _decode(msg.get("Subject", ""))
        logger.info("메일 수신: %s → %s | 제목: %s",
                    envelope.mail_from, envelope.rcpt_tos, subject)

        os.makedirs(MAIL_DIR, exist_ok=True)
        fname = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".eml"
        with open(os.path.join(MAIL_DIR, fname), "wb") as f:
            f.write(envelope.content)
        logger.info("저장: %s/%s", MAIL_DIR, fname)
        return "250 Message accepted for delivery"


def main():
    port = int(os.environ.get("SMTP_MOCK_PORT", "1025"))
    controller = Controller(Handler(), hostname="0.0.0.0", port=port)
    controller.start()
    logger.info("mock SMTP 서버 기동: 포트 %d (메일 저장: %s)", port, MAIL_DIR)
    try:
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        controller.stop()


if __name__ == "__main__":
    main()
