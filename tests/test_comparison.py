"""Testes da agregação e do desenho experimental comparativo."""

from __future__ import annotations

import pytest

from ddoslab.comparison import (
    aggregate_condition_runs,
    build_balanced_order,
    trim_run,
)
from ddoslab.config import CONDITIONS


def _resumo(
    condicao: str,
    taxa_legitima: float,
    p95: float,
    sucesso_total: int,
    rejeitados: int,
    falhas: int,
) -> dict[str, object]:
    return {
        "id_execucao": f"run-{condicao}-{taxa_legitima}",
        "modo": "comparativo",
        "condicao": next(
            item.as_dict() for item in CONDITIONS if item.key == condicao
        ),
        "total": {
            "sucesso": sucesso_total,
            "rejeitado": rejeitados,
            "falha_capacidade": falhas,
            "falhas_disponibilidade": falhas,
            "latencia_p50_ms": p95 - 10,
            "latencia_p95_ms": p95,
        },
        "legitimo": {
            "total": 10,
            "sucesso": int(taxa_legitima / 10),
            "taxa_sucesso": taxa_legitima,
            "latencia_p50_ms": p95 - 5,
            "latencia_p95_ms": p95,
        },
    }


def test_ordem_balanceada_inclui_todas_as_condicoes_por_repeticao():
    order = build_balanced_order(CONDITIONS, 4)

    assert len(order) == 16
    assert [sequence for _, sequence, _ in order] == list(range(1, 17))
    for repetition in (1, 2, 3, 4):
        keys = [
            condition.key
            for rep, _, condition in order
            if rep == repetition
        ]
        assert len(keys) == len(CONDITIONS)
        assert set(keys) == {condition.key for condition in CONDITIONS}

    assert [condition.key for _, _, condition in order[:4]] == [
        "sem_protecao",
        "token_bucket",
        "fixed_window",
        "sliding_window",
    ]
    assert [condition.key for _, _, condition in order[4:8]] == [
        "token_bucket",
        "fixed_window",
        "sliding_window",
        "sem_protecao",
    ]


def test_ordem_balanceada_exige_multiplo_de_quatro():
    with pytest.raises(ValueError):
        build_balanced_order(CONDITIONS, 3)


def test_agregacao_calcula_media_dispersao_e_intervalo():
    runs = [
        _resumo("token_bucket", 100.0, 180.0, 200, 400, 0),
        _resumo("token_bucket", 80.0, 190.0, 180, 420, 2),
        _resumo("sem_protecao", 10.0, 181.0, 320, 0, 250),
    ]

    agregados = aggregate_condition_runs(runs, CONDITIONS)
    por_chave = {item["condicao"]["chave"]: item for item in agregados}
    token = por_chave["token_bucket"]
    taxa = token["metricas"]["taxa_sucesso_legitimo"]

    assert token["execucoes"] == 2
    assert taxa["media"] == pytest.approx(90.0)
    assert taxa["minimo"] == pytest.approx(80.0)
    assert taxa["maximo"] == pytest.approx(100.0)
    assert taxa["amplitude"] == pytest.approx(20.0)
    assert taxa["desvio_padrao"] == pytest.approx(14.14)
    assert token["metricas"]["rejeitados_429"]["media"] == pytest.approx(410.0)
    assert token["metricas"]["p95_legitimo_ms"]["media"] == pytest.approx(185.0)

    assert por_chave["sem_protecao"]["execucoes"] == 1
    assert por_chave["fixed_window"]["execucoes"] == 0
    assert por_chave["fixed_window"]["metricas"]["taxa_sucesso_legitimo"][
        "media"
    ] is None


def test_trim_run_preserva_identidade_e_metricas():
    resumo = _resumo("sliding_window", 90.0, 185.0, 190, 410, 0)
    resumo["iniciado_em"] = "2026-11-30T10:00:00-03:00"

    recorte = trim_run(resumo, repetition=2, sequence=6)

    assert recorte["sequencia"] == 6
    assert recorte["repeticao"] == 2
    assert recorte["condicao"]["chave"] == "sliding_window"
    assert recorte["legitimo"]["taxa_sucesso"] == 90.0
    assert "clientes" not in recorte
