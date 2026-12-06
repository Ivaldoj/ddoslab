"""Teste de integração com servidor HTTP real em loopback."""

from __future__ import annotations

import dataclasses
import json
import socket
import threading
import time
import urllib.error
import urllib.request

from werkzeug.serving import make_server

from ddoslab import create_app
from ddoslab.config import AttackScenario, Scenario, Settings
from ddoslab.server import make_laboratory_server


def _porta_livre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as soquete:
        soquete.bind(("127.0.0.1", 0))
        return int(soquete.getsockname()[1])


def _requisicao(base: str, caminho: str, payload=None):
    dados = None
    cabecalhos = {"Accept": "application/json"}
    metodo = "GET"
    if payload is not None:
        dados = json.dumps(payload).encode("utf-8")
        cabecalhos["Content-Type"] = "application/json"
        metodo = "POST"
    requisicao = urllib.request.Request(
        base + caminho,
        data=dados,
        method=metodo,
        headers=cabecalhos,
    )
    with urllib.request.urlopen(requisicao, timeout=8) as resposta:
        return resposta.status, json.loads(resposta.read())


def _aguardar_fim(base: str, limite_s: float = 9.0) -> dict:
    fim = time.monotonic() + limite_s
    while time.monotonic() < fim:
        _, estado = _requisicao(base, "/api/estado")
        if estado["experimento"]["estado"] != "executando":
            return estado
        time.sleep(0.2)
    raise AssertionError("O experimento não terminou dentro do tempo esperado.")


def test_execucao_real_comparacao_e_metricas():
    porta = _porta_livre()
    cenario = Scenario(
        key="teste",
        label="Teste controlado",
        description="Cenário curto usado apenas pela suíte automatizada.",
        clients=3,
        rate_per_client=8,
        duration_s=3,
    )
    settings = dataclasses.replace(
        Settings(),
        port=porta,
        max_concurrent=1,
        processing_ms=70,
        processing_jitter_ms=0,
        rate_limit_per_second=2.0,
        rate_limit_burst=2,
        legit_probe_interval_s=0.6,
        scenarios=(cenario,),
    )
    app = create_app(settings=settings, testing=True)
    servidor = make_server("127.0.0.1", porta, app, threaded=True)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{porta}"

    try:
        for _ in range(30):
            try:
                _requisicao(base, "/api/estado")
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.1)
        else:
            raise AssertionError("O servidor de teste não iniciou.")

        status, _ = _requisicao(
            base,
            "/api/experimento/iniciar",
            {
                "cenario": "teste",
                "protecao": True,
                "algoritmo": "sliding_window",
            },
        )
        assert status == 201
        estado = _aguardar_fim(base)
        assert estado["experimento"]["estado"] == "finalizado"
        com_protecao = estado["comparacao"]["com_protecao"]
        assert com_protecao is not None
        assert com_protecao["total"]["total"] > 0
        assert com_protecao["total"]["rejeitado"] > 0
        assert com_protecao["legitimo"]["total"] > 0
        assert com_protecao["cenario"]["chave"] == "teste"
        assert com_protecao["modo"] == "manual"
        assert com_protecao["algoritmo"]["chave"] == "sliding_window"
        assert com_protecao["condicao"]["chave"] == "sliding_window"

        status, _ = _requisicao(
            base,
            "/api/experimento/iniciar",
            {"cenario": "teste", "protecao": False},
        )
        assert status == 201
        estado = _aguardar_fim(base)
        sem_protecao = estado["comparacao"]["sem_protecao"]
        assert sem_protecao is not None
        assert sem_protecao["total"]["total"] > 0
        assert sem_protecao["total"]["rejeitado"] == 0
        assert sem_protecao["legitimo"]["total"] > 0
        assert sem_protecao["algoritmo"] is None
        assert sem_protecao["condicao"]["chave"] == "sem_protecao"
        assert estado["comparacao"]["com_protecao"] is not None
        assert estado["experimento"]["estado"] == "finalizado"

        status, _ = _requisicao(base, "/api/laboratorio/reiniciar", {})
        assert status == 200
        _, estado = _requisicao(base, "/api/estado")
        assert estado["metricas"]["total"]["total"] == 0
        assert estado["comparacao"]["com_protecao"] is None
    finally:
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=3)


