"""FR-013 (mail stays local in demo/dev) and FR-014 (invalid configuration stops start-up)."""

from __future__ import annotations

import datetime as dt

import pytest
from pydantic import ValidationError

from arial.adapters.clock.configured import ConfiguredClock
from arial.adapters.mailer.smtp import SmtpMailer
from arial.config import Settings


def make(**env: str) -> Settings:
    return Settings(**env)  # type: ignore[arg-type]


def test_defaults_are_demo_with_fixed_as_of_date() -> None:
    s = make()
    assert s.arial_env == "demo"
    assert s.arial_as_of_date == dt.date(2026, 12, 15)
    assert ConfiguredClock(s).today() == dt.date(2026, 12, 15)


@pytest.mark.parametrize("host", ["mailpit", "localhost", "127.0.0.1"])
@pytest.mark.parametrize("env", ["demo", "dev"])
def test_local_mail_hosts_are_accepted(env: str, host: str) -> None:
    assert make(arial_env=env, smtp_host=host).smtp_host == host


@pytest.mark.parametrize("env", ["demo", "dev"])
def test_real_mail_host_is_refused_in_demo_and_dev(env: str) -> None:
    with pytest.raises(ValidationError, match="not the local mail catcher"):
        make(arial_env=env, smtp_host="smtp.gmail.com")


def test_prod_refuses_demo_mode() -> None:
    with pytest.raises(ValidationError, match="ARIAL_DEMO_MODE"):
        make(arial_env="prod", arial_demo_mode="1", smtp_host="smtp.bank.example")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("arial_env", "staging"),
        ("arial_as_of_date", "15/12/2026"),
        ("smtp_port", "0"),
        ("smtp_port", "not-a-number"),
        ("arial_llm_mode", "sometimes"),
    ],
)
def test_invalid_values_fail_fast(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        make(**{field: value})


def test_environment_variables_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARIAL_AS_OF_DATE", "2027-01-31")
    monkeypatch.setenv("SMTP_HOST", "localhost")
    s = Settings()
    assert s.arial_as_of_date == dt.date(2027, 1, 31)
    assert s.smtp_host == "localhost"


def test_mailer_refuses_non_local_host_even_if_settings_were_bypassed() -> None:
    # model_construct skips validation, standing in for settings built some other way.
    bypassed = Settings.model_construct(arial_env="demo", smtp_host="smtp.gmail.com", smtp_port=587)
    with pytest.raises(ValueError, match="non-local SMTP host"):
        SmtpMailer(bypassed)
