"""Impressao digital do e-mail usada nas chaves do Redis (SPEC-003, T004; `fp` do data-model)."""

from __future__ import annotations

import hashlib

from auth_api.domain.email_fingerprint import email_fingerprint


def test_ImpressaoDigitalESha256EmHexadecimalDoEmailNormalizado() -> None:
    esperado = hashlib.sha256(b"ana@sura.local").hexdigest()

    assert email_fingerprint("ana@sura.local") == esperado
    assert len(email_fingerprint("ana@sura.local")) == 64


def test_VariacoesDeCaixaEEspacosNasPontasDaoAMesmaImpressaoDigital() -> None:
    # Caso de borda da spec: variacoes de caixa e espacos contam como a mesma identidade.
    assert email_fingerprint("  Ana@Sura.LOCAL ") == email_fingerprint("ana@sura.local")


def test_ImpressaoDigitalNaoContemOEmail() -> None:
    assert "ana" not in email_fingerprint("ana@sura.local")


def test_ChavesAtuaisDasRotasNaoMudam() -> None:
    # As chaves de hoje hasheiam o e-mail ja normalizado; a funcao nova da o mesmo valor.
    from auth_api.api.routes.auth import _password_forgot_email_rate_limit_key

    assert _password_forgot_email_rate_limit_key(" Ana@Sura.local") == (
        "password_forgot_email:" + hashlib.sha256(b"ana@sura.local").hexdigest()
    )
    assert _password_forgot_email_rate_limit_key("   ") == (
        "password_forgot_email:" + hashlib.sha256(b"email-ausente").hexdigest()
    )
