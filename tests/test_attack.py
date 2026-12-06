"""Testes do plano e da agregação do protocolo de ataques."""

from __future__ import annotations

import pytest

from ddoslab.attack import aggregate_attack_runs, build_attack_plan
from ddoslab.config import Settings


def _run(
    settings: Settings,
    condicao: str,
    defesa: bool | None,
    taxa: float,
    p95_caro: float | None = None,
) -> dict[str, object]:
    condition = next(
        item for item in settings.conditions if item.key == condicao
    )
    return {
        "condicao": condition.as_dict(),
        "defesa_conexao": defesa,
        "legitimo": {
            "taxa_sucesso": taxa,
            "sucesso": int(taxa / 10),
            "falhas_disponibilidade": 10 - int(taxa / 10),
            "latencia_p95_ms": 180.0,
        },
        "virtual": {
            "sucesso": 10 if p95_caro else 0,
            "falha_capacidade": 2 if p95_caro else 0,
            "latencia_p95_ms": p95_caro,
        },
        "total": {
            "sucesso": 30,
            "rejeitado": 20,
            "falha_capacidade": 2,
        },
        "conexoes": {
            "conexoes_lentas_detectadas": 20 if defesa is not None else 0,
            "conexoes_lentas_rejeitadas": 5 if defesa else 0,
            "conexoes_lentas_expiradas": 8 if defesa else 0,
            "requisicoes_servico_bloqueadas": 2 if defesa is False else 0,
            "conexoes_lentas_ativas": 0,
        },
    }


def test_plano_lento_executa_quatro_condicoes_com_duas_defesas():
    settings = Settings()
    ataque = settings.attack_scenario("lento")
    plano = build_attack_plan(settings, ataque, 4)

    assert len(plano) == 32
    assert [item[1] for item in plano] == list(range(1, 33))
    for condition in settings.conditions:
        itens = [item for item in plano if item[2].key == condition.key]
        assert len(itens) == 8
        assert {item[3] for item in itens} == {False, True}
    assert any(item[3] is False for item in plano)
    assert any(item[3] is True for item in plano)


def test_plano_caro_executa_quatro_condicoes_sem_variante_de_defesa():
    settings = Settings()
    ataque = settings.attack_scenario("caro")
    plano = build_attack_plan(settings, ataque, 4)

    assert len(plano) == 16
    assert all(item[3] is None for item in plano)
    assert {item[2].key for item in plano} == {
        condition.key for condition in settings.conditions
    }


def test_agregacao_lenta_separa_com_e_sem_defesa():
    settings = Settings()
    ataque = settings.attack_scenario("lento")
    runs = []
    for condicao in ("sem_protecao", "token_bucket", "fixed_window", "sliding_window"):
        runs.append(_run(settings, condicao, False, 20.0))
        runs.append(_run(settings, condicao, True, 90.0))

    agregados = aggregate_attack_runs(runs, settings, ataque)

    assert len(agregados) == 8
    sem = [item for item in agregados if item["defesa_conexao"] is False]
    com = [item for item in agregados if item["defesa_conexao"] is True]
    assert len(sem) == 4
    assert len(com) == 4
    assert all(item["metricas"]["taxa_sucesso_legitimo"]["media"] == 20.0 for item in sem)
    assert all(item["metricas"]["taxa_sucesso_legitimo"]["media"] == 90.0 for item in com)
    assert sem[0]["metricas"]["requisicoes_servico_bloqueadas"]["media"] == 2.0
    assert com[0]["metricas"]["conexoes_lentas_expiradas"]["media"] == 8.0


def test_agregacao_cara_use_p95_das_requisicoes_caras():
    settings = Settings()
    ataque = settings.attack_scenario("caro")
    runs = [
        _run(settings, "sem_protecao", None, 20.0, 1200.0),
        _run(settings, "token_bucket", None, 100.0, 1200.0),
    ]

    agregados = aggregate_attack_runs(runs, settings, ataque)
    por_chave = {item["condicao"]["chave"]: item for item in agregados}

    assert len(agregados) == 4
    assert (
        por_chave["sem_protecao"]["metricas"]["p95_virtual_ms"]["media"]
        == 1200.0
    )
    assert por_chave["fixed_window"]["execucoes"] == 0


def test_plano_recusa_repeticao_invalida():
    settings = Settings()
    ataque = settings.attack_scenario("lento")
    with pytest.raises(ValueError):
        build_attack_plan(settings, ataque, 0)
    with pytest.raises(ValueError):
        build_attack_plan(settings, ataque, 3)
