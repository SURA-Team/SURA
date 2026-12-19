"""`getMyProfile` e `completeMyRegistration` (`/api/v1/users/me`, TASK-USER-021).

Fica num modulo proprio, como a transferencia, com os schemas, as dependencias e o
tratamento do `USER_CPF_ALREADY_IN_USE` e do `USER_CPF_ATTEMPTS_EXCEEDED` (ADR-057). O
router entra no app antes do de `/{id}`, para
`me` nao ser lido como identificador em `getUser`.
"""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Body, Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from sura_common.formats import REASONS as FORMAT_REASONS
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_audit_trail,
    get_chat_member_sync,
    get_correlation_id,
    get_principal,
    get_session_factory,
    get_structure_directory,
    get_user_directory,
    get_users_settings,
)
from users_api.api.errors import (
    SERVICE_UNAVAILABLE_CODE,
    SERVICE_UNAVAILABLE_MESSAGE,
    error_response,
)
from users_api.api.formats import Phone, PostalCode
from users_api.api.routes import _present_user, _validate_query
from users_api.api.schemas import NoQuery
from users_api.application.errors import (
    CpfAlreadyInUseError,
    CpfAttemptsExceededError,
    CpfRefusalsUnavailableError,
    InvalidFieldError,
    ProfilePhotoUnavailableError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.chat_member_sync import ChatMemberSync
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.self_registration import SelfProfileRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.self_registration_service import (
    SelfProfileView,
    SelfRegistrationService,
)
from users_api.domain.permissions import Principal
from users_api.domain.registration import (
    CPF_PATTERN,
    STATE_PATTERN,
    UNSET,
    PersonalAddress,
    ProfileUpdate,
    Registration,
    is_valid_cpf,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.files_api_profile_photo_links import (
    FilesApiProfilePhotoLinksClient,
)
from users_api.infrastructure.clients.files_api_profile_photo_status import (
    FilesApiProfilePhotoStatusClient,
)
from users_api.infrastructure.clients.service_token import (
    FILES_AUDIENCE,
    build_service_token_provider,
    service_token_for,
)
from users_api.infrastructure.postgres_self_profile_repository import (
    PostgresSelfProfileRepository,
)

USER_CPF_ALREADY_IN_USE_CODE = "USER_CPF_ALREADY_IN_USE"
USER_CPF_ALREADY_IN_USE_MESSAGE = "Este CPF já está cadastrado."
# Limite de recusas por CPF em uso (ADR-057), resposta `CpfAttemptsExceeded`.
USER_CPF_ATTEMPTS_EXCEEDED_CODE = "USER_CPF_ATTEMPTS_EXCEEDED"
USER_CPF_ATTEMPTS_EXCEEDED_MESSAGE = (
    "Muitas tentativas com CPF já cadastrado. Tente de novo mais tarde."
)

self_registration_router = APIRouter(prefix="/api/v1/users", tags=["Perfil próprio"])

# Sem caracteres de controle, como os demais textos do servico. `strip_whitespace` faz o
# campo so com espacos ser recusado pelo `min_length` ("nao vazio", FEAT-USER-013).
Text = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, pattern=r"^[^\x00-\x1f\x7f]+$"),
]


class AddressInput(BaseModel):
    """`Address` do contrato; numero e complemento opcionais."""

    model_config = ConfigDict(extra="forbid")

    # Com ou sem mascara; gravado com os 8 digitos (SPEC-021). A consulta de endereco
    # por CEP continua com o padrao do ADR-027.
    postalCode: PostalCode
    street: Text
    number: Text | None = None
    complement: Text | None = None
    district: Text
    city: Text
    state: Annotated[str, StringConstraints(pattern=STATE_PATTERN)]

    def to_domain(self) -> PersonalAddress:
        return PersonalAddress(
            postal_code=self.postalCode,
            street=self.street,
            district=self.district,
            city=self.city,
            state=self.state,
            number=self.number,
            complement=self.complement,
        )


class RegistrationInput(BaseModel):
    """`RegistrationInput` do contrato. Campos desconhecidos sao recusados (ADR-011).

    O telefone segue a SPEC-021 (DOC-062, q4): com DDD, aceito com mascara e com `+55`,
    e gravado so com os digitos, sem o codigo do pais.
    """

    model_config = ConfigDict(extra="forbid")

    firstName: Text
    lastName: Text
    cpf: Annotated[str, StringConstraints(pattern=CPF_PATTERN)]
    phone: Phone
    address: AddressInput
    photoFileId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None

    @field_validator("cpf")
    @classmethod
    def _cpf_valido(cls, value: str) -> str:
        if not is_valid_cpf(value):
            raise ValueError("CPF invalido.")
        return value

    def to_domain(self) -> Registration:
        address = self.address
        return Registration(
            first_name=self.firstName,
            last_name=self.lastName,
            cpf=self.cpf,
            phone=self.phone,
            address=PersonalAddress(
                postal_code=address.postalCode,
                street=address.street,
                district=address.district,
                city=address.city,
                state=address.state,
                number=address.number,
                complement=address.complement,
            ),
            photo_file_id=self.photoFileId,
        )


