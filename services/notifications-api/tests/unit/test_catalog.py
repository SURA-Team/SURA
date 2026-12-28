"""Catalogo de tipos (SPEC-040, T017; D6, FR-003, FR-007 e SC-003).

Parametrizado por todas as entradas, as reais e as dos tipos de teste: o push nao traz
nenhum valor de `params` fora de `push_params` (cenarios 3.2 e 4.3), o destino so tem
identificadores, e o parametro obrigatorio ausente ou desconhecido e recusado. Os textos
dos quatro tipos sao os do data-model.md, secao "Catalogo".
"""

from __future__ import annotations

from collections.abc import Mapping

import pytest
from stubs import TEST_CATALOG

from notifications_api.domain.catalog import (
    CATALOG,
    CONSUMER_MODULES,
    EMERGENCY_ACCESS_OPENED,
    FILE_REJECTED,
    FILE_RELEASED,
    GROUPED_TARGET,
    INVITATION_CANCELLED,
    INVITATION_REASONS,
    PHOTO_REJECTED,
    SUMMARY_MAX_LENGTH,
    TASK_ENTRIES,
    Catalog,
    CatalogEntry,
    GroupContext,
    InvalidParamsError,
    PushText,
    grouped_target,
    modules_for_consumer,
)

ALL_ENTRIES = list(TEST_CATALOG)
ITEM_ID = "item-42"
ACTOR = "Ana Souza"


def _params(entry: CatalogEntry) -> dict[str, str]:
    """Um valor marcado para cada parametro aceito; `reason` e `conversationType` (SPEC-028)
    precisam ser um da lista."""

    return {name: _FIXED.get(name, f"VALOR-SECRETO-{name}") for name in sorted(entry.allowed_params)}


_FIXED = {"reason": "sector_inactivated", "conversationType": "group"}


def _texts(push: PushText) -> str:
    return f"{push.title}\n{push.body}"


def test_os_quatro_tipos_desta_spec_estao_no_catalogo() -> None:
    spec040 = {INVITATION_CANCELLED, FILE_RELEASED, FILE_REJECTED, PHOTO_REJECTED}
    # Os demais sao o de Arquivos (SPEC-002), os oito de Tarefas, da SPEC-037
    # (`test_task_push.py`), e os quatro do Chat, da SPEC-028 (`test_chat_catalog.py`).
    tasks = {entry.type for entry in TASK_ENTRIES}
    com_arquivos = spec040 | {EMERGENCY_ACCESS_OPENED}
    assert {t for t in CATALOG.types - tasks if not t.startswith("chat.")} == com_arquivos
    entries = [CATALOG.get(t) for t in com_arquivos]
    assert all(entry.in_center for entry in entries)
    # Nenhum tipo desta spec deixa o push ler `params` (D6).
    assert all(entry.push_params == frozenset() for entry in entries)


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_push_nao_traz_params_fora_de_push_params(entry: CatalogEntry) -> None:
    params = _params(entry)
    hidden = [value for name, value in params.items() if name not in entry.push_params]

    pushes = [
        entry.render_push(params, ACTOR),
        entry.render_push(params, None),
        entry.push_grouped(GroupContext(1, {entry.type: 1}, ACTOR)),
        entry.push_grouped(GroupContext(3, {entry.type: 3}, ACTOR)),
    ]
    for push in pushes:
        for value in hidden:
            assert value not in _texts(push)


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_push_so_le_os_params_permitidos(entry: CatalogEntry) -> None:
    view = entry.push_view(_params(entry))

    assert set(view) == set(entry.push_params)


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_destino_so_tem_identificadores(entry: CatalogEntry) -> None:
    params = _params(entry)
    target = entry.target(ITEM_ID, params)

    assert target.screen
    identifiers = {params[name] for name in entry.target_id_params}
    for value in target.params.values():
        assert value == ITEM_ID or value in identifiers
    for name, value in params.items():
        if name not in entry.target_id_params:
            assert value not in target.params.values()


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_parametro_obrigatorio_ausente_e_recusado(entry: CatalogEntry) -> None:
    for name in entry.required_params:
        params = _params(entry)
        del params[name]
        with pytest.raises(InvalidParamsError) as exc_info:
            entry.validate_params(params)
        assert exc_info.value.param == name
        assert exc_info.value.reason == "required"


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_parametro_desconhecido_e_recusado(entry: CatalogEntry) -> None:
    params = {**_params(entry), "desconhecido": "x"}

    with pytest.raises(InvalidParamsError) as exc_info:
        entry.validate_params(params)

    assert exc_info.value.param == "desconhecido"
    assert exc_info.value.reason is None


@pytest.mark.parametrize("entry", ALL_ENTRIES, ids=lambda entry: entry.type)
def test_parametros_completos_sao_aceitos_e_o_resumo_cabe_na_coluna(
    entry: CatalogEntry,
) -> None:
    params = {name: _FIXED.get(name, "x" * 300) for name in entry.allowed_params}
    # Os identificadores que vao no destino cabem em 64 caracteres.
    params.update({name: "x" * 64 for name in entry.target_id_params})

    entry.validate_params(params)
    summary = entry.render_summary(params, "Nome " * 40)

    assert 0 < len(summary) <= SUMMARY_MAX_LENGTH
    assert len(entry.render_title(params, None)) <= 120


