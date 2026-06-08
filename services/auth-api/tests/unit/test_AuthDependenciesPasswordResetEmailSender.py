from __future__ import annotations

import pytest

from auth_api.api import dependencies
from auth_api.infrastructure.email_senders import NoOpPasswordResetEmailSender
from auth_api.settings import AuthSettings


@pytest.mark.parametrize("sura_env", ["local", "test", "development"])
def test_BuildPasswordResetEmailSenderRetornaNoOpForaDeProducao(sura_env: str) -> None:
    sender = dependencies._build_password_reset_email_sender(AuthSettings(sura_env=sura_env))

    assert isinstance(sender, NoOpPasswordResetEmailSender)


def test_BuildPasswordResetEmailSenderBloqueiaNoOpEmProducao() -> None:
    with pytest.raises(ValueError, match="SURA_ENV=production"):
        dependencies._build_password_reset_email_sender(AuthSettings(sura_env="production"))
