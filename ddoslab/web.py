"""Rotas HTTP e API do painel do DDoSLab."""

from __future__ import annotations

import re
import time
from typing import Any

from flask import Blueprint, current_app, jsonify, make_response, render_template, request

from .attack import AttackError
from .comparison import ComparisonError
from .experiment import ExperimentError

bp = Blueprint("web", __name__)

CLIENT_HEADER = "X-DDoSLab-Client"
CLIENT_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


def _dependencies() -> dict[str, Any]:
    return current_app.extensions["ddoslab"]


def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def _erro(mensagem: str, status: int):
    response = make_response(jsonify({"erro": mensagem}), status)
    return _no_store(response)


@bp.get("/")
def painel():
    deps = _dependencies()
    settings = deps["settings"]
    return render_template(
        "index.html",
        cenarios=[scenario.as_dict() for scenario in settings.scenarios],
        algoritmos=[algorithm.as_dict() for algorithm in settings.algorithms],
        condicoes=[condition.as_dict() for condition in settings.conditions],
        ataques=[attack.as_dict() for attack in settings.attack_scenarios],
        limites=settings.public_limits(),
        equipe=[
            "Ivaldo Pureza Freire Júnior",
            "Diogo Soares Alves Barreto de Carvalho",
        ],
    )


@bp.get("/api/estado")
def estado():
    deps = _dependencies()
    settings = deps["settings"]
    metrics = deps["metrics"]
    manager = deps["experiment"]
    capacity = deps["capacity"]
    limiter = deps["rate_limit"]
    comparison = deps["comparison"]
    attacks = deps["attacks"]
    connection_guard = deps["connection_guard"]
    payload = {
        "agora": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "servidor": {
            "endereco_local": f"{settings.host}:{settings.port}",
            "url_servico": settings.service_url,
            "processamento_simulado_ms": settings.processing_ms,
            "processamento_jitter_ms": settings.processing_jitter_ms,
            "processamento_min_ms": settings.processing_ms
            - settings.processing_jitter_ms,
            "processamento_max_ms": settings.processing_ms
            + settings.processing_jitter_ms,
            "processamento_caro_ms": settings.expensive_processing_ms,
            "processamento_caro_jitter_ms": settings.expensive_processing_jitter_ms,
            "processamento_caro_min_ms": settings.expensive_processing_ms
            - settings.expensive_processing_jitter_ms,
            "processamento_caro_max_ms": settings.expensive_processing_ms
            + settings.expensive_processing_jitter_ms,
            "concorrencia_maxima": settings.max_concurrent,
            "capacidade_teorica_por_s": round(
                settings.theoretical_capacity_per_s, 2
            ),
            "capacidade": capacity.status(),
            "limitador": limiter.status(),
        },
        "limites": settings.public_limits(),
        "cenarios": [scenario.as_dict() for scenario in settings.scenarios],
        "algoritmos": [
            algorithm.as_dict() for algorithm in settings.algorithms
        ],
        "condicoes": [condition.as_dict() for condition in settings.conditions],
        "ataques": [
            attack.as_dict() for attack in settings.attack_scenarios
        ],
        "experimento": manager.status(),
        "metricas": metrics.snapshot(),
        "comparacao": manager.comparison(),
        "comparacao_automatica": comparison.status(),
        "comparacao_ataques": attacks.status(),
        "conexoes": connection_guard.snapshot(),
    }
    return _no_store(make_response(jsonify(payload)))


@bp.post("/api/experimento/iniciar")
def iniciar_experimento():
    deps = _dependencies()
    if deps["comparison"].status()["estado"] == "executando":
        return _erro(
            "Pare a comparação automatizada antes de iniciar um experimento manual.",
            409,
        )
    if deps["attacks"].status()["estado"] == "executando":
        return _erro(
            "Pare o protocolo de ataques antes de iniciar um experimento manual.",
            409,
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _erro("Envie um JSON válido para iniciar o experimento.", 400)
    campos_extra = set(data) - {"cenario", "protecao", "algoritmo"}
    if campos_extra:
        return _erro(
            "O experimento aceita apenas 'cenario', 'protecao' e 'algoritmo'; "
            "não existe configuração de alvo externo.",
            400,
        )
    cenario = data.get("cenario")
    protecao = data.get("protecao", False)
    algoritmo = data.get("algoritmo", "token_bucket")
    if not isinstance(cenario, str):
        return _erro("Selecione um cenário permitido.", 400)
    if not isinstance(protecao, bool):
        return _erro("O campo de proteção deve ser verdadeiro ou falso.", 400)
    if algoritmo is not None and not isinstance(algoritmo, str):
        return _erro("O algoritmo deve ser uma opção permitida.", 400)
    if protecao and deps["settings"].algorithm(algoritmo or "") is None:
        return _erro("Algoritmo de mitigação inválido.", 400)
    try:
        status = deps["experiment"].start(
            cenario,
            protecao,
            algoritmo,
            mode="manual",
        )
    except ExperimentError as exc:
        return _erro(str(exc), 409)
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Experimento iniciado.",
                    "experimento": status,
                }
            ),
            201,
        )
    )


