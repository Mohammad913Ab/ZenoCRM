import logging
from abc import ABC, abstractmethod

logger = logging.getLogger("apps.integrations")


class SMSProvider(ABC):
    """Abstract interface allowing mock or real SMS providers to be swapped cleanly."""

    @abstractmethod
    def send(self, phone: str, message: str) -> bool:
        raise NotImplementedError


class MockSMSProvider(SMSProvider):
    """Development/v1 provider that logs SMS delivery without calling an external gateway."""

    def send(self, phone: str, message: str) -> bool:
        logger.info("[MockSMSProvider] to=%s length=%s", phone, len(message))
        return True


class TelephonyProvider(ABC):
    """Abstract interface for future telephony system integrations."""

    @abstractmethod
    def place_call(self, from_number: str, to_number: str) -> dict:
        raise NotImplementedError


class SimulatedTelephonyProvider(TelephonyProvider):
    def place_call(self, from_number: str, to_number: str) -> dict:
        logger.info("[SimulatedTelephonyProvider] from=%s to=%s", from_number, to_number)
        return {"status": "simulated", "from": from_number, "to": to_number}


class EmailProvider(ABC):
    """Abstract interface for outbound transactional emails."""

    @abstractmethod
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        raise NotImplementedError


class DjangoEmailProvider(EmailProvider):
    def send_email(self, recipient: str, subject: str, body: str) -> bool:
        from django.conf import settings
        from django.core.mail import send_mail

        sent = send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        return sent > 0


def get_sms_provider() -> SMSProvider:
    return MockSMSProvider()
