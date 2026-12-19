"""Catalogo dos tipos de aviso do SURA (SPEC-040, D6; FR-003).

Uma entrada por tipo, com o modulo, a entrada na central, os textos da central e do push,
o destino do toque, os `params` aceitos e o som. Os textos sao os do data-model.md,
secao "Catalogo", que vem dos frames NOTIF 40.03, 40.08 e 40.09.

Conteudo minimo por construcao (FR-007, ADR-060 item 6): as funcoes do push recebem so
o nome de quem fez a acao, as quantidades do grupo e os `params` listados em
`push_params`, vazio nos quatro tipos da SPEC-040 e no de Arquivos. Nos tipos do
Chat (SPEC-028), o push le so o tipo e o nome da conversa. O destino do toque recebe
so identificadores: o item e os `params` de `target_id_params`.

Um tipo novo entra com uma entrada aqui e a linha no contrato (SC-005). Os tipos de teste
de `tests/support/stubs.py` entram num catalogo proprio, montado so nos testes.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

# Modulos de origem do aviso (`NotificationModule`).
MODULES = ("chat", "tasks", "files", "users", "profile")

# Consumidor de `publishNotifications` (ADR-031) e os modulos cujos tipos ele publica (D6).
CONSUMER_MODULES: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "usuarios": frozenset({"users"}),
        "arquivos": frozenset({"files", "profile"}),
        "chat": frozenset({"chat"}),
        "gerenciamento-de-tarefas": frozenset({"tasks"}),
    }
)

# Telas que o toque abre (`NotificationScreen`).
SCREEN_NOTIFICATION_CENTER = "notificationCenter"
SCREEN_FILE = "file"
SCREEN_REJECTED_FILE = "rejectedFile"
SCREEN_PROFILE_PHOTO = "profilePhoto"
SCREEN_TASK_DETAIL = "taskDetail"
SCREEN_EMERGENCY_ACCESS = "emergencyAccess"
# SPEC-028: a conversa do Chat, com `conversationId`.
SCREEN_CONVERSATION = "conversation"

# Som do push (D7): so o primeiro aviso do grupo toca, ou todos.
SOUND_FIRST_OF_GROUP = "first_of_group"
SOUND_ALWAYS = "always"

# Limites das colunas `notifications.title` e `notifications.summary` (data-model.md).
TITLE_MAX_LENGTH = 120
SUMMARY_MAX_LENGTH = 500
_ELLIPSIS = "…"

# Motivos do cancelamento de convite gravados pelo Servico de Usuarios (SPEC-010),
# listados em `NotificationType` do contrato.
INVITATION_REASONS = frozenset(
    {
        "property_inactivated",
        "sector_inactivated",
        "job_title_inactivated",
        "sector_removed_from_property_type",
        "job_title_removed_from_sector",
    }
)


@dataclass(frozen=True, slots=True)
class PushText:
    """Titulo e texto de um push."""

    title: str
    body: str


@dataclass(frozen=True, slots=True)
class PushContext:
    """O que os textos do push podem ler: nunca os `params` fora de `push_params`."""

    actor_name: str | None
    params: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class GroupContext:
    """Quantidades do grupo, contadas pelo servidor ou recebidas em `pendingCount` (D7).

    `count_by_type` traz quantos avisos de cada tipo o grupo tem, para o texto do envio de
    arquivos com liberados e recusados. `params` traz so os `params` de `push_params` do
    aviso mais recente do grupo, como no push de um aviso so (SPEC-028, D8).
    """

    count: int
    count_by_type: Mapping[str, int]
    actor_name: str | None
    params: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))


@dataclass(frozen=True, slots=True)
class Target:
    """Destino do toque: a tela e so identificadores (`NotificationTarget`)."""

    screen: str
    params: Mapping[str, str]


class InvalidParamsError(Exception):
    """`params` recusado: o nome do parametro vai em `param`, nunca o valor."""

    def __init__(self, param: str, reason: str | None) -> None:
        super().__init__(f"Parametro invalido: {param}")
        self.param = param
        self.reason = reason


SummaryFn = Callable[[Mapping[str, str], str | None], str]
PushFn = Callable[[PushContext], PushText]
GroupedPushFn = Callable[[GroupContext], PushText]
TargetFn = Callable[[str, Mapping[str, str]], Target]
ParamValidator = Callable[[str], bool]


@dataclass(frozen=True)
class CatalogEntry:
    """Um tipo de aviso (D6)."""

    type: str
    module: str
    in_center: bool
    title: str
    summary: SummaryFn
    push: PushFn
    push_grouped: GroupedPushFn
    target: TargetFn
    required_params: frozenset[str] = frozenset()
    optional_params: frozenset[str] = frozenset()
    push_params: frozenset[str] = frozenset()
    sound: str = SOUND_FIRST_OF_GROUP
    # Valores aceitos de um parametro, quando o contrato os fixa (o `reason` do convite).
    param_validators: Mapping[str, ParamValidator] = field(default_factory=dict)
    # Titulo da central que muda com o aviso (SPEC-028: repete o titulo do push). Sem ele,
    # a central usa `title`.
    center_title: SummaryFn | None = None
    # `params` que sao identificadores e tambem vao no destino do toque, alem do item.
    target_id_params: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if self.module not in MODULES:
            raise ValueError(f"Modulo desconhecido no catalogo: {self.module}")
        if not self.type.startswith(f"{self.module}."):
            raise ValueError(f"O tipo {self.type} deve comecar pelo modulo {self.module}.")
        if self.required_params & self.optional_params:
            raise ValueError(f"Parametro obrigatorio e opcional ao mesmo tempo em {self.type}.")
        if not self.target_id_params <= self.required_params:
            raise ValueError(f"target_id_params fora dos obrigatorios em {self.type}.")
        if not self.push_params <= self.allowed_params:
            raise ValueError(f"push_params fora dos parametros aceitos em {self.type}.")
        if self.sound not in {SOUND_FIRST_OF_GROUP, SOUND_ALWAYS}:
            raise ValueError(f"Som desconhecido em {self.type}.")

    @property
    def allowed_params(self) -> frozenset[str]:
        return self.required_params | self.optional_params

    def validate_params(self, params: Mapping[str, str]) -> None:
        """Recusa o parametro desconhecido, o obrigatorio ausente e o valor fora da lista."""

        for name in params:
            if name not in self.allowed_params:
                raise InvalidParamsError(name, None)
        for name in sorted(self.required_params):
            if name not in params:
                raise InvalidParamsError(name, "required")
        for name, validator in self.param_validators.items():
            if name in params and not validator(params[name]):
                raise InvalidParamsError(name, "invalid_format")

    def render_title(self, params: Mapping[str, str], actor_name: str | None) -> str:
        """Titulo do aviso na central: `title`, ou o de `center_title` quando houver."""

        if self.center_title is None:
            return self.title
        return _truncate(self.center_title(params, actor_name), TITLE_MAX_LENGTH)

    def render_summary(self, params: Mapping[str, str], actor_name: str | None) -> str:
        return _truncate(self.summary(params, actor_name), SUMMARY_MAX_LENGTH)

    def render_push(self, params: Mapping[str, str], actor_name: str | None) -> PushText:
        return self.push(PushContext(actor_name, self.push_view(params)))

    def push_view(self, params: Mapping[str, str]) -> Mapping[str, str]:
        """Os `params` que o push pode ler: so os de `push_params` (FR-007)."""

        return MappingProxyType({k: v for k, v in params.items() if k in self.push_params})


class UnknownTypeError(KeyError):
    """Tipo fora do catalogo."""


class Catalog:
    """Lista imutavel de entradas, uma por tipo."""

    def __init__(self, entries: Iterable[CatalogEntry]) -> None:
        by_type: dict[str, CatalogEntry] = {}
        for entry in entries:
            if entry.type in by_type:
                raise ValueError(f"Tipo repetido no catalogo: {entry.type}")
            by_type[entry.type] = entry
        self._entries = MappingProxyType(by_type)

    def __contains__(self, notification_type: object) -> bool:
        return notification_type in self._entries

    def __iter__(self) -> Iterator[CatalogEntry]:
        return iter(self._entries.values())

    def __len__(self) -> int:
        return len(self._entries)

    def get(self, notification_type: str) -> CatalogEntry:
        try:
            return self._entries[notification_type]
        except KeyError:
            raise UnknownTypeError(notification_type) from None

    @property
    def types(self) -> frozenset[str]:
        return frozenset(self._entries)

    def with_entries(self, *entries: CatalogEntry) -> Catalog:
        """Outro catalogo com as entradas acrescentadas; o original nao muda."""

        return Catalog([*self._entries.values(), *entries])


def modules_for_consumer(consumer: str) -> frozenset[str]:
    """Modulos cujos tipos o consumidor publica; o desconhecido nao publica nenhum."""

    return CONSUMER_MODULES.get(consumer, frozenset())


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - len(_ELLIPSIS)] + _ELLIPSIS


def _plural(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def _center_target(item_id: str, params: Mapping[str, str]) -> Target:
    del item_id, params
    return Target(SCREEN_NOTIFICATION_CENTER, MappingProxyType({}))


def _file_target(screen: str) -> TargetFn:
    def target(item_id: str, params: Mapping[str, str]) -> Target:
        del params
        return Target(screen, MappingProxyType({"fileId": item_id}))

    return target


def _fixed_push(title: str, body: str) -> PushFn:
    def push(context: PushContext) -> PushText:
        del context
        return PushText(title, body)

    return push


# --- users.invitationCancelled ---------------------------------------------------------

INVITATION_CANCELLED = "users.invitationCancelled"


def _invitation_summary(params: Mapping[str, str], actor_name: str | None) -> str:
    """Resumo do convite cancelado (data-model.md; cenario 3.3; DEC-115, q5).

    Os cinco motivos repetem a frase do frame 40.03, trocando so o fim. Sem o nome de
    quem fez a acao, ou sem o nome do setor ou do cargo quando o motivo o usa, o resumo
    termina em "foi cancelado.", sem a causa.
    """

    destination = f" para {params['propertyName']}" if params.get("propertyName") else ""
    base = f"O convite de {params['invitedEmail']}{destination} foi cancelado"
    cause = _invitation_cause(params.get("reason"), params.get("resourceName"))
    if actor_name and cause:
        return f"{base} porque {actor_name} {cause}."
    return f"{base}."


def _invitation_cause(reason: str | None, resource_name: str | None) -> str | None:
    """O fim da frase de cada motivo; `None` quando falta o nome que ele usa."""

    if reason == "property_inactivated":
        return "inativou a propriedade"
    if not resource_name:
        return None
    causes = {
        "sector_inactivated": f"inativou o setor {resource_name}",
        "job_title_inactivated": f"inativou o cargo {resource_name}",
        "sector_removed_from_property_type": (
            f"retirou o setor {resource_name} do tipo de propriedade"
        ),
        "job_title_removed_from_sector": f"retirou o cargo {resource_name} do setor",
    }
    return causes.get(reason or "")


def _invitation_grouped(context: GroupContext) -> PushText:
    if context.count <= 1:
        return PushText("Convite cancelado", "Um convite que você enviou foi cancelado.")
    return PushText(
        f"{context.count} convites cancelados",
        "Convites que você enviou foram cancelados.",
    )


# --- files.fileReleased e files.fileRejected -------------------------------------------

FILE_RELEASED = "files.fileReleased"
FILE_REJECTED = "files.fileRejected"


def _file_grouped(single: PushText) -> GroupedPushFn:
    """Push do envio de varios arquivos (frame 40.09; D7 e D19).

    Com um aviso so, o texto e o do proprio tipo. Com mais, "{n} arquivos verificados" e
    as quantidades de liberados e de recusados; quando uma delas e zero, so a outra.
    """

    def grouped(context: GroupContext) -> PushText:
        if context.count <= 1:
            return single
        released = context.count_by_type.get(FILE_RELEASED, 0)
        rejected = context.count_by_type.get(FILE_REJECTED, 0)
        parts = []
        if released:
            parts.append(_plural(released, "liberado", "liberados"))
        if rejected:
            parts.append(_plural(rejected, "recusado", "recusados"))
        return PushText(f"{context.count} arquivos verificados", f"{' e '.join(parts)}.")

    return grouped


_FILE_RELEASED_PUSH = PushText("Arquivo liberado", "Um arquivo que você enviou foi liberado.")
_FILE_REJECTED_PUSH = PushText("Arquivo recusado", "Um arquivo que você enviou foi recusado.")

# --- profile.photoRejected -------------------------------------------------------------

PHOTO_REJECTED = "profile.photoRejected"
_PHOTO_REJECTED_PUSH = PushText("Foto de perfil recusada", "Envie outra foto no seu perfil.")

# --- tasks.* (SPEC-037) ----------------------------------------------------------------
#
# Publicados pelo Servico de Tarefas, sem `params` (SPEC-037, D2): o push le so o nome de
# quem agiu e a quantidade do grupo, nunca o titulo nem a descricao da tarefa (FR-007).
# Os textos do push sao os do frame TAR 37.10. O resumo da central e a frase com o autor,
# nos avisos de mudanca, e o texto do push, nos de prazo (SPEC-037, D11).

TASK_ASSIGNED = "tasks.taskAssigned"
TASK_COMPLETED = "tasks.taskCompleted"
TASK_RETURNED = "tasks.taskReturned"
TASK_REASSIGNED = "tasks.taskReassigned"
TASK_DUE_DATE_CHANGED = "tasks.dueDateChanged"
TASK_DUE_EVE = "tasks.dueEve"
TASK_DUE_TODAY = "tasks.dueToday"
TASK_OVERDUE = "tasks.taskOverdue"

TASK_CHANGE_TYPES = (
    TASK_ASSIGNED,
    TASK_COMPLETED,
    TASK_RETURNED,
    TASK_REASSIGNED,
    TASK_DUE_DATE_CHANGED,
)
TASK_DEADLINE_TYPES = (TASK_DUE_EVE, TASK_DUE_TODAY, TASK_OVERDUE)
# Texto do push agrupado de prazo (TAR 37.03).
_TASKS_GROUPED_BODY = "Toque para ver em Minhas tarefas."


def _task_target(item_id: str, params: Mapping[str, str]) -> Target:
    del params
    return Target(SCREEN_TASK_DETAIL, MappingProxyType({"taskId": item_id}))


def _task_change_entry(
    notification_type: str,
    *,
    title: str,
    push_title: Callable[[str], str],
    push_body: str,
    summary: Callable[[str], str],
    summary_without_actor: str,
) -> CatalogEntry:
    """Aviso do que muda na tarefa (historia 2): um por vez, porque cada um tem autor.

    Sem o nome de quem agiu (a transferencia feita pelo sistema ou a pessoa fora do
    diretorio), o push usa o titulo do tipo e o resumo, a frase sem autor.
    """

    def push(context: PushContext) -> PushText:
        if context.actor_name:
            return PushText(push_title(context.actor_name), push_body)
        return PushText(title, push_body)

    def grouped(context: GroupContext) -> PushText:
        # Sem `groupKey`, o grupo e o tipo com o item: o texto continua o de um aviso.
        return push(PushContext(context.actor_name, MappingProxyType({})))

    return CatalogEntry(
        type=notification_type,
        module="tasks",
        in_center=True,
        title=title,
        summary=lambda params, actor: summary(actor) if actor else summary_without_actor,
        push=push,
        push_grouped=grouped,
        target=_task_target,
    )


def _task_deadline_entry(
    notification_type: str,
    *,
    title: str,
    body: str,
    grouped_title: Callable[[int], str],
) -> CatalogEntry:
    """Aviso de prazo (historia 1): os do mesmo tipo e horario saem num push so (D10)."""

    single = PushText(title, body)

    def grouped(context: GroupContext) -> PushText:
        if context.count <= 1:
            return single
        return PushText(grouped_title(context.count), _TASKS_GROUPED_BODY)

    return CatalogEntry(
        type=notification_type,
        module="tasks",
        in_center=True,
        title=title,
        summary=lambda params, actor: body,
        push=_fixed_push(title, body),
        push_grouped=grouped,
        target=_task_target,
    )


TASK_ENTRIES: tuple[CatalogEntry, ...] = (
    _task_change_entry(
        TASK_ASSIGNED,
        title="Nova tarefa",
        push_title=lambda actor: f"{actor} te enviou uma tarefa",
        push_body="Toque para ver os detalhes.",
        summary=lambda actor: f"{actor} te enviou uma tarefa.",
        summary_without_actor="Uma tarefa foi passada para você.",
    ),
    _task_change_entry(
        TASK_COMPLETED,
        title="Tarefa concluída",
        push_title=lambda actor: f"{actor} concluiu uma tarefa",
        push_body="Uma tarefa que você enviou foi concluída.",
        summary=lambda actor: f"{actor} concluiu uma tarefa que você enviou.",
        summary_without_actor="Uma tarefa que você enviou foi concluída.",
    ),
    _task_change_entry(
        TASK_RETURNED,
        title="Tarefa devolvida",
        push_title=lambda actor: f"{actor} devolveu uma tarefa",
        push_body="Toque para ver o motivo.",
        summary=lambda actor: f"{actor} devolveu uma tarefa que você enviou.",
        summary_without_actor="Uma tarefa que você enviou foi devolvida.",
    ),
    _task_change_entry(
        TASK_REASSIGNED,
        title="Tarefa passada a outra pessoa",
        push_title=lambda actor: f"{actor} passou uma tarefa para outra pessoa",
        push_body="Essa tarefa não está mais com você.",
        summary=lambda actor: f"{actor} passou uma tarefa sua para outra pessoa.",
        summary_without_actor="Uma tarefa sua foi passada para outra pessoa.",
    ),
    _task_change_entry(
        TASK_DUE_DATE_CHANGED,
        title="Prazo alterado",
        push_title=lambda actor: f"{actor} mudou o prazo de uma tarefa",
        push_body="Toque para ver o novo prazo.",
        summary=lambda actor: f"{actor} mudou o prazo de uma tarefa sua.",
        summary_without_actor="O prazo de uma tarefa sua mudou.",
    ),
    _task_deadline_entry(
        TASK_DUE_EVE,
        title="Prazo amanhã",
        body="Você tem uma tarefa com prazo para amanhã.",
        grouped_title=lambda count: f"{count} tarefas com prazo amanhã",
    ),
    _task_deadline_entry(
        TASK_DUE_TODAY,
        title="Prazo hoje",
        body="Uma tarefa sua vence hoje.",
        grouped_title=lambda count: f"{count} tarefas com prazo hoje",
    ),
    _task_deadline_entry(
        TASK_OVERDUE,
        title="Tarefa atrasada",
        body="O prazo de uma tarefa sua venceu.",
        grouped_title=lambda count: f"{count} tarefas atrasadas",
    ),
)


# --- files.emergencyAccessOpened -------------------------------------------------------

# Aviso aos responsaveis da unidade dona (SPEC-002, FR-018; ARQ 02.43). O item e o acesso
# de emergencia. O push nao leva o nome da pasta nem o motivo (ADR-060).
EMERGENCY_ACCESS_OPENED = "files.emergencyAccessOpened"
_EMERGENCY_PUSH = PushText(
    "Acesso de emergência",
    "O administrador abriu um acesso de emergência em uma pasta sua.",
)


def _is_identifier(value: str) -> bool:
    """Cabe no destino do toque: ate 64 caracteres, sem espaco (`NotificationTarget`)."""

    return 0 < len(value) <= 64 and not any(char.isspace() for char in value)


def _emergency_summary(params: Mapping[str, str], actor_name: str | None) -> str:
    del actor_name
    return (
        f"O administrador abriu às {params['openedTime']} para manutenção. "
        f"Vale até {params['expiresTime']}."
    )


def _emergency_target(item_id: str, params: Mapping[str, str]) -> Target:
    return Target(
        SCREEN_EMERGENCY_ACCESS,
        MappingProxyType({"folderId": params.get("folderId", ""), "emergencyAccessId": item_id}),
    )


# --- Chat: chat.message, chat.mention, chat.everyoneMention e chat.request -------------
#
# SPEC-028 (pesquisa R5; D6 a D8). Textos dos CHAT 28.03 e 28.04. O push le so o tipo e o
# nome da conversa (`conversationType` e `conversationName`); o evento do Chat nunca traz
# o texto da mensagem nem o nome de um anexo (FR-003 da SPEC-028; ADR-050).
#
# Sem o nome da conversa (o canal da propriedade sem resposta de Estrutura
# Organizacional), o titulo fica so com o remetente. Sem o nome do remetente, o titulo
# fica com o nome da conversa ou, sem ele, com o nome do modulo, "Chat". Os dois casos nao
# estao nos frames: o texto e provisorio, a espera da UX/UI.

CHAT_MESSAGE = "chat.message"
CHAT_MENTION = "chat.mention"
CHAT_EVERYONE_MENTION = "chat.everyoneMention"
CHAT_REQUEST = "chat.request"

CONVERSATION_TYPES = frozenset({"direct", "group", "channel"})
_CHAT_PARAMS = frozenset({"conversationType", "conversationName"})
_CHAT_MODULE_NAME = "Chat"
_NEW_MESSAGE = "Nova mensagem"
_REQUEST_TITLE = "Nova solicitação de conversa"


def _conversation_target(item_id: str, params: Mapping[str, str]) -> Target:
    del params
    return Target(SCREEN_CONVERSATION, MappingProxyType({"conversationId": item_id}))


def _is_direct(params: Mapping[str, str]) -> bool:
    return params.get("conversationType") == "direct"


def _conversation_name(params: Mapping[str, str]) -> str | None:
    # Na conversa 1 pra 1, o nome e o do remetente: o da conversa nao entra.
    return None if _is_direct(params) else params.get("conversationName") or None


def _sender_in_conversation(actor: str | None, params: Mapping[str, str]) -> str:
    """"Remetente em Nome da conversa"; so o remetente na 1 pra 1 ou sem o nome."""

    name = _conversation_name(params)
    if actor and name:
        return f"{actor} em {name}"
    return actor or name or _CHAT_MODULE_NAME


def _message_text(actor: str | None, params: Mapping[str, str], count: int) -> PushText:
    """CHAT 28.03: uma nao lida, ou `n` com o nome da conversa no grupo e no canal."""

    if count <= 1:
        return PushText(_sender_in_conversation(actor, params), _NEW_MESSAGE)
    title = _conversation_name(params) or actor or _CHAT_MODULE_NAME
    return PushText(title, f"{count} novas mensagens")


def _mention_text(actor: str | None, params: Mapping[str, str]) -> PushText:
    name = _conversation_name(params)
    title = f"{actor} mencionou você" if actor else name or _CHAT_MODULE_NAME
    return PushText(title, f"em {name}" if name else _NEW_MESSAGE)


def _everyone_text(actor: str | None, params: Mapping[str, str]) -> PushText:
    return PushText(_sender_in_conversation(actor, params), f"@todos · {_NEW_MESSAGE}")


def _request_text(actor: str | None, params: Mapping[str, str]) -> PushText:
    del params
    return PushText(
        _REQUEST_TITLE, f"{actor} quer conversar com você" if actor else _NEW_MESSAGE
    )


def _chat_entry(
    notification_type: str,
    text: Callable[[str | None, Mapping[str, str]], PushText],
    *,
    in_center: bool,
    with_params: bool = True,
) -> CatalogEntry:
    """Entrada de um tipo do Chat em que o grupo tem o mesmo texto de um aviso so.

    Mencao, @todos e solicitacao agrupam por mensagem (D7): o grupo so tem o mesmo aviso.
    Na central, o titulo e o resumo repetem o push (pesquisa R5).
    """

    return CatalogEntry(
        type=notification_type,
        module="chat",
        in_center=in_center,
        title=text(None, {}).title,
        summary=lambda params, actor: text(actor, params).body,
        push=lambda context: text(context.actor_name, context.params),
        push_grouped=lambda context: text(context.actor_name, context.params),
        target=_conversation_target,
        required_params=frozenset({"conversationType"}) if with_params else frozenset(),
        optional_params=frozenset({"conversationName"}) if with_params else frozenset(),
        push_params=_CHAT_PARAMS if with_params else frozenset(),
        sound=SOUND_ALWAYS,
        param_validators=(
            {"conversationType": CONVERSATION_TYPES.__contains__} if with_params else {}
        ),
        center_title=lambda params, actor: text(actor, params).title,
    )


_CHAT_ENTRIES: tuple[CatalogEntry, ...] = (
    CatalogEntry(
        type=CHAT_MESSAGE,
        module="chat",
        # Fora da central: quem conta as nao lidas e o Chat, em `pendingCount` (D7).
        in_center=False,
        title=_CHAT_MODULE_NAME,
        summary=lambda params, actor: _message_text(actor, params, 1).body,
        push=lambda context: _message_text(context.actor_name, context.params, 1),
        push_grouped=lambda context: _message_text(
            context.actor_name, context.params, context.count
        ),
        target=_conversation_target,
        required_params=frozenset({"conversationType"}),
        optional_params=frozenset({"conversationName"}),
        push_params=_CHAT_PARAMS,
        # Agrupa por conversa: so o primeiro push do grupo toca (CHAT 28.03).
        sound=SOUND_FIRST_OF_GROUP,
        param_validators={"conversationType": CONVERSATION_TYPES.__contains__},
    ),
    _chat_entry(CHAT_MENTION, _mention_text, in_center=True),
    _chat_entry(CHAT_EVERYONE_MENTION, _everyone_text, in_center=True),
    _chat_entry(CHAT_REQUEST, _request_text, in_center=True, with_params=False),
)


ENTRIES: tuple[CatalogEntry, ...] = (
    CatalogEntry(
        type=INVITATION_CANCELLED,
        module="users",
        in_center=True,
        title="Convite cancelado",
        summary=_invitation_summary,
        push=_fixed_push("Convite cancelado", "Um convite que você enviou foi cancelado."),
        push_grouped=_invitation_grouped,
        # DEC-115, q1: o toque deixa a pessoa na central e marca o aviso como lido.
        target=_center_target,
        required_params=frozenset({"invitedEmail", "reason"}),
        optional_params=frozenset({"propertyName", "resourceName"}),
        param_validators={"reason": INVITATION_REASONS.__contains__},
    ),
    CatalogEntry(
        type=FILE_RELEASED,
        module="files",
        in_center=True,
        title="Arquivo liberado",
        summary=lambda params, actor: f'"{params["fileName"]}" já aparece em Ver arquivos.',
        push=_fixed_push(_FILE_RELEASED_PUSH.title, _FILE_RELEASED_PUSH.body),
        push_grouped=_file_grouped(_FILE_RELEASED_PUSH),
        target=_file_target(SCREEN_FILE),
        required_params=frozenset({"fileName"}),
    ),
    CatalogEntry(
        type=FILE_REJECTED,
        module="files",
        in_center=True,
        title="Arquivo recusado",
        summary=lambda params, actor: f'"{params["fileName"]}" não foi liberado.',
        push=_fixed_push(_FILE_REJECTED_PUSH.title, _FILE_REJECTED_PUSH.body),
        push_grouped=_file_grouped(_FILE_REJECTED_PUSH),
        target=_file_target(SCREEN_REJECTED_FILE),
        required_params=frozenset({"fileName"}),
    ),
    CatalogEntry(
        type=PHOTO_REJECTED,
        module="profile",
        in_center=True,
        title="Foto de perfil recusada",
        summary=lambda params, actor: "Sua foto não foi aprovada. Envie outra no seu perfil.",
        push=_fixed_push(_PHOTO_REJECTED_PUSH.title, _PHOTO_REJECTED_PUSH.body),
        # Nao agrupa: sem `groupKey`, o grupo e o tipo com o item (D7).
        push_grouped=lambda context: _PHOTO_REJECTED_PUSH,
        target=lambda item_id, params: Target(SCREEN_PROFILE_PHOTO, MappingProxyType({})),
    ),
    *TASK_ENTRIES,
    CatalogEntry(
        type=EMERGENCY_ACCESS_OPENED,
        module="files",
        in_center=True,
        title="Acesso de emergência",
        center_title=lambda params, actor: f"Acesso de emergência em {params['folderName']}",
        summary=_emergency_summary,
        push=_fixed_push(_EMERGENCY_PUSH.title, _EMERGENCY_PUSH.body),
        # Nao agrupa: sem `groupKey`, o grupo e o tipo com o item (D7).
        push_grouped=lambda context: _EMERGENCY_PUSH,
        target=_emergency_target,
        required_params=frozenset({"folderId", "folderName", "openedTime", "expiresTime"}),
        target_id_params=frozenset({"folderId"}),
        param_validators={"folderId": _is_identifier},
    ),
    *_CHAT_ENTRIES,
)

# Destino do push agrupado de itens diferentes (DEC-115, q2): a central, com os avisos do
# grupo no topo. `groupId` e a chave do cartao, o SHA-256 do modulo com a chave do grupo,
# o mesmo valor que a central recebe em cada aviso; nao revela o item nem o grupo.
GROUPED_TARGET = Target(SCREEN_NOTIFICATION_CENTER, MappingProxyType({}))


def grouped_target(group_id: str) -> Target:
    """Destino do push agrupado: a central, com o grupo do cartao em `groupId`."""

    return Target(SCREEN_NOTIFICATION_CENTER, MappingProxyType({"groupId": group_id}))


CATALOG = Catalog(ENTRIES)