# Textos do data-model.md


def test_textos_do_convite_cancelado() -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)
    params = {
        "invitedEmail": "marina.souza@exemplo.com",
        "propertyName": "Hotel Batel",
        "reason": "sector_inactivated",
        "resourceName": "Recepção",
    }

    assert entry.module == "users"
    assert entry.title == "Convite cancelado"
    assert entry.render_summary(params, ACTOR) == (
        "O convite de marina.souza@exemplo.com para Hotel Batel foi cancelado porque "
        "Ana Souza inativou o setor Recepção."
    )
    assert entry.render_push(params, ACTOR) == PushText(
        "Convite cancelado", "Um convite que você enviou foi cancelado."
    )
    assert entry.push_grouped(GroupContext(3, {INVITATION_CANCELLED: 3}, ACTOR)) == PushText(
        "3 convites cancelados", "Convites que você enviou foram cancelados."
    )
    assert entry.target("user-91", params).screen == "notificationCenter"
    assert dict(entry.target("user-91", params).params) == {}


def test_resumo_do_convite_sem_propriedade_omite_o_destino() -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)
    params = {
        "invitedEmail": "marina.souza@exemplo.com",
        "reason": "sector_inactivated",
        "resourceName": "Recepção",
    }

    assert entry.render_summary(params, ACTOR) == (
        "O convite de marina.souza@exemplo.com foi cancelado porque Ana Souza inativou o "
        "setor Recepção."
    )


# DEC-115, q5: os outros quatro motivos repetem a frase do frame 40.03, trocando so o fim.
@pytest.mark.parametrize(
    ("reason", "resource_name", "cause"),
    [
        ("property_inactivated", None, "inativou a propriedade"),
        ("job_title_inactivated", "Recepcionista", "inativou o cargo Recepcionista"),
        (
            "sector_removed_from_property_type",
            "Governança",
            "retirou o setor Governança do tipo de propriedade",
        ),
        (
            "job_title_removed_from_sector",
            "Recepcionista",
            "retirou o cargo Recepcionista do setor",
        ),
    ],
)
def test_resumo_dos_outros_quatro_motivos(
    reason: str, resource_name: str | None, cause: str
) -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)
    params = {"invitedEmail": "a@b.com", "propertyName": "Hotel Batel", "reason": reason}
    if resource_name:
        params["resourceName"] = resource_name

    entry.validate_params(params)
    assert entry.render_summary(params, ACTOR) == (
        f"O convite de a@b.com para Hotel Batel foi cancelado porque {ACTOR} {cause}."
    )


@pytest.mark.parametrize("reason", sorted(INVITATION_REASONS - {"property_inactivated"}))
def test_motivo_sem_o_nome_do_recurso_termina_sem_a_causa(reason: str) -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)
    params = {"invitedEmail": "a@b.com", "propertyName": "Hotel Batel", "reason": reason}

    assert entry.render_summary(params, ACTOR) == (
        "O convite de a@b.com para Hotel Batel foi cancelado."
    )


@pytest.mark.parametrize("reason", sorted(INVITATION_REASONS))
def test_motivo_sem_o_autor_termina_sem_a_causa(reason: str) -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)
    params = {
        "invitedEmail": "a@b.com",
        "propertyName": "Hotel Batel",
        "reason": reason,
        "resourceName": "Governança",
    }

    assert entry.render_summary(params, None) == (
        "O convite de a@b.com para Hotel Batel foi cancelado."
    )


def test_toque_no_convite_cancelado_fica_na_central() -> None:
    # DEC-115, q1: a pessoa fica na central; o app marca o aviso como lido.
    target = CATALOG.get(INVITATION_CANCELLED).target(ITEM_ID, {})
    assert target.screen == "notificationCenter"
    assert dict(target.params) == {}


def test_motivo_fora_da_lista_do_contrato_e_recusado() -> None:
    entry = CATALOG.get(INVITATION_CANCELLED)

    with pytest.raises(InvalidParamsError) as exc_info:
        entry.validate_params({"invitedEmail": "a@b.com", "reason": "outro"})

    assert exc_info.value.param == "reason"
    assert exc_info.value.reason == "invalid_format"