def test_comparacao_automatizada_executa_quatro_condicoes_repetidas():
    porta = _porta_livre()
    cenario = Scenario(
        key="teste-auto",
        label="Teste comparativo",
        description="Cenário curto usado apenas pela suíte automatizada.",
        clients=3,
        rate_per_client=8,
        duration_s=1,
    )
    settings = dataclasses.replace(
        Settings(),
        port=porta,
        max_concurrent=1,
        processing_ms=80,
        processing_jitter_ms=0,
        rate_limit_burst=2,
        window_seconds=1.0,
        legit_probe_interval_s=0.5,
        comparison_repetitions=(4,),
        comparison_default_repetitions=4,
        comparison_settle_s=0.05,
        scenarios=(cenario,),
    )
    app = create_app(settings=settings, testing=True)
    servidor = make_server("127.0.0.1", porta, app, threaded=True)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{porta}"

    try:
        for _ in range(30):
            try:
                _requisicao(base, "/api/estado")
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.1)
        else:
            raise AssertionError("O servidor de teste não iniciou.")

        status, iniciada = _requisicao(
            base,
            "/api/comparacao/iniciar",
            {"cenario": "teste-auto", "repeticoes": 4},
        )
        assert status == 201
        assert iniciada["comparacao_automatica"]["estado"] == "executando"
        assert iniciada["comparacao_automatica"]["total_execucoes"] == 16

        fim = time.monotonic() + 30
        estado = None
        while time.monotonic() < fim:
            _, estado = _requisicao(base, "/api/estado")
            comparacao = estado["comparacao_automatica"]
            if comparacao["estado"] != "executando":
                break
            time.sleep(0.2)
        else:
            raise AssertionError("A comparação não terminou dentro do tempo.")

        comparacao = estado["comparacao_automatica"]
        assert comparacao["estado"] == "finalizado"
        assert comparacao["concluidas"] == 16
        assert comparacao["progresso"] == 100.0
        assert comparacao["erro"] is None
        assert len(comparacao["resultados_individuais"]) == 16
        assert len(comparacao["agregados"]) == 4

        chaves = {item["condicao"]["chave"] for item in comparacao["agregados"]}
        assert chaves == {
            "sem_protecao",
            "token_bucket",
            "fixed_window",
            "sliding_window",
        }
        for agregado in comparacao["agregados"]:
            assert agregado["execucoes"] == 4
            assert (
                agregado["metricas"]["taxa_sucesso_legitimo"]["amostras"] == 4
            )

        primeiro = comparacao["resultados_individuais"][0]
        assert primeiro["sequencia"] == 1
        assert primeiro["condicao"]["chave"] == "sem_protecao"
        assert primeiro["modo"] == "comparativo"
        assert primeiro["legitimo"]["total"] > 0
        assert primeiro["total"]["total"] > 0

        protocolo = comparacao["protocolo"]
        assert protocolo["total_execucoes"] == 16
        assert protocolo["taxa_nominal_req_s"] == 2.0
        assert protocolo["janela_s"] == 1.0
        assert protocolo["limite_por_janela"] == 2
        assert len(protocolo["condicoes"]) == 4
        assert len(comparacao["ordem_planejada"]) == 16

        assert estado["comparacao"]["com_protecao"] is None
        assert estado["comparacao"]["sem_protecao"] is None

        status, _ = _requisicao(
            base,
            "/api/comparacao/iniciar",
            {"cenario": "teste-auto", "repeticoes": 4},
        )
        assert status == 201
        time.sleep(0.4)
        status, interrompida = _requisicao(
            base,
            "/api/comparacao/parar",
            {},
        )
        assert status == 200
        assert interrompida["comparacao_automatica"]["estado"] in {
            "interrompido",
            "finalizado",
        }

        status, _ = _requisicao(base, "/api/laboratorio/reiniciar", {})
        assert status == 200
        _, estado = _requisicao(base, "/api/estado")
        assert estado["comparacao_automatica"]["estado"] == "ocioso"
        assert estado["comparacao_automatica"]["resultados_individuais"] == []
        assert estado["metricas"]["total"]["total"] == 0
    finally:
        app.extensions["ddoslab"]["comparison"].stop()
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=3)


