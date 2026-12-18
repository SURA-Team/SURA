"""Efeito da transferencia e da inativacao sobre os responsaveis (SPEC-013, T044).

Cenarios 5.1 a 5.8 da tabela de casos, research D6: propriedades afetadas por tipo de
operacao, bloqueio do unico responsavel antes do principal, aviso de limite, ja
responsavel pelo destino e transferencia na mesma propriedade.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.user_manager_change import (
    PrimaryManagerBlock,
    PrimaryManagerReplacement,
    SectorManagerChangeEffect,
    UserIsLastPropertyManagerError,
    UserIsPrimaryPropertyManagerError,
    UserManagerChange,
    UserManagerChangeInvalidError,
    UserManagerChangeKind,
    UserManagerChangeResult,
    compute_user_manager_change,
)

BEFORE = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
A, B, R = "user-a", "user-b", "user-regional"
TRANSFER = UserManagerChangeKind.TRANSFER
INACTIVATION = UserManagerChangeKind.INACTIVATION


def _prop(property_id: str, *managers: tuple[str, bool], status=PropertyStatus.ACTIVE) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document="46905193000120",
            type=PropertyType.HOTEL,
            status=status,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=tuple(
                PropertyManagerAssignment(user_id, primary, BEFORE) for user_id, primary in managers
            ),
        ),
        created_at=BEFORE,
        updated_at=BEFORE,
    )


# Fixtures da tabela de casos: P1 (A principal), P2 (A principal, B adicional) e P5 (cinco).
P1 = _prop("p1", (A, True))
P2 = _prop("p2", (A, True), (B, False))
P5 = _prop("p5", ("u1", True), ("u2", False), ("u3", False), ("u4", False), ("u5", False))


def _change(user_id: str, kind=TRANSFER, origin=None, destination=None, primary=()):  # type: ignore[no-untyped-def]
    return UserManagerChange(
        user_id=user_id,
        kind=kind,
        requested_by="user-admin",
        origin_property_id=origin,
        destination_property_id=destination,
        primary_managers=tuple(PrimaryManagerReplacement(p, u) for p, u in primary),
    )


def _roles(prop: Property) -> list[tuple[str, bool]]:
    return [(m.user_id, m.primary) for m in prop.data.managers]


def test_Cenario5_1_InativarUmDeDoisResponsaveisEncerraSoEle() -> None:
    computed = compute_user_manager_change(_change(B, INACTIVATION), [P2], None, NOW)

    assert [(e.property_id, e.change) for e in computed.result.effects] == [("p2", "ended")]
    [after] = computed.updated
    assert _roles(after) == [(A, True)]
    assert (after.version, after.updated_at) == (P2.version + 1, NOW)


def test_Cenario5_1_InativarOUnicoResponsavelEBloqueado() -> None:
    with pytest.raises(UserIsLastPropertyManagerError) as exc:
        compute_user_manager_change(_change(A, INACTIVATION), [P1, P2], None, NOW)

    assert exc.value.property_ids == ("p1",)


def test_InativacaoEncerraEmTodasAsPropriedades() -> None:
    hotel_a = _prop("ha", ("x", True), (R, False))
    hotel_b = _prop("hb", ("y", True), (R, False))

    computed = compute_user_manager_change(_change(R, INACTIVATION), [hotel_a, hotel_b], None, NOW)

    assert [e.property_id for e in computed.result.effects] == ["ha", "hb"]
    assert all(R not in [m.user_id for m in prop.data.managers] for prop in computed.updated)


def test_Cenario5_2_TransferirAdicionalSaiDaOrigemEEntraNoDestinoComoAdicional() -> None:
    computed = compute_user_manager_change(_change(B, origin="p2", destination="p1"), [P2], P1, NOW)

    assert [(e.property_id, e.change) for e in computed.result.effects] == [
        ("p2", "ended"),
        ("p1", "added"),
    ]
    origin, destination = computed.updated
    assert _roles(origin) == [(A, True)]
    assert _roles(destination) == [(A, True), (B, False)]
    assert destination.data.managers[1].started_at == NOW
    assert computed.result.warnings == ()


def test_Cenario5_3_TransferirOUnicoResponsavelEBloqueado() -> None:
    with pytest.raises(UserIsLastPropertyManagerError) as exc:
        compute_user_manager_change(_change(A, origin="p1", destination="p2"), [P1], P2, NOW)

    assert exc.value.property_ids == ("p1",)


def test_Cenario5_4_GerenteRegionalTransferidoMantemOsHoteis() -> None:
    # R tem vinculo oficial na sede e responde como adicional por dois hoteis (RN-ORG-51).
    hotel_a = _prop("ha", ("x", True), (R, False))
    hotel_b = _prop("hb", ("y", True), (R, False))
    sede, destino = _prop("sede", ("z", True)), _prop("outra", ("w", True))

    computed = compute_user_manager_change(
        _change(R, origin=sede.property_id, destination=destino.property_id),
        [hotel_a, hotel_b],
        destino,
        NOW,
    )

    assert computed.result.effects == ()
    assert computed.updated == ()


@pytest.mark.parametrize("kind", [TRANSFER, INACTIVATION])
def test_Cenario5_5_PrincipalComNovoPrincipalEscolhidoConclui(kind: UserManagerChangeKind) -> None:
    origin, destination = ("p2", "p1") if kind is TRANSFER else (None, None)
    computed = compute_user_manager_change(
        _change(A, kind, origin, destination, primary=[("p2", B)]),
        [P2],
        _prop("p1", ("c", True)) if kind is TRANSFER else None,
        NOW,
    )

    effect = computed.result.effects[0]
    assert (effect.property_id, effect.change, effect.new_primary_user_id) == ("p2", "ended", B)
    assert _roles(computed.updated[0]) == [(B, True)]


def test_Cenario5_6_PrincipalSemNovoPrincipalEBloqueadoComQuemFica() -> None:
    with pytest.raises(UserIsPrimaryPropertyManagerError) as exc:
        compute_user_manager_change(_change(A, INACTIVATION), [P2], None, NOW)

    assert exc.value.properties == (PrimaryManagerBlock("p2", "Hotel p2", (B,)),)


def test_UnicoResponsavelValeAntesDoPrincipal() -> None:
    # Com os dois bloqueios em propriedades diferentes, vale o do unico responsavel.
    with pytest.raises(UserIsLastPropertyManagerError):
        compute_user_manager_change(_change(A, INACTIVATION), [P2, P1], None, NOW)


def test_Cenario5_7_DestinoComCincoResponsaveisConcluiComAviso() -> None:
    computed = compute_user_manager_change(_change(B, origin="p2", destination="p5"), [P2], P5, NOW)

    assert [(e.property_id, e.change) for e in computed.result.effects] == [("p2", "ended")]
    [warning] = computed.result.warnings
    assert (warning.code, warning.property_id, warning.property_name) == (
        "PROPERTY_MANAGERS_LIMIT_REACHED",
        "p5",
        "Hotel p5",
    )
    assert [prop.property_id for prop in computed.updated] == ["p2"]


@pytest.mark.parametrize(
    "primary",
    [
        [("p2", "user-de-fora")],
        [("p2", A)],
        [("p1", A)],
        [("p2", B), ("p2", B)],
    ],
    ids=["quem-nao-fica", "o-proprio", "propriedade-sem-o-principal", "repetida"],
)
def test_Cenario5_8_PrimaryManagersInvalidoERecusado(primary: list[tuple[str, str]]) -> None:
    with pytest.raises(UserManagerChangeInvalidError) as exc:
        compute_user_manager_change(_change(A, INACTIVATION, primary=primary), [P2], None, NOW)

    assert exc.value.field == "primaryManagers"


def test_JaResponsavelPeloDestinoNaoGanhaNada() -> None:
    destination = _prop("p3", ("c", True), (B, False))

    computed = compute_user_manager_change(
        _change(B, origin="p2", destination="p3"), [P2, destination], destination, NOW
    )

    assert [(e.property_id, e.change) for e in computed.result.effects] == [("p2", "ended")]
    assert [prop.property_id for prop in computed.updated] == ["p2"]


def test_TransferenciaNaMesmaPropriedadeNaoMudaNada() -> None:
    computed = compute_user_manager_change(_change(A, origin="p2", destination="p2"), [P2], P2, NOW)

    assert computed.result.effects == ()
    assert computed.updated == ()


def test_TransferenciaDeQuemNaoRespondePelaOrigemNaoMudaNada() -> None:
    computed = compute_user_manager_change(_change("user-x", origin="p2", destination="p1"), [], P1, NOW)

    assert (computed.result.effects, computed.updated) == ((), ())


@pytest.mark.parametrize(
    ("change", "destination", "field"),
    [
        (_change(A, TRANSFER, None, "p1"), P1, "originPropertyId"),
        (_change(A, TRANSFER, "p2", None), None, "destinationPropertyId"),
        (_change(A, TRANSFER, "p2", "inexistente"), None, "destinationPropertyId"),
        (_change(A, INACTIVATION, "p2", None), None, "originPropertyId"),
        (_change(A, INACTIVATION, None, "p1"), None, "destinationPropertyId"),
        # SPEC-009, research D3: o setor de destino so vale na transferencia.
        (
            replace(_change(A, INACTIVATION, None, None), destination_sector_id="s-1"),
            None,
            "destinationSectorId",
        ),
    ],
    ids=[
        "sem-origem",
        "sem-destino",
        "destino-inexistente",
        "inativacao-com-origem",
        "inativacao-com-destino",
        "inativacao-com-setor-de-destino",
    ],
)
def test_OrigemEDestinoConformeOTipoDaOperacao(
    change: UserManagerChange, destination: Property | None, field: str
) -> None:
    with pytest.raises(UserManagerChangeInvalidError) as exc:
        compute_user_manager_change(change, [P2], destination, NOW)

    assert exc.value.field == field


def test_DestinoInativoNaoRecebeResponsavel() -> None:
    inactive = _prop("pi", status=PropertyStatus.INACTIVE)

    computed = compute_user_manager_change(_change(B, origin="p2", destination="pi"), [P2], inactive, NOW)

    assert [prop.property_id for prop in computed.updated] == ["p2"]


def test_ResultadoVaiEVoltaDoFormatoDoContrato() -> None:
    computed = compute_user_manager_change(
        _change(A, origin="p2", destination="p5", primary=[("p2", B)]), [P2], P5, NOW
    )

    data = computed.result.to_dict()

    assert data == {
        "userId": A,
        "kind": "transfer",
        "effects": [
            {"propertyId": "p2", "propertyName": "Hotel p2", "change": "ended", "newPrimaryUserId": B}
        ],
        "warnings": [
            {"code": "PROPERTY_MANAGERS_LIMIT_REACHED", "propertyId": "p5", "propertyName": "Hotel p5"}
        ],
        "sectorEffects": [],
    }
    assert UserManagerChangeResult.from_dict(data) == computed.result


def test_EfeitosNoSetorVaoEVoltamDoFormatoDoContrato() -> None:
    result = UserManagerChangeResult(
        user_id=A,
        kind=TRANSFER,
        sector_effects=(
            SectorManagerChangeEffect("p2", "s-1", "ended", "user-d"),
            SectorManagerChangeEffect("p2", "s-2", "ended"),
        ),
    )

    data = result.to_dict()

    assert data["sectorEffects"] == [
        {"propertyId": "p2", "sectorId": "s-1", "change": "ended", "newPrimaryUserId": "user-d"},
        {"propertyId": "p2", "sectorId": "s-2", "change": "ended"},
    ]
    assert UserManagerChangeResult.from_dict(data) == result


def test_ResultadoGravadoAntesDaSpec009NaoTemEfeitosNoSetor() -> None:
    data = {"userId": A, "kind": "transfer", "effects": [], "warnings": []}

    assert UserManagerChangeResult.from_dict(data).sector_effects == ()


def test_ResumoIdentificaSoAOperacao() -> None:
    # Revisao do QA no #150: quem pede e a escolha do principal nao identificam a
    # operacao; a retomada da inativacao por outra pessoa, ou sem a escolha, e a mesma
    # operacao (research D5).
    one = _change(A, INACTIVATION, primary=[("p1", "x"), ("p2", "y")])

    assert one.request_hash() == _change(A, INACTIVATION).request_hash()
    assert one.request_hash() == replace(one, requested_by="outra-pessoa").request_hash()
    assert one.request_hash() != _change(B, INACTIVATION).request_hash()
    assert one.request_hash() != _change(A, TRANSFER, "p1", "p2").request_hash()
    assert _change(A, TRANSFER, "p1", "p2").request_hash() != _change(A, TRANSFER, "p1", "p3").request_hash()


def test_ResumoIncluiOSetorDeDestinoQuandoInformado() -> None:
    # DEC-058, q3: a mesma chave com outro setor de destino e outra operacao (conflito).
    to_s1 = replace(_change(A, TRANSFER, "p1", "p2"), destination_sector_id="s-1")
    to_s2 = replace(to_s1, destination_sector_id="s-2")

    assert to_s1.request_hash() != to_s2.request_hash()
    assert to_s1.request_hash() != _change(A, TRANSFER, "p1", "p2").request_hash()
    # Sem o setor, o resumo continua o de antes, sem a chave `destinationSectorId`.
    canonical = {"userId": A, "kind": "transfer", "originPropertyId": "p1", "destinationPropertyId": "p2"}
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    assert _change(A, TRANSFER, "p1", "p2").request_hash() == hashlib.sha256(encoded).hexdigest()