@bp.post("/api/experimento/parar")
def parar_experimento():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    if deps["comparison"].status()["estado"] == "executando":
        return _erro(
            "Use o controle de parada da comparação automatizada.",
            409,
        )
    if deps["attacks"].status()["estado"] == "executando":
        return _erro(
            "Use o controle de parada do protocolo de ataques.",
            409,
        )
    status = deps["experiment"].stop()
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Experimento interrompido e resultados preservados.",
                    "experimento": status,
                }
            )
        )
    )


@bp.post("/api/comparacao/iniciar")
def iniciar_comparacao():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    settings = deps["settings"]
    if deps["attacks"].status()["estado"] == "executando":
        return _erro(
            "Pare o protocolo de ataques antes de iniciar a comparação de carga.",
            409,
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _erro("Envie um JSON válido para iniciar a comparação.", 400)
    campos_extra = set(data) - {"cenario", "repeticoes"}
    if campos_extra:
        return _erro(
            "A comparação aceita apenas 'cenario' e 'repeticoes'; "
            "não existe configuração de alvo externo.",
            400,
        )
    cenario = data.get("cenario")
    repeticoes = data.get("repeticoes")
    if not isinstance(cenario, str) or settings.scenario(cenario) is None:
        return _erro("Selecione um cenário permitido.", 400)
    if (
        isinstance(repeticoes, bool)
        or not isinstance(repeticoes, int)
        or repeticoes not in settings.comparison_repetitions
    ):
        return _erro(
            "Número de repetições inválido; use 4 ou 8, múltiplos de quatro.",
            400,
        )
    try:
        status = deps["comparison"].start(cenario, repeticoes)
    except ComparisonError as exc:
        return _erro(str(exc), 409)
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Comparação automatizada iniciada.",
                    "comparacao_automatica": status,
                }
            ),
            201,
        )
    )


@bp.post("/api/comparacao/parar")
def parar_comparacao():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    status = deps["comparison"].stop()
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Comparação interrompida; resultados parciais preservados.",
                    "comparacao_automatica": status,
                }
            )
        )
    )


@bp.post("/api/ataques/iniciar")
def iniciar_ataques():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    settings = deps["settings"]
    if deps["comparison"].status()["estado"] == "executando":
        return _erro(
            "Pare a comparação de carga antes de iniciar os ataques de recurso.",
            409,
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _erro("Envie um JSON válido para iniciar os ataques.", 400)
    campos_extra = set(data) - {"ataque", "repeticoes"}
    if campos_extra:
        return _erro(
            "O protocolo de ataques aceita apenas 'ataque' e 'repeticoes'; "
            "não existe configuração de alvo externo.",
            400,
        )
    ataque = data.get("ataque")
    repeticoes = data.get("repeticoes")
    if not isinstance(ataque, str) or settings.attack_scenario(ataque) is None:
        return _erro("Selecione um tipo de ataque permitido.", 400)
    if (
        isinstance(repeticoes, bool)
        or not isinstance(repeticoes, int)
        or repeticoes not in settings.attack_repetitions
    ):
        return _erro(
            "Número de repetições de ataque inválido; use 4, múltiplo de quatro.",
            400,
        )
    try:
        status = deps["attacks"].start(ataque, repeticoes)
    except AttackError as exc:
        return _erro(str(exc), 409)
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Protocolo de ataques de recurso iniciado.",
                    "comparacao_ataques": status,
                }
            ),
            201,
        )
    )


@bp.post("/api/ataques/parar")
def parar_ataques():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    status = deps["attacks"].stop()
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Protocolo de ataques interrompido; dados parciais preservados.",
                    "comparacao_ataques": status,
                }
            )
        )
    )


@bp.post("/api/laboratorio/reiniciar")
def reiniciar_laboratorio():
    if not request.is_json:
        return _erro("Esta ação exige o cabeçalho Content-Type application/json.", 415)
    deps = _dependencies()
    deps["comparison"].reset()
    deps["attacks"].reset()
    status = deps["experiment"].reset()
    return _no_store(
        make_response(
            jsonify(
                {
                    "mensagem": "Laboratório reiniciado e métricas descartadas.",
                    "experimento": status,
                }
            )
        )
    )


