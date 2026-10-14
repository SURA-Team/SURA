"""Foto da propriedade por `photoFileId` no caso de uso (TASK-ORG-001, ADR-015)."""

from __future__ import annotations

from property_fixtures import (
    ADMIN,
    ServiceContext,
    inactivate_current,
    property_data,
    property_update,
    update_current,
)


def test_CadastroComFotoGuardaOIdentificadorEDevolveAUrl(ctx: ServiceContext) -> None:
    view = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    stored = ctx.repository.get_by_id(view.property.property_id)
    assert stored is not None
    assert stored.data.photo_file_id == "file-001"
    assert view.photo_url is not None
    assert view.photo_url.startswith("https://s3.local/file-001")
    assert ctx.files.calls == ["file-001"]


def test_CadastroSemFotoNaoConsultaOServicoDeArquivos(ctx: ServiceContext) -> None:
    view = ctx.service.create(ADMIN, property_data())

    assert view.property.data.photo_file_id is None
    assert view.photo_url is None
    assert ctx.files.calls == []


def test_EdicaoTrocaAFotoEResolveONovoArquivo(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    view = update_current(
        ctx,
        ADMIN,
        created.property.property_id,
        property_update(photo_file_id="file-002"),
    )

    assert view.property.data.photo_file_id == "file-002"
    assert view.photo_url is not None
    assert view.photo_url.startswith("https://s3.local/file-002")


def test_CadastroComServicoDeArquivosIndisponivelGravaESaiSemUrl(ctx: ServiceContext) -> None:
    ctx.files.available = False

    view = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    assert ctx.repository.get_by_id(view.property.property_id) is not None
    assert view.property.data.photo_file_id == "file-001"
    assert view.photo_url is None


def test_ArquivoSemConteudoASerServidoSaiSemUrl(ctx: ServiceContext) -> None:
    ctx.files.without_content.add("file-removido")

    view = ctx.service.create(ADMIN, property_data(photo_file_id="file-removido"))

    assert view.property.data.photo_file_id == "file-removido"
    assert view.photo_url is None


def test_CadaLeituraPedeUmaUrlNovaSemGuardarAAnterior(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    first = ctx.service.get(ADMIN, created.property.property_id)
    second = ctx.service.get(ADMIN, created.property.property_id)

    assert ctx.files.calls == ["file-001", "file-001", "file-001"]
    assert first.photo_url != second.photo_url


def test_ListagemResolveAsFotosDeCadaPropriedade(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data(document="11111111000111", photo_file_id="file-a"))
    ctx.service.create(ADMIN, property_data(document="22222222000122"))
    ctx.service.create(ADMIN, property_data(document="33333333000133", photo_file_id="file-b"))
    ctx.files.calls.clear()

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    urls = {view.property.data.document: view.photo_url for view in result.items}
    assert urls["11111111000111"] is not None
    assert urls["22222222000122"] is None
    assert urls["33333333000133"] is not None
    assert ctx.files.calls == ["file-a", "file-b"]


def test_MesmoArquivoEmVariasPropriedadesEPedidoUmaVezPorLeitura(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data(document="11111111000111", photo_file_id="file-a"))
    ctx.service.create(ADMIN, property_data(document="22222222000122", photo_file_id="file-a"))
    ctx.files.calls.clear()

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert ctx.files.calls == ["file-a"]
    assert {view.photo_url for view in result.items} == {result.items[0].photo_url}
    assert result.items[0].photo_url is not None


def test_ListagemComServicoDeArquivosIndisponivelRespondeSemUrl(ctx: ServiceContext) -> None:
    ctx.service.create(ADMIN, property_data(document="11111111000111", photo_file_id="file-a"))
    ctx.service.create(ADMIN, property_data(document="22222222000122", photo_file_id="file-b"))
    ctx.files.available = False
    ctx.files.calls.clear()

    result = ctx.service.list(ADMIN, page=1, page_size=20)

    assert result.total_items == 2
    assert [view.photo_url for view in result.items] == [None, None]
    assert [view.property.data.photo_file_id for view in result.items] == ["file-a", "file-b"]
    # Depois da primeira falha, as outras fotos da mesma listagem nao sao pedidas.
    assert ctx.files.calls == ["file-a"]


def test_InativacaoDevolveAPropriedadeComAFoto(ctx: ServiceContext) -> None:
    created = ctx.service.create(ADMIN, property_data(photo_file_id="file-001"))

    view = inactivate_current(ctx, ADMIN, created.property.property_id)

    assert view.photo_url is not None
    assert view.photo_url.startswith("https://s3.local/file-001")