def test_ataques_lento_e_caro_com_defesa_real():
    porta = _porta_livre()
    lento = AttackScenario(
        key="lento",
        label="Ataque lento",
        description="Teste curto de conexões lentas.",
        kind="lento",
        clients=4,
        duration_s=1,
        slow_connections_per_client=2,
        slow_hold_s=0.8,
        slow_header_interval_s=0.15,
    )
    caro = AttackScenario(
        key="caro",
        label="Requisição cara",
        description="Teste curto de requisições caras.",
        kind="caro",
        clients=4,
        duration_s=1,
        rate_per_client=2,
        processing_ms=200,
    )
    settings = dataclasses.replace(
        Settings(),
        port=porta,
        processing_ms=20,
        processing_jitter_ms=0,
        expensive_processing_ms=200,
        expensive_processing_jitter_ms=0,
        legit_probe_interval_s=0.3,
        attack_scenarios=(lento, caro),
        attack_repetitions=(4,),
        attack_default_repetitions=4,
        slow_detection_threshold_s=0.05,
        slow_header_timeout_s=0.35,
        slow_safety_timeout_s=2.0,
        slow_pause_between_waves_s=0.1,
        attack_settle_s=0.05,
    )
    app = create_app(settings=settings, testing=True)
    guard = app.extensions["ddoslab"]["connection_guard"]
    servidor = make_laboratory_server("127.0.0.1", porta, app, guard)
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{porta}"

    def aguardar_ataque(limite_s=25.0) -> dict:
        fim = time.monotonic() + limite_s
        while time.monotonic() < fim:
            _, estado = _requisicao(base, "/api/estado")
            if estado["comparacao_ataques"]["estado"] != "executando":
                return estado
            time.sleep(0.15)
        raise AssertionError("O protocolo de ataques não terminou.")

    try:
        for _ in range(30):
            try:
                _requisicao(base, "/api/estado")
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.1)
        else:
            raise AssertionError("O servidor de teste não iniciou.")

        status, _ = _requisicao(
            base,
            "/api/ataques/iniciar",
            {"ataque": "lento", "repeticoes": 4},
        )
        assert status == 201
        estado = aguardar_ataque(limite_s=45.0)
        lento_resultado = estado["comparacao_ataques"]
        assert lento_resultado["estado"] == "finalizado"
        assert lento_resultado["erro"] is None
        assert lento_resultado["total_execucoes"] == 32
        assert len(lento_resultado["agregados"]) == 8
        assert len(lento_resultado["resultados_individuais"]) == 32
        defensas = {
            item["defesa_conexao"]
            for item in lento_resultado["agregados"]
        }
        assert defensas == {False, True}
        com_defesa = [
            item
            for item in lento_resultado["agregados"]
            if item["defesa_conexao"] is True
        ]
        assert (
            sum(
                item["metricas"]["conexoes_lentas_expiradas"]["media"] or 0
                for item in com_defesa
            )
            > 0
        )
        assert estado["conexoes"]["defesa_ativa"] in {True, False}

        status, _ = _requisicao(
            base,
            "/api/ataques/iniciar",
            {"ataque": "caro", "repeticoes": 4},
        )
        assert status == 201
        estado = aguardar_ataque(limite_s=30.0)
        caro_resultado = estado["comparacao_ataques"]
        assert caro_resultado["estado"] == "finalizado"
        assert caro_resultado["total_execucoes"] == 16
        assert len(caro_resultado["agregados"]) == 4
        assert all(
            item["defesa_conexao"] is None
            for item in caro_resultado["agregados"]
        )
        p95 = [
            item["metricas"]["p95_virtual_ms"]["media"]
            for item in caro_resultado["agregados"]
            if item["metricas"]["p95_virtual_ms"]["media"] is not None
        ]
        assert p95
        assert max(p95) >= 150.0

        status, _ = _requisicao(base, "/api/laboratorio/reiniciar", {})
        assert status == 200
        _, estado = _requisicao(base, "/api/estado")
        assert estado["comparacao_ataques"]["estado"] == "ocioso"
        assert estado["comparacao_ataques"]["resultados_individuais"] == []
    finally:
        app.extensions["ddoslab"]["attacks"].stop()
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=3)
