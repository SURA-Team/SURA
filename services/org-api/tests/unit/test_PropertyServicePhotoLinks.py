"""Vinculo da foto da propriedade no Servico de Arquivos (TASK-ORG-022, ADR-015)."""

from __future__ import annotations

from property_fixtures import (
    ADMIN,
    ServiceContext,
    inactivate_current,
    property_data,
    property_update,
    update_current,
)

from org_api.domain.audit import AuditAction


def _failures(ctx: ServiceContext) -> list:
    return [event for event in ctx.audit.list_events() if not event.success]


def test_CadastroComFotoVinculaOArquivoAPropriedade(ctx: ServiceContext) -> None:
    view = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    assert ctx.links.calls == [("link", "file-001", view.property.property_id)]
    assert _failures(ctx) == []


def test_CadastroSemFotoNaoChamaOServicoDeArquivos(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data())

    assert ctx.links.calls == []


def test_TrocaDeFotoVinculaANovaEDesfazOVinculoDaAnterior(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))
    property_id = created.property.property_id
    ctx.links.calls.clear()

    update_current(ctx, ADMIN, property_id, property_update(photo_file_id="file-002"))

    assert ctx.links.calls == [
        ("link", "file-002", property_id),
        ("unlink", "file-001", property_id),
    ]


def test_RetiradaDaFotoDesfazOVinculoDaAnterior(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))
    property_id = created.property.property_id
    ctx.links.calls.clear()

    update_current(ctx, ADMIN, property_id, property_update(photo_file_id=None))

    assert ctx.links.calls == [("unlink", "file-001", property_id)]


def test_InclusaoDeFotoNaEdicaoSoVincula(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())
    property_id = created.property.property_id

    update_current(ctx, ADMIN, property_id, property_update(photo_file_id="file-001"))

    assert ctx.links.calls == [("link", "file-001", property_id)]


def test_EdicaoSemMudarAFotoNaoChamaOServicoDeArquivos(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))
    property_id = created.property.property_id
    ctx.links.calls.clear()

    update_current(
        ctx,
        ADMIN,
        property_id,
        property_update(photo_file_id="file-001", name="Rede Andrade Curitiba Centro"),
    )
    update_current(ctx, ADMIN, property_id, property_update(photo_file_id="file-001"))

    assert ctx.links.calls == []


def test_EdicaoSemFotoAntesNemDepoisNaoChamaOServicoDeArquivos(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data())

    update_current(ctx, ADMIN, created.property.property_id, property_update(name="Outro nome"))

    assert ctx.links.calls == []


def test_ArquivoInexistenteSalvaAPropriedadeEAuditaAFalha(ctx: ServiceContext) -> None:
    ctx.links.missing_files.add("file-removido")

    view = ctx.service.create(
        ADMIN, property_data(photo_file_id="file-removido"), correlation_id="corr-9"
    )

    stored = ctx.repository.get_by_id(view.property.property_id)
    assert stored is not None
    assert stored.data.photo_file_id == "file-removido"
    [failure] = _failures(ctx)
    assert failure.action is AuditAction.PROPERTY_PHOTO_LINK_FAILED
    assert failure.resource_type == "property"
    assert failure.resource_id == view.property.property_id
    assert failure.user_id == ADMIN.user_id
    assert failure.correlation_id == "corr-9"
    assert failure.metadata == {"fileId": "file-removido", "reason": "file_not_found"}
    assert [event.action for event in ctx.audit.list_events()] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_PHOTO_LINK_FAILED,
    ]


def test_ServicoDeArquivosForaDoArNaEdicaoSalvaEAuditaAsDuasFalhas(
    ctx: ServiceContext,
) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))
    property_id = created.property.property_id
    ctx.links.available = False

    view = update_current(ctx, ADMIN, property_id, property_update(photo_file_id="file-002"))

    assert view.property.data.photo_file_id == "file-002"
    stored = ctx.repository.get_by_id(property_id)
    assert stored is not None
    assert stored.data.photo_file_id == "file-002"
    assert [(event.action, event.metadata) for event in _failures(ctx)] == [
        (
            AuditAction.PROPERTY_PHOTO_LINK_FAILED,
            {"fileId": "file-002", "reason": "files_api_unavailable"},
        ),
        (
            AuditAction.PROPERTY_PHOTO_UNLINK_FAILED,
            {"fileId": "file-001", "reason": "files_api_unavailable"},
        ),
    ]


def test_InativacaoNaoMexeNoVinculoDaFoto(ctx: ServiceContext) -> None:
    """A inativacao segue PENDENTE na TASK-ORG-022: o vinculo da foto fica como esta."""

    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))
    ctx.links.calls.clear()

    inactivate_current(ctx, ADMIN, created.property.property_id)

    assert ctx.links.calls == []