class ProfileUpdateInput(BaseModel):
    """`ProfileUpdateInput` do contrato: so os campos que o proprio usuario altera.

    Nome, sobrenome, CPF, e-mail, vinculo e admissao nao fazem parte do corpo e sao
    recusados (ADR-011). Os documentos e os demais dados opcionais ficam fora desta
    entrega (INV-001, TASK-USER-032). So os campos enviados sao alterados: `phone` e
    `address` nunca vem nulos; `photoFileId` e `birthDate` aceitam `null` para remover.
    """

    model_config = ConfigDict(extra="forbid")

    # Mesma regra do autocadastro (SPEC-021); so validado quando enviado (FR-010).
    phone: Phone | None = None
    address: AddressInput | None = None
    photoFileId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None
    birthDate: date | None = None

    @field_validator("phone", "address", mode="before")
    @classmethod
    def _sem_nulo(cls, value: object) -> object:
        # `phone` e `address` nao aceitam `null`: o campo omitido ja nao e enviado.
        if value is None:
            raise ValueError("Campo nulo.")
        return value

    @model_validator(mode="after")
    def _ao_menos_um_campo(self) -> ProfileUpdateInput:
        if not self.model_fields_set:
            raise ValueError("Informe ao menos um campo.")
        return self

    def to_domain(self) -> ProfileUpdate:
        sent = self.model_fields_set
        return ProfileUpdate(
            phone=self.phone if "phone" in sent else UNSET,
            address=self.address.to_domain() if self.address is not None else UNSET,
            photo_file_id=self.photoFileId if "photoFileId" in sent else UNSET,
            birth_date=self.birthDate if "birthDate" in sent else UNSET,
        )


def get_self_profile_repository() -> SelfProfileRepository:
    return PostgresSelfProfileRepository(get_session_factory())


@lru_cache
def get_files_api_links_client() -> FilesApiProfilePhotoLinksClient:
    settings = get_users_settings()

    return FilesApiProfilePhotoLinksClient(
        client=httpx.Client(
            base_url=settings.files_api_base_url,
            timeout=settings.files_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.files_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.files_api_circuit_reset_seconds,
        ),
        max_retries=settings.files_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), FILES_AUDIENCE),
    )


@lru_cache
def get_files_api_photo_status_client() -> FilesApiProfilePhotoStatusClient:
    """Situacao da verificacao da foto em `issueFileReadUrl` (SPEC-017, T065)."""

    settings = get_users_settings()

    return FilesApiProfilePhotoStatusClient(
        client=httpx.Client(
            base_url=settings.files_api_base_url,
            timeout=settings.files_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.files_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.files_api_circuit_reset_seconds,
        ),
        max_retries=settings.files_api_max_retries,
        env=settings.sura_env,
        service_tokens=build_service_token_provider(settings),
    )


