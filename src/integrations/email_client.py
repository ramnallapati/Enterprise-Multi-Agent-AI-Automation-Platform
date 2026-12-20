"""SMTP email integration."""

import smtplib
import ssl
from email.message import EmailMessage

from src.integrations.exceptions import (
    EmailDeliveryError,
    IntegrationNotConfiguredError,
)


class EmailClient:
    """Send email using SMTP or SMTP over SSL."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str | None,
        password: str | None,
        sender: str,
        use_ssl: bool = False,
        use_tls: bool = True,
        timeout: float = 20.0,
    ) -> None:
        if not host or not sender:
            raise IntegrationNotConfiguredError(
                "SMTP host and sender must be configured."
            )

        if not 1 <= port <= 65535:
            raise ValueError("Invalid SMTP port.")

        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender
        self.use_ssl = use_ssl
        self.use_tls = use_tls
        self.timeout = timeout

    def send_email(
        self,
        *,
        recipients: list[str],
        subject: str,
        body: str,
        cc: list[str] | None = None,
    ) -> dict:
        if not recipients:
            raise ValueError("At least one recipient is required.")

        if not subject.strip() or not body.strip():
            raise ValueError("Subject and body are required.")

        message = EmailMessage()
        message["From"] = self.sender
        message["To"] = ", ".join(recipients)
        message["Subject"] = subject

        if cc:
            message["Cc"] = ", ".join(cc)

        message.set_content(body)

        all_recipients = recipients + (cc or [])

        try:
            if self.use_ssl:
                with smtplib.SMTP_SSL(
                    self.host,
                    self.port,
                    timeout=self.timeout,
                    context=ssl.create_default_context(),
                ) as server:
                    self._authenticate(server)
                    server.send_message(
                        message,
                        to_addrs=all_recipients,
                    )
            else:
                with smtplib.SMTP(
                    self.host,
                    self.port,
                    timeout=self.timeout,
                ) as server:
                    server.ehlo()

                    if self.use_tls:
                        server.starttls(
                            context=ssl.create_default_context()
                        )
                        server.ehlo()

                    self._authenticate(server)
                    server.send_message(
                        message,
                        to_addrs=all_recipients,
                    )

            return {
                "status": "sent",
                "sender": self.sender,
                "recipient_count": len(all_recipients),
                "subject": subject,
            }

        except (smtplib.SMTPException, OSError) as exc:
            raise EmailDeliveryError(
                "Unable to deliver email."
            ) from exc

    def _authenticate(self, server) -> None:
        if self.username:
            if not self.password:
                raise IntegrationNotConfiguredError(
                    "SMTP password is missing."
                )

            server.login(self.username, self.password)