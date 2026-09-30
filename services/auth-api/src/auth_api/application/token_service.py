"""Implementacao concreta de emissao e validacao de tokens do auth-api.

Este modulo tem duas funcoes principais:
- Gerar access tokens JWT para autorizacao de recursos.
- Gerar e validar refresh tokens opacos assinados para renovar sessao.

O refresh token e armazenado apenas como hash SHA-256 com pepper (HMAC), mantido em
segredo gerenciado, para reduzir o risco de vazamento caso o armazenamento seja
comprometido (ADR-005, TASK-AUTH-016).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.user import User
from auth_api.settings import AuthSettings, load_auth_settings

PersistedRefreshTokenRecord = dict[str, Any] | RefreshToken


class RefreshTokenRepository(Protocol):
    """Contrato minimo esperado para persistencia de refresh token.

    O repositorio deve expor apenas o metodo save(record) para gravar o registro.
    Essa abstração permite manter a logica de token separada da implementacao de
    armazenamento.
    """

    def save(self, record: Any) -> None: ...


class JwtTokenService:
    """Emite access tokens JWT e refresh tokens assinados com HS256."""

    def __init__(
        self,
        secret_key: str | None = None,
        algorithm: str | None = None,
        access_token_ttl_minutes: int | None = None,
        refresh_token_ttl_hours: int | None = None,
        refresh_token_repository: RefreshTokenRepository | None = None,
        settings: AuthSettings | None = None,
        jwt_secret: str | None = None,
        refresh_secret: str | None = None,
        access_token_ttl_seconds: int | None = None,
        refresh_token_ttl_seconds: int | None = None,
        refresh_token_pepper: str | None = None,
    ) -> None:
        auth_settings = settings or load_auth_settings()

        # secret_key e mantido para compatibilidade com chamadas antigas.
        self._jwt_secret_key = (jwt_secret or secret_key or auth_settings.jwt_secret).encode("utf-8")
        self._refresh_secret_key = (refresh_secret or secret_key or auth_settings.refresh_secret).encode("utf-8")
        self._refresh_token_pepper = (
            refresh_token_pepper or auth_settings.refresh_token_pepper
        ).encode("utf-8")
        self._algorithm = algorithm or auth_settings.jwt_algorithm
        self._refresh_rotation_enabled = auth_settings.refresh_rotation_enabled
        self._access_token_ttl_seconds = (
            access_token_ttl_seconds
            if access_token_ttl_seconds is not None
            else (
                access_token_ttl_minutes * 60
                if access_token_ttl_minutes is not None
                else auth_settings.access_token_ttl_seconds
            )
        )
        self._refresh_token_ttl_seconds = (
            refresh_token_ttl_seconds
            if refresh_token_ttl_seconds is not None
            else (
                refresh_token_ttl_hours * 3600
                if refresh_token_ttl_hours is not None
                else auth_settings.refresh_token_ttl_seconds
            )
        )
        self._refresh_token_repository = refresh_token_repository

        # Registros guardados em memoria durante a execucao local do servico.
        # O repositorio externo e opcional, mas usado em testes e persistencia.
        self._saved_refresh_token_records: list[PersistedRefreshTokenRecord] = []

    def generate_access_token(
        self,
        user: User,
        session_id: str | None = None,
        issued_at: datetime | None = None,
    ) -> str:
        """Gera um JWT com claims minimas para autorizacao."""

        current_time = issued_at or datetime.now(UTC)
        expiration_time = current_time + timedelta(seconds=self._access_token_ttl_seconds)

        # Header do JWT contendo o algoritmo e o tipo do token.
        header = {
            "alg": self._algorithm,
            "typ": "JWT",
        }
        payload = {
            "sub": user.user_id,
            "user_id": user.user_id,
            "session_id": session_id,
            "roles": list(user.roles),
            "token_type": "access",
            "iat": int(current_time.timestamp()),
            "exp": int(expiration_time.timestamp()),
        }

        encoded_header = self._encode_segment(header)
        encoded_payload = self._encode_segment(payload)
        signing_input = f"{encoded_header}.{encoded_payload}"
        signature = self._sign(signing_input, self._jwt_secret_key)

        return f"{signing_input}.{signature}"

    def generate_refresh_token(
        self,
        user: User,
        session_id: str | None = None,
        issued_at: datetime | None = None,
        access_context: str | None = None,
        persist: bool = True,
    ) -> str:
        """Gera um refresh token opaco, assinado e, por padrao, persistido por hash.

        Use ``persist=False`` quando o chamador precisar montar/validar o registro
        antes de decidir se ele deve mesmo ser salvo (ex.: rotacao atomica, em que o
        novo token so pode ser persistido depois que o consumo do token antigo vencer
        a corrida). Nesse caso nada e gravado no repositorio nem no rastreamento local
        do servico - cabe ao chamador persistir o registro explicitamente.
        """

        current_time = issued_at or datetime.now(UTC)
        expiration_time = current_time + timedelta(seconds=self._refresh_token_ttl_seconds)
        refresh_token_id = secrets.token_urlsafe(18)
        persisted_session_id = session_id or ""
        payload = {
            "token_id": refresh_token_id,
            "user_id": user.user_id,
            "session_id": persisted_session_id,
            "token_type": "refresh",
            "access_context": access_context,
            "iat": int(current_time.timestamp()),
            "exp": int(expiration_time.timestamp()),
        }
        encoded_payload = self._encode_segment(payload)
        signature = self._sign(encoded_payload, self._refresh_secret_key)
        refresh_token = f"{encoded_payload}.{signature}"
        token_hash = self.hash_refresh_token(refresh_token)

        record: dict[str, Any] = {
            "refreshTokenId": refresh_token_id,
            "userId": user.user_id,
            "userEmail": user.email,
            "userStatus": user.status.value,
            "userRoles": list(user.roles),
            "sessionId": persisted_session_id,
            "issuedAt": current_time,
            "expiresAt": expiration_time,
            "tokenHash": token_hash,
            "status": "ACTIVE",
        }
        domain_record = RefreshToken.create(
            refresh_token_id=refresh_token_id,
            user_id=user.user_id,
            session_id=persisted_session_id,
            token_hash=token_hash,
            issued_at=current_time,
            refresh_token_ttl_seconds=self._refresh_token_ttl_seconds,
            user_roles=tuple(user.roles),
        )

        if access_context is not None:
            record["accessContext"] = access_context

        if persist:
            # Salva o registro de refresh token em memoria e no repositorio externo.
            self._persist_refresh_token_record(record, domain_record)

        return refresh_token

    def validate_refresh_token(
        self,
        refresh_token: str,
        user_id: str | None = None,
        session_id: str | None = None,
        access_context: str | None = None,
        current_time: datetime | None = None,
    ) -> User | None:
        """Valida um refresh token sem expor detalhes sensiveis ao consumidor."""

        payload = self.decode_refresh_token_payload(refresh_token, current_time=current_time)

        if payload is None:
            return None

        now = current_time or datetime.now(UTC)

        record = self._find_refresh_token_record(self.hash_refresh_token(refresh_token))

        if record is None:
            return None

        expires_at = self._read_datetime_field(record, "expiresAt", "expires_at")

        # Mantem a validade inclusiva exatamente no instante do vencimento.
        if now > expires_at:
            return None

        if self._is_revoked(record):
            return None

        stored_user_id = self._read_field(record, "userId", "user_id")
        stored_session_id = self._read_field(record, "sessionId", "session_id")
        stored_refresh_token_id = self._read_field(
            record,
            "refreshTokenId",
            "refresh_token_id",
            "tokenId",
            "token_id",
        )
        stored_access_context = self._read_optional_field(
            record,
            "accessContext",
            "access_context",
            "context",
        )

        if payload.get("token_id") != stored_refresh_token_id:
            return None

        if payload.get("user_id") != stored_user_id:
            return None

        if payload.get("session_id") != stored_session_id:
            return None

        if stored_access_context is not None and payload.get("access_context") != stored_access_context:
            return None

        if user_id is not None and stored_user_id != user_id:
            return None

        if session_id is not None and stored_session_id != session_id:
            return None

        if access_context is not None and stored_access_context != access_context:
            return None

        validated_user = User(
            user_id=stored_user_id,
            email=self._read_optional_field(record, "userEmail", "user_email") or "",
            password_hash="",
            status=self._read_user_status(record),
            roles=tuple(self._read_optional_field(record, "userRoles", "user_roles") or ()),
        )

        return validated_user

    def decode_refresh_token_payload(
        self,
        refresh_token: str,
        current_time: datetime | None = None,
    ) -> dict[str, Any] | None:
        """Valida assinatura, tipo e exp do refresh token e retorna seu payload."""

        payload = self._decode_refresh_token(refresh_token)

        if payload is None:
            return None

        now = current_time or datetime.now(UTC)

        if not self._is_payload_valid_at(payload, now):
            return None

        if payload.get("token_type") != "refresh":
            return None

        return payload

    def validate_access_token(
        self,
        access_token: str,
        user_id: str | None = None,
        session_id: str | None = None,
        current_time: datetime | None = None,
    ) -> dict[str, Any] | None:
        """Valida um access token e retorna o payload seguro para uso interno."""

        payload = self._decode_access_token(access_token)

        if payload is None:
            return None

        now = current_time or datetime.now(UTC)

        if not self._is_payload_valid_at(payload, now):
            return None

        if payload.get("token_type") != "access":
            return None

        if user_id is not None and payload.get("user_id", payload.get("sub")) != user_id:
            return None

        if session_id is not None and payload.get("session_id") != session_id:
            return None

        return payload

    def _encode_segment(self, value: dict[str, object]) -> str:
        """Serializa um segmento JWT em JSON compacto e base64url."""

        raw_bytes = json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
        return base64.urlsafe_b64encode(raw_bytes).rstrip(b"=").decode("utf-8")

    def _sign(self, signing_input: str, secret_key: bytes) -> str:
        """Assina o conteudo do token usando HMAC SHA-256."""

        if self._algorithm != "HS256":
            raise ValueError("Apenas HS256 e suportado nesta etapa do RF-A02.")

        signature = hmac.new(
            secret_key,
            signing_input.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return base64.urlsafe_b64encode(signature).rstrip(b"=").decode("utf-8")

    def hash_refresh_token(self, refresh_token: str) -> str:
        """Gera o hash persistivel do refresh token sem armazenar o valor bruto.

        Usa HMAC SHA-256 com o pepper de REFRESH_TOKEN_PEPPER, conforme o ADR-005:
        sem o pepper, o hash gravado no banco nao permite testar tokens candidatos.
        """

        return hmac.new(
            self._refresh_token_pepper,
            refresh_token.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _hash_token(self, refresh_token: str) -> str:
        """Alias interno mantido para compatibilidade temporaria de testes antigos."""

        return self.hash_refresh_token(refresh_token)

    def _decode_access_token(self, access_token: str) -> dict[str, Any] | None:
        """Valida formato, assinatura e payload do access token."""

        token_parts = access_token.split(".")

        if len(token_parts) != 3:
            return None

        encoded_header, encoded_payload, provided_signature = token_parts
        signing_input = f"{encoded_header}.{encoded_payload}"
        expected_signature = self._sign(signing_input, self._jwt_secret_key)

        if not hmac.compare_digest(provided_signature, expected_signature):
            return None

        try:
            header_bytes = self._decode_segment(encoded_header)
            header = json.loads(header_bytes.decode("utf-8"))
            payload_bytes = self._decode_segment(encoded_payload)
            payload = json.loads(payload_bytes.decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            return None

        if not isinstance(header, dict) or not isinstance(payload, dict):
            return None

        if header.get("alg") != self._algorithm or header.get("typ") != "JWT":
            return None

        return payload

    def _decode_refresh_token(self, refresh_token: str) -> dict[str, Any] | None:
        """Valida formato, assinatura e payload do refresh token."""

        token_parts = refresh_token.split(".")

        if len(token_parts) != 2:
            return None

        encoded_payload, provided_signature = token_parts
        expected_signature = self._sign(encoded_payload, self._refresh_secret_key)

        # Rejeita token manipulado sem expor qual parte falhou na validacao.
        if not hmac.compare_digest(provided_signature, expected_signature):
            return None

        try:
            payload_bytes = self._decode_segment(encoded_payload)
            payload = json.loads(payload_bytes.decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            return None

        if not isinstance(payload, dict):
            return None

        return payload

    def _is_payload_valid_at(self, payload: dict[str, Any], current_time: datetime) -> bool:
        """Valida a presenca e expiracao basica de claims temporais."""

        issued_at = payload.get("iat")
        expires_at = payload.get("exp")

        if not isinstance(issued_at, int) or not isinstance(expires_at, int):
            return False

        return int(current_time.timestamp()) <= expires_at

    def _decode_segment(self, encoded_value: str) -> bytes:
        """Decodifica um segmento JWT em bytes, ajustando o padding de base64url."""

        padded_value = encoded_value + "=" * (-len(encoded_value) % 4)
        return base64.urlsafe_b64decode(padded_value.encode("utf-8"))

    def _persist_refresh_token_record(
        self,
        record: dict[str, Any],
        domain_record: RefreshToken,
    ) -> None:
        """Mantem o registro salvo localmente e encaminha para o repositorio configurado."""

        self._saved_refresh_token_records.append(record)

        if self._refresh_token_repository is not None:
            if hasattr(self._refresh_token_repository, "find_by_hash"):
                self._refresh_token_repository.save(domain_record)
                return

            self._refresh_token_repository.save(record)

    def _find_refresh_token_record(self, token_hash: str) -> PersistedRefreshTokenRecord | None:
        """Localiza o registro persistido do refresh token a partir do hash."""

        if self._refresh_token_repository is not None and hasattr(
            self._refresh_token_repository,
            "find_by_hash",
        ):
            find_by_hash = getattr(self._refresh_token_repository, "find_by_hash")
            record = find_by_hash(token_hash)

            if record is not None:
                return record

        if self._refresh_token_repository is not None and hasattr(
            self._refresh_token_repository,
            "SavedRecords",
        ):
            saved_records = getattr(self._refresh_token_repository, "SavedRecords")

            for record in reversed(saved_records):
                if self._read_optional_field(record, "tokenHash", "token_hash") == token_hash:
                    return record

        for record in reversed(self._saved_refresh_token_records):
            if self._read_optional_field(record, "tokenHash", "token_hash") == token_hash:
                return record

        return None

    def _read_field(self, record: PersistedRefreshTokenRecord, *field_names: str) -> Any:
        """Lê um campo obrigatorio aceitando variacoes de nome do armazenamento."""

        for field_name in field_names:
            if isinstance(record, dict) and field_name in record:
                return record[field_name]

            if hasattr(record, field_name):
                return getattr(record, field_name)

        raise KeyError(f"Campo obrigatorio ausente no registro: {field_names!r}")

    def _read_optional_field(
        self,
        record: PersistedRefreshTokenRecord,
        *field_names: str,
    ) -> Any | None:
        """Lê um campo opcional aceitando variacoes de nome do armazenamento."""

        for field_name in field_names:
            if isinstance(record, dict) and field_name in record:
                return record[field_name]

            if hasattr(record, field_name):
                return getattr(record, field_name)

        return None

    def _read_datetime_field(self, record: PersistedRefreshTokenRecord, *field_names: str) -> datetime:
        """Normaliza a leitura de campos datetime do registro persistido."""

        value = self._read_field(record, *field_names)

        if isinstance(value, datetime):
            return value

        if isinstance(value, str):
            return datetime.fromisoformat(value)

        raise TypeError(f"Campo de data invalido para {field_names!r}: {type(value)!r}")

    def _read_user_status(self, record: PersistedRefreshTokenRecord) -> Any:
        """Reconstrói o status do usuario salvo no refresh token."""

        from auth_api.domain.user import UserStatus

        raw_status = self._read_optional_field(record, "userStatus", "user_status")

        if raw_status is None:
            return UserStatus.ACTIVE

        return UserStatus(raw_status)

    def _is_revoked(self, record: PersistedRefreshTokenRecord) -> bool:
        """Interpreta campos opcionais de revogacao sem exigir um modelo final."""

        revoked_at = self._read_optional_field(record, "revokedAt", "revoked_at")

        if revoked_at is not None:
            return True

        status = self._read_optional_field(record, "status")

        if hasattr(status, "value"):
            status = status.value

        return status in {"REVOKED", "ROTATED", "REUSED", "EXPIRED", "REVOGADO"}