def get_self_registration_service(
    repository: Annotated[SelfProfileRepository, Depends(get_self_profile_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    chat_members: Annotated[ChatMemberSync, Depends(get_chat_member_sync)],
) -> SelfRegistrationService:
    return SelfRegistrationService(repository, users, structure, audit_trail, chat_members)


PrincipalDep = Annotated[Principal, Depends(get_principal)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
ServiceDep = Annotated[SelfRegistrationService, Depends(get_self_registration_service)]
LinksClientDep = Annotated[FilesApiProfilePhotoLinksClient, Depends(get_files_api_links_client)]
PhotoStatusClientDep = Annotated[
    FilesApiProfilePhotoStatusClient, Depends(get_files_api_photo_status_client)
]


@self_registration_router.get("/me", operation_id="getMyProfile")
def get_my_profile(
    request: Request,
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: ServiceDep,
    photo_status_client: PhotoStatusClientDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """O proprio perfil, inclusive CPF e endereco; passa o convidado a cadastro pendente."""

    _validate_query(NoQuery, request)
    profile = service.my_profile(
        principal,
        access_token,
        correlation_id,
        photo_status_client.for_request(access_token, correlation_id),
    )

    return build_success_response(_present_self(profile))


@self_registration_router.patch("/me", operation_id="updateMyProfile")
def update_my_profile(
    request: Request,
    body: Annotated[dict[str, Any], Body()],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: ServiceDep,
    links_client: LinksClientDep,
    photo_status_client: PhotoStatusClientDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Edita os dados do proprio perfil; exige a situacao `active` (FEAT-USER-014).

    Uma foto nova e vinculada no Servico de Arquivos antes de gravar (SPEC-017, D5).
    """

    _validate_query(NoQuery, request)
    update = _validate_profile_update(body)
    profile = service.update_profile(
        principal,
        update.to_domain(),
        access_token,
        correlation_id,
        links_client.for_request(access_token, correlation_id),
        photo_status_client.for_request(access_token, correlation_id),
    )

    return build_success_response(_present_self(profile))


@self_registration_router.post("/me/registration", operation_id="completeMyRegistration")
def complete_my_registration(
    request: Request,
    body: Annotated[dict[str, Any], Body()],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: ServiceDep,
    links_client: LinksClientDep,
    photo_status_client: PhotoStatusClientDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Conclui o autocadastro; o usuario passa a `active` (FEAT-USER-013)."""

    _validate_query(NoQuery, request)
    registration = _validate_registration(body)
    profile = service.complete(
        principal,
        registration.to_domain(),
        links_client.for_request(access_token, correlation_id),
        access_token,
        correlation_id,
        photo_status_client.for_request(access_token, correlation_id),
    )

    return build_success_response(_present_self(profile))


def _validate_profile_update(body: dict[str, Any]) -> ProfileUpdateInput:
    """Valida o corpo e informa o campo recusado; sem campo (corpo vazio) vira 400 simples."""

    try:
        return ProfileUpdateInput.model_validate(body)
    except ValidationError as exc:
        [first, *_] = exc.errors()
        field = ".".join(str(part) for part in first["loc"] if isinstance(part, str))
        if not field:
            raise RequestValidationError(exc.errors()) from exc
        raise InvalidFieldError(field, _format_reason(first)) from exc


def _validate_registration(body: dict[str, Any]) -> RegistrationInput:
    """Valida o corpo e informa os campos recusados com o caminho completo, como
    `address.postalCode`, que o aplicativo usa para voltar a etapa do campo.

    `details.fields` traz todos os campos recusados, sem repeticao, na ordem do corpo
    do contrato; `details.field` e `details.reason` se referem ao primeiro (SPEC-017,
    FR-002 e D3 do plano).
    """

    try:
        return RegistrationInput.model_validate(body)
    except ValidationError as exc:
        errors = exc.errors()
        fields: list[str] = []
        for error in errors:
            path = _field_path(error)
            if path and path not in fields:
                fields.append(path)
        first = errors[0]
        raise InvalidFieldError(
            _field_path(first), _format_reason(first), tuple(fields)
        ) from exc


def _field_path(error: Any) -> str:
    """Caminho do campo recusado, como `address.postalCode`, sem os indices de lista."""

    return ".".join(str(part) for part in error["loc"] if isinstance(part, str))


def _format_reason(error: Any) -> str | None:
    """Motivo da recusa nos campos da SPEC-021, para `details.reason` (pesquisa D6)."""

    reason = error.get("type")
    return reason if reason in FORMAT_REASONS else None


def _present_self(profile: SelfProfileView) -> dict[str, Any]:
    """`User` com os campos restritos, que o proprio usuario sempre ve (`getMyProfile`)."""

    item = _present_user(profile.view, with_manager=True, with_full_email=True)
    personal = profile.personal
    if personal.cpf is not None:
        item["cpf"] = personal.cpf
    if personal.phone is not None:
        item["phone"] = personal.phone
    if personal.address is not None:
        address = personal.address
        item["address"] = {
            "postalCode": address.postal_code,
            "street": address.street,
            **({"number": address.number} if address.number is not None else {}),
            **({"complement": address.complement} if address.complement is not None else {}),
            "district": address.district,
            "city": address.city,
            "state": address.state,
        }
    if personal.photo_file_id is not None:
        item["photoFileId"] = personal.photo_file_id
        # Situacao da verificacao; omitida quando Arquivos nao responde (SPEC-017).
        if profile.photo_status is not None:
            item["photoStatus"] = profile.photo_status
    if personal.birth_date is not None:
        item["birthDate"] = personal.birth_date.isoformat()

    return item


def register_self_registration_error_handlers(app: FastAPI) -> None:
    async def on_cpf_in_use(request: Request, exc: CpfAlreadyInUseError) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_409_CONFLICT,
            USER_CPF_ALREADY_IN_USE_CODE,
            USER_CPF_ALREADY_IN_USE_MESSAGE,
        )

    async def on_cpf_attempts_exceeded(
        request: Request, exc: CpfAttemptsExceededError
    ) -> JSONResponse:
        del request
        response = error_response(
            status.HTTP_429_TOO_MANY_REQUESTS,
            USER_CPF_ATTEMPTS_EXCEEDED_CODE,
            USER_CPF_ATTEMPTS_EXCEEDED_MESSAGE,
        )
        response.headers["Retry-After"] = str(exc.retry_after_seconds)
        return response

    # A foto sem resposta de Arquivos e a recusa por CPF que nao pode ser contada
    # (*fail closed*, ADR-057) respondem 503.
    async def on_unavailable(request: Request, exc: Exception) -> JSONResponse:
        del request, exc
        return error_response(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            SERVICE_UNAVAILABLE_CODE,
            SERVICE_UNAVAILABLE_MESSAGE,
        )

    app.add_exception_handler(CpfAlreadyInUseError, on_cpf_in_use)
    app.add_exception_handler(CpfAttemptsExceededError, on_cpf_attempts_exceeded)
    app.add_exception_handler(ProfilePhotoUnavailableError, on_unavailable)
    app.add_exception_handler(CpfRefusalsUnavailableError, on_unavailable)
