"""Unit tests for utils/email_sender.py – no real SMTP connections made."""

import smtplib
from unittest.mock import MagicMock, patch

import pytest

from utils.email_sender import send_email

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ENV = {
    "SMTP_HOST": "smtp.test.local",
    "SMTP_USER": "sender@test.local",
    "SMTP_PASSWORD": "hunter2",
}


def _smtp_mock():
    """MagicMock that acts as its own context-manager target.

    With `with smtplib.SMTP(...) as smtp:`, the name `smtp` is bound to
    `instance.__enter__()`.  Pointing `__enter__.return_value` back at the
    same mock means `smtp` and the mock are the same object, so assertions
    like `mock.login.assert_called_once_with(...)` work directly.
    """
    m = MagicMock()
    m.__enter__.return_value = m
    return m


def _set_env(monkeypatch, *, port=None):
    """Seed environment with the fake SMTP vars; set SMTP_PORT only if given."""
    for k, v in _ENV.items():
        monkeypatch.setenv(k, v)
    if port is not None:
        monkeypatch.setenv("SMTP_PORT", str(port))
    else:
        monkeypatch.delenv("SMTP_PORT", raising=False)


# ---------------------------------------------------------------------------
# Success paths
# ---------------------------------------------------------------------------


class TestSendEmailSuccess:
    def test_default_port_is_587(self, monkeypatch):
        """Uses port 587 when SMTP_PORT is absent from the environment."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        with patch("smtplib.SMTP", return_value=smtp) as smtp_cls:
            send_email("to@test.local", "Hi", "Body")
        smtp_cls.assert_called_once_with("smtp.test.local", 587, timeout=10)

    def test_custom_port_is_respected(self, monkeypatch):
        """Reads SMTP_PORT from the environment when it is set."""
        _set_env(monkeypatch, port=465)
        smtp = _smtp_mock()
        with patch("smtplib.SMTP", return_value=smtp) as smtp_cls:
            send_email("to@test.local", "Hi", "Body")
        smtp_cls.assert_called_once_with("smtp.test.local", 465, timeout=10)

    def test_smtp_handshake_sequence(self, monkeypatch):
        """ehlo / starttls / ehlo / login / send_message are all called."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        with patch("smtplib.SMTP", return_value=smtp):
            send_email("to@test.local", "Subject", "Body")

        assert smtp.ehlo.call_count == 2
        smtp.starttls.assert_called_once()
        smtp.login.assert_called_once_with("sender@test.local", "hunter2")
        smtp.send_message.assert_called_once()

    def test_message_headers_are_correct(self, monkeypatch):
        """From / To / Subject on the outgoing EmailMessage match arguments."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        captured = {}

        def _grab(msg):
            captured["msg"] = msg

        smtp.send_message.side_effect = _grab

        with patch("smtplib.SMTP", return_value=smtp):
            send_email("recipient@test.local", "Test Subject", "Hello world")

        msg = captured["msg"]
        assert msg["From"] == "sender@test.local"
        assert msg["To"] == "recipient@test.local"
        assert msg["Subject"] == "Test Subject"

    def test_message_body_is_set(self, monkeypatch):
        """The plain-text body is included in the outgoing message."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        captured = {}

        def _grab(msg):
            captured["msg"] = msg

        smtp.send_message.side_effect = _grab

        with patch("smtplib.SMTP", return_value=smtp):
            send_email("r@test.local", "Sub", "My body text")

        assert "My body text" in captured["msg"].get_body().get_content()


# ---------------------------------------------------------------------------
# Missing configuration
# ---------------------------------------------------------------------------


class TestMissingConfig:
    def test_missing_smtp_host_raises(self, monkeypatch):
        """KeyError when SMTP_HOST is absent."""
        monkeypatch.delenv("SMTP_HOST", raising=False)
        monkeypatch.setenv("SMTP_USER", "u")
        monkeypatch.setenv("SMTP_PASSWORD", "p")

        with pytest.raises(KeyError):
            send_email("to@test.local", "s", "b")

    def test_missing_smtp_user_raises(self, monkeypatch):
        """KeyError when SMTP_USER is absent."""
        monkeypatch.setenv("SMTP_HOST", "smtp.test.local")
        monkeypatch.delenv("SMTP_USER", raising=False)
        monkeypatch.setenv("SMTP_PASSWORD", "p")

        with pytest.raises(KeyError):
            send_email("to@test.local", "s", "b")

    def test_missing_smtp_password_raises(self, monkeypatch):
        """KeyError when SMTP_PASSWORD is absent."""
        monkeypatch.setenv("SMTP_HOST", "smtp.test.local")
        monkeypatch.setenv("SMTP_USER", "u")
        monkeypatch.delenv("SMTP_PASSWORD", raising=False)

        with pytest.raises(KeyError):
            send_email("to@test.local", "s", "b")


# ---------------------------------------------------------------------------
# SMTP failures
# ---------------------------------------------------------------------------


class TestSMTPFailures:
    def test_connection_error_propagates(self, monkeypatch):
        """OSError from the SMTP constructor (e.g. network unreachable) bubbles out."""
        _set_env(monkeypatch)
        with patch("smtplib.SMTP", side_effect=OSError("Connection refused")):
            with pytest.raises(OSError):
                send_email("to@test.local", "s", "b")

    def test_auth_failure_propagates(self, monkeypatch):
        """SMTPAuthenticationError from login() bubbles out."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        smtp.login.side_effect = smtplib.SMTPAuthenticationError(
            535, b"Bad credentials"
        )

        with patch("smtplib.SMTP", return_value=smtp):
            with pytest.raises(smtplib.SMTPAuthenticationError):
                send_email("to@test.local", "s", "b")

    def test_starttls_failure_propagates(self, monkeypatch):
        """SMTPException from starttls() bubbles out."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        smtp.starttls.side_effect = smtplib.SMTPException("TLS negotiation failed")

        with patch("smtplib.SMTP", return_value=smtp):
            with pytest.raises(smtplib.SMTPException):
                send_email("to@test.local", "s", "b")

    def test_send_message_failure_propagates(self, monkeypatch):
        """SMTPRecipientsRefused from send_message() bubbles out."""
        _set_env(monkeypatch)
        smtp = _smtp_mock()
        smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused(
            {"to@test.local": (550, b"User unknown")}
        )

        with patch("smtplib.SMTP", return_value=smtp):
            with pytest.raises(smtplib.SMTPRecipientsRefused):
                send_email("to@test.local", "s", "b")