def test_textos_dos_arquivos() -> None:
    released = CATALOG.get(FILE_RELEASED)
    rejected = CATALOG.get(FILE_REJECTED)
    params = {"fileName": "Fachada Hotel Batel"}

    assert released.title == "Arquivo liberado"
    assert released.render_summary(params, None) == (
        '"Fachada Hotel Batel" já aparece em Ver arquivos.'
    )
    assert released.render_push(params, None) == PushText(
        "Arquivo liberado", "Um arquivo que você enviou foi liberado."
    )
    assert rejected.title == "Arquivo recusado"
    assert rejected.render_summary(params, None) == '"Fachada Hotel Batel" não foi liberado.'
    assert rejected.render_push(params, None) == PushText(
        "Arquivo recusado", "Um arquivo que você enviou foi recusado."
    )
    assert released.target("file-123", params).screen == "file"
    assert dict(released.target("file-123", params).params) == {"fileId": "file-123"}
    assert rejected.target("file-123", params).screen == "rejectedFile"
    assert dict(rejected.target("file-123", params).params) == {"fileId": "file-123"}


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ({FILE_RELEASED: 4, FILE_REJECTED: 1}, PushText("5 arquivos verificados", "4 liberados e 1 recusado.")),
        ({FILE_RELEASED: 1, FILE_REJECTED: 2}, PushText("3 arquivos verificados", "1 liberado e 2 recusados.")),
        # D19: quando uma das quantidades e zero, o texto mostra so a outra.
        ({FILE_RELEASED: 5}, PushText("5 arquivos verificados", "5 liberados.")),
        ({FILE_REJECTED: 2}, PushText("2 arquivos verificados", "2 recusados.")),
    ],
)
def test_push_agrupado_do_envio_de_arquivos(
    counts: Mapping[str, int], expected: PushText
) -> None:
    context = GroupContext(sum(counts.values()), counts, None)

    assert CATALOG.get(FILE_RELEASED).push_grouped(context) == expected
    assert CATALOG.get(FILE_REJECTED).push_grouped(context) == expected


def test_grupo_de_um_arquivo_usa_o_texto_do_tipo() -> None:
    context = GroupContext(1, {FILE_REJECTED: 1}, None)

    assert CATALOG.get(FILE_REJECTED).push_grouped(context) == PushText(
        "Arquivo recusado", "Um arquivo que você enviou foi recusado."
    )


def test_textos_da_foto_de_perfil() -> None:
    entry = CATALOG.get(PHOTO_REJECTED)

    assert entry.module == "profile"
    assert entry.title == "Foto de perfil recusada"
    assert entry.render_summary({}, None) == (
        "Sua foto não foi aprovada. Envie outra no seu perfil."
    )
    assert entry.render_push({}, None) == PushText(
        "Foto de perfil recusada", "Envie outra foto no seu perfil."
    )
    assert entry.target("file-9", {}).screen == "profilePhoto"
    assert dict(entry.target("file-9", {}).params) == {}


def test_destino_do_push_agrupado_e_a_central_com_o_grupo() -> None:
    # DEC-115, q2: a central, com os avisos do grupo no topo.
    group_id = "a" * 64
    target = grouped_target(group_id)
    assert target.screen == "notificationCenter"
    assert dict(target.params) == {"groupId": group_id}
    assert GROUPED_TARGET.screen == "notificationCenter"


# Consumidores e estrutura


def test_cada_consumidor_publica_so_os_modulos_dele() -> None:
    assert modules_for_consumer("usuarios") == {"users"}
    assert modules_for_consumer("arquivos") == {"files", "profile"}
    assert modules_for_consumer("chat") == {"chat"}
    assert modules_for_consumer("gerenciamento-de-tarefas") == {"tasks"}
    assert modules_for_consumer("desconhecido") == frozenset()
    assert set(CONSUMER_MODULES) == {"usuarios", "arquivos", "chat", "gerenciamento-de-tarefas"}


def test_tipo_repetido_no_catalogo_e_recusado() -> None:
    with pytest.raises(ValueError, match="repetido"):
        Catalog([*CATALOG, CATALOG.get(FILE_RELEASED)])


def test_tipo_fora_do_modulo_e_recusado() -> None:
    entry = CATALOG.get(FILE_RELEASED)

    with pytest.raises(ValueError, match="modulo"):
        CatalogEntry(
            type="users.outro",
            module="files",
            in_center=True,
            title=entry.title,
            summary=entry.summary,
            push=entry.push,
            push_grouped=entry.push_grouped,
            target=entry.target,
        )


def test_catalogo_dos_testes_nao_muda_o_catalogo_real() -> None:
    assert len(TEST_CATALOG) == len(CATALOG) + 2
    assert "chat.testMessage" not in CATALOG
    assert "tasks.testAssigned" in TEST_CATALOG


def test_AcessoDeEmergenciaTituloResumoDestinoEPushSemNomeDaPasta() -> None:
    entry = CATALOG.get(EMERGENCY_ACCESS_OPENED)
    params = {
        "folderId": "folder-1",
        "folderName": "Contratos",
        "openedTime": "14:02",
        "expiresTime": "15:02",
    }

    entry.validate_params(params)
    target = entry.target("emergency-9", params)
    push = entry.render_push(params, None)

    assert entry.render_title(params, None) == "Acesso de emergência em Contratos"
    assert entry.render_summary(params, None) == (
        "O administrador abriu às 14:02 para manutenção. Vale até 15:02."
    )
    assert (target.screen, dict(target.params)) == (
        "emergencyAccess",
        {"folderId": "folder-1", "emergencyAccessId": "emergency-9"},
    )
    assert "Contratos" not in push.title + push.body


def test_TituloComNomeDePastaLongoCabeNaColuna() -> None:
    entry = CATALOG.get(EMERGENCY_ACCESS_OPENED)

    assert len(entry.render_title({"folderName": "x" * 300}, None)) == 120
