"""Port da unidade transacional do refresh de sessao (TASK-AUTH-015)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.session import Session

SessionRefreshOutcomeKind = Literal["same_session", "new_session", "conflict", "denied"]


@dataclass(frozen=True, slots=True)
class RefreshTarget:
    """Sessao que recebera o refresh token sucessor, ja decidida pela unidade."""

    session_id: str
    user_id: str
    device_id: str | None


@dataclass(frozen=True, slots=True)
class RefreshArtifacts:
    """Material da renovacao vencedora, produzido ANTES do commit.

    `replacement` e o registro persistivel do refresh token; `refresh_token` e o valor
    bruto, que nunca e persistido; `access_token` e o JWT da sessao escolhida.
    """

    access_token: str
    refresh_token: str
    replacement: RefreshToken


class RefreshArtifactsFactory(Protocol):
    """Produz o material da resposta enquanto a transacao ainda esta aberta.

    CONTRATO ESTRITAMENTE LOCAL: so criptografia, identificadores, hash e objetos em
    memoria. E proibido rede, banco, auditoria ou HTTP, porque a fabrica roda com os
    locks de dispositivo e sessao segurados. Qualquer excecao desfaz toda a
    renovacao (rollback), sem material parcial.

    `decision_now` e o instante lido depois dos locks, e DEVE ser o `iat` do access token,
    o `issued_at` do refresh token e a base dos seus vencimentos.
    """

    def __call__(self, target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts: ...


@dataclass(frozen=True, slots=True)
class SessionRefreshRequest:
    """Pedido de renovacao.

    A decisao entre manter a sessao (`session_id`) ou criar a sucessora so pode ser
    tomada dentro da unidade, sob os locks. O chamador entrega apenas identificadores e a
    fabrica do material; nenhum token e gerado antes de a unidade decidir.
    """

    token_hash: str
    session_id: str
    user_id: str
    device_id: str | None
    # Identificador da sessao sucessora, usado somente se a sessao atual terminou por tempo.
    successor_session_id: str
    artifacts_factory: RefreshArtifactsFactory


@dataclass(frozen=True, slots=True)
class SessionRefreshOutcome:
    """Resultado da unidade.

    `decision_now` e o instante lido DEPOIS de os locks serem adquiridos. E o ponto de
    linearizacao: toda decisao temporal da unidade usa este instante, e nao o instante
    em que a requisicao comecou.
    """

    kind: SessionRefreshOutcomeKind
    decision_now: datetime
    # same_session: a sessao atual apos a renovacao. new_session: a sessao criada.
    # denied: a sessao como lida sob o lock (None se nao existe). conflict: idem.
    session: Session | None
    # Material do refresh vencedor, ja persistido. None sem sucesso.
    artifacts: RefreshArtifacts | None = None
    # True somente quando ESTA transacao efetivou ACTIVE -> EXPIRED.
    session_expired_now: bool = False
    # Motivo da negacao por dispositivo (reusa os motivos de auditoria ja
    # existentes). None quando a negacao vem do estado da sessao.
    denial_reason: str | None = None

    @property
    def replacement(self) -> RefreshToken | None:
        return self.artifacts.replacement if self.artifacts is not None else None


class SessionRefreshUnit(Protocol):
    """Decide e aplica, de forma atomica, uma renovacao de sessao.

    Ordem de locks: dispositivo -> sessao -> refresh token. Garante numa unica unidade
    transacional: revalidacao do dispositivo, decisao entre
    manter a sessao ou criar a sucessora, rotacao do refresh token, producao do material
    da resposta, persistencia do sucessor, `replaced_by_token_id`, atividade da sessao no
    sucesso, expiracao `ACTIVE -> EXPIRED` e criacao da sessao sucessora. Qualquer falha
    antes do commit desfaz tudo. Um refresh que nao vence a rotacao nao tem nenhum efeito
    e nao chama a fabrica de material.
    """

    def refresh(self, request: SessionRefreshRequest) -> SessionRefreshOutcome: ...