@bp.get("/api/servico")
def servico():
    """Serviço propositalmente limitado, usado por todos os clientes do laboratório."""
    deps = _dependencies()
    settings = deps["settings"]
    metrics = deps["metrics"]
    limiter = deps["rate_limit"]
    capacity = deps["capacity"]
    manager = deps["experiment"]
    connection_guard = deps["connection_guard"]

    started = time.perf_counter()
    client_id = _client_id()
    role = manager.role_for(client_id)
    if not connection_guard.service_admission():
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        metrics.record_response(client_id, role, "falha_capacidade", elapsed_ms)
        response = make_response(
            jsonify(
                {
                    "mensagem": (
                        "Capacidade de conexões do serviço esgotada por "
                        "conexões lentas."
                    ),
                    "cliente": client_id,
                    "papel": role,
                    "protecao_ativa": limiter.enabled,
                    "algoritmo": limiter.algorithm if limiter.enabled else None,
                }
            ),
            503,
        )
        response.headers["Retry-After"] = "1"
        return _service_headers(response, client_id, role, elapsed_ms)

    allowed, wait_s = limiter.allow(client_id)
    if not allowed:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        metrics.record_response(client_id, role, "rejeitado", elapsed_ms)
        response = make_response(
            jsonify(
                {
                    "mensagem": "Limite de requisições deste cliente excedido.",
                    "cliente": client_id,
                    "papel": role,
                    "protecao_ativa": True,
                    "algoritmo": limiter.algorithm,
                }
            ),
            429,
        )
        response.headers["Retry-After"] = str(
            limiter.retry_after_seconds(wait_s)
        )
        return _service_headers(response, client_id, role, elapsed_ms)

    if not capacity.try_acquire():
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        metrics.record_response(
            client_id,
            role,
            "falha_capacidade",
            elapsed_ms,
        )
        response = make_response(
            jsonify(
                {
                    "mensagem": "Capacidade de atendimento esgotada.",
                    "cliente": client_id,
                    "papel": role,
                    "protecao_ativa": limiter.enabled,
                    "algoritmo": limiter.algorithm if limiter.enabled else None,
                }
            ),
            503,
        )
        return _service_headers(response, client_id, role, elapsed_ms)

    try:
        perfil = (request.headers.get("X-DDoSLab-Perfil") or "").strip().lower()
        perfil_caro = perfil == "caro"
        processing_ms = (
            settings.expensive_processing_ms
            if perfil_caro
            else settings.processing_ms
        )
        jitter_ms = (
            settings.expensive_processing_jitter_ms
            if perfil_caro
            else settings.processing_jitter_ms
        )
        processamento_efetivo_ms = capacity.process(processing_ms, jitter_ms)
    finally:
        capacity.release()

    elapsed_ms = (time.perf_counter() - started) * 1000.0
    metrics.record_response(client_id, role, "sucesso", elapsed_ms)
    response = make_response(
        jsonify(
            {
                "mensagem": "Requisição atendida.",
                "cliente": client_id,
                "papel": role,
                "protecao_ativa": limiter.enabled,
                "algoritmo": limiter.algorithm if limiter.enabled else None,
                "perfil_processamento": "caro" if perfil_caro else "normal",
                "processamento_medio_ms": processing_ms,
                "processamento_efetivo_ms": round(processamento_efetivo_ms, 1),
                "processamento_simulado_ms": round(processamento_efetivo_ms, 1),
                "duracao_servidor_ms": round(elapsed_ms, 1),
            }
        )
    )
    return _service_headers(response, client_id, role, elapsed_ms)


def _client_id() -> str:
    """Aceita a identidade de laboratório apenas de conexões locais."""
    raw = (request.headers.get(CLIENT_HEADER) or "").strip()
    remote = request.remote_addr or "desconhecido"
    if remote == "127.0.0.1" and raw and CLIENT_PATTERN.fullmatch(raw):
        return raw
    safe_remote = re.sub(r"[^A-Za-z0-9_.-]", "-", remote)[:30]
    return f"navegador-{safe_remote}"


def _service_headers(response, client_id: str, role: str, elapsed_ms: float):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-DDoSLab-Client"] = client_id
    response.headers["X-DDoSLab-Papel"] = role
    response.headers["X-DDoSLab-Duracao-Ms"] = f"{elapsed_ms:.2f}"
    return response
