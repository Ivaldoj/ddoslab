"""Protocolo comparativo para ataques de conexão lenta e requisição cara."""

from __future__ import annotations

import logging
import math
import threading
from datetime import datetime

from .config import AttackScenario, Condition, Settings
from .experiment import ExperimentError, ExperimentManager

logger = logging.getLogger(__name__)

ATTACK_METRICS = (
    "taxa_sucesso_legitimo",
    "sucessos_legitimos",
    "falhas_legitimas",
    "p95_legitimo_ms",
    "sucessos_total",
    "sucessos_caros",
    "falhas_caras",
    "rejeitados_429",
    "falhas_503",
    "p95_virtual_ms",
    "conexoes_lentas_detectadas",
    "conexoes_lentas_rejeitadas",
    "conexoes_lentas_expiradas",
    "requisicoes_servico_bloqueadas",
    "conexoes_lentas_ativas",
)


class AttackError(Exception):
    """Erro de validação ou estado do laboratório de ataques."""


def build_attack_plan(
    settings: Settings,
    attack: AttackScenario,
    repetitions: int,
) -> list[tuple[int, int, Condition, bool | None]]:
    """Monta o plano de quatro condições e, no ataque lento, duas defesas."""
    if repetitions < 4 or repetitions % 4 != 0:
        raise ValueError(
            "O número de repetições de ataque deve ser múltiplo de quatro."
        )
    plan: list[tuple[int, int, Condition, bool | None]] = []
    sequence = 1
    base = list(settings.conditions)
    for repetition in range(1, repetitions + 1):
        shift = (repetition - 1) % len(base)
        rotated = base[shift:] + base[:shift]
        for position, condition in enumerate(rotated):
            if attack.kind == "lento":
                states = (
                    (False, True)
                    if (repetition + position) % 2 == 0
                    else (True, False)
                )
                for defense in states:
                    plan.append((repetition, sequence, condition, defense))
                    sequence += 1
            else:
                plan.append((repetition, sequence, condition, None))
                sequence += 1
    return plan


def _number(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _metrics_for(run: dict[str, object]) -> dict[str, float | None]:
    legit = run.get("legitimo") or {}
    total = run.get("total") or {}
    virtual = run.get("virtual") or {}
    conexoes = run.get("conexoes") or {}
    return {
        "taxa_sucesso_legitimo": _number(legit.get("taxa_sucesso")),
        "sucessos_legitimos": _number(legit.get("sucesso")),
        "falhas_legitimas": _number(legit.get("falhas_disponibilidade")),
        "p95_legitimo_ms": _number(legit.get("latencia_p95_ms")),
        "sucessos_total": _number(total.get("sucesso")),
        "sucessos_caros": _number(virtual.get("sucesso")),
        "falhas_caras": _number(virtual.get("falha_capacidade")),
        "rejeitados_429": _number(total.get("rejeitado")),
        "falhas_503": _number(total.get("falha_capacidade")),
        "p95_virtual_ms": _number(virtual.get("latencia_p95_ms")),
        "conexoes_lentas_detectadas": _number(
            conexoes.get("conexoes_lentas_detectadas")
        ),
        "conexoes_lentas_rejeitadas": _number(
            conexoes.get("conexoes_lentas_rejeitadas")
        ),
        "conexoes_lentas_expiradas": _number(
            conexoes.get("conexoes_lentas_expiradas")
        ),
        "requisicoes_servico_bloqueadas": _number(
            conexoes.get("requisicoes_servico_bloqueadas")
        ),
        "conexoes_lentas_ativas": _number(
            conexoes.get("conexoes_lentas_ativas")
        ),
    }


def _stats(values: list[float | None]) -> dict[str, object]:
    valid = [float(value) for value in values if value is not None]
    if not valid:
        return {
            "amostras": 0,
            "media": None,
            "desvio_padrao": None,
            "minimo": None,
            "maximo": None,
            "amplitude": None,
        }
    media = sum(valid) / len(valid)
    if len(valid) > 1:
        variance = sum((value - media) ** 2 for value in valid) / (
            len(valid) - 1
        )
        deviation = math.sqrt(variance)
    else:
        deviation = 0.0
    minimo = min(valid)
    maximo = max(valid)
    return {
        "amostras": len(valid),
        "media": round(media, 2),
        "desvio_padrao": round(deviation, 2),
        "minimo": round(minimo, 2),
        "maximo": round(maximo, 2),
        "amplitude": round(maximo - minimo, 2),
    }


def _trim(
    summary: dict[str, object],
    repetition: int,
    sequence: int,
    defense: bool | None,
):
    return {
        "sequencia": sequence,
        "repeticao": repetition,
        "id_execucao": summary.get("id_execucao"),
        "modo": summary.get("modo"),
        "ataque": summary.get("ataque"),
        "defesa_conexao": defense,
        "condicao": summary.get("condicao"),
        "algoritmo": summary.get("algoritmo"),
        "protecao_ativa": summary.get("protecao_ativa"),
        "motivo_encerramento": summary.get("motivo_encerramento"),
        "iniciado_em": summary.get("iniciado_em"),
        "finalizado_em": summary.get("finalizado_em"),
        "duracao_medida_s": summary.get("duracao_medida_s"),
        "total": summary.get("total"),
        "legitimo": summary.get("legitimo"),
        "virtual": summary.get("virtual"),
        "conexoes": summary.get("conexoes"),
    }


def aggregate_attack_runs(
    runs: list[dict[str, object]],
    settings: Settings,
    attack: AttackScenario,
) -> list[dict[str, object]]:
    variants: list[tuple[Condition, bool | None]] = []
    for condition in settings.conditions:
        if attack.kind == "lento":
            variants.append((condition, False))
            variants.append((condition, True))
        else:
            variants.append((condition, None))

    groups: dict[tuple[str, bool | None], list[dict[str, object]]] = {
        (condition.key, defense): [] for condition, defense in variants
    }
    for run in runs:
        condition = run.get("condicao") or {}
        key = condition.get("chave")
        defense = run.get("defesa_conexao")
        if (key, defense) in groups:
            groups[(key, defense)].append(run)

    result = []
    for condition, defense in variants:
        selected = groups[(condition.key, defense)]
        metrics = {
            name: _stats([_metrics_for(run)[name] for run in selected])
            for name in ATTACK_METRICS
        }
        suffix = (
            " · com defesa"
            if defense is True
            else " · sem defesa"
            if defense is False
            else ""
        )
        result.append(
            {
                "chave": f"{condition.key}-{'defesa' if defense else 'sem'}",
                "rotulo": f"{condition.label}{suffix}",
                "condicao": condition.as_dict(),
                "defesa_conexao": defense,
                "execucoes": len(selected),
                "metricas": metrics,
            }
        )
    return result


class AttackRunner:
    """Executa ataques de recurso nas quatro condições do laboratório."""

    def __init__(self, settings: Settings, manager: ExperimentManager) -> None:
        self.settings = settings
        self.manager = manager
        self._lock = threading.RLock()
        self._state = "ocioso"
        self._attack: AttackScenario | None = None
        self._repetitions = 0
        self._plan: list[tuple[int, int, Condition, bool | None]] = []
        self._runs: list[dict[str, object]] = []
        self._current: dict[str, object] | None = None
        self._started_at: str | None = None
        self._finished_at: str | None = None
        self._error: str | None = None
        self._cancel = threading.Event()
        self._done = threading.Event()
        self._done.set()
        self._thread: threading.Thread | None = None

    def start(self, attack_key: str, repetitions: int) -> dict[str, object]:
        attack = self.settings.attack_scenario(attack_key)
        if attack is None:
            raise AttackError("Tipo de ataque inválido.")
        if repetitions not in self.settings.attack_repetitions:
            raise AttackError("Número de repetições de ataque inválido.")
        with self._lock:
            if self._state == "executando":
                raise AttackError("Já existe um experimento de ataque em execução.")
        if self.manager.is_running():
            raise AttackError("Aguarde ou pare a execução atual antes do ataque.")

        self.manager.reset()
        plan = build_attack_plan(self.settings, attack, repetitions)
        with self._lock:
            self._state = "executando"
            self._attack = attack
            self._repetitions = repetitions
            self._plan = plan
            self._runs = []
            self._current = None
            self._started_at = _now_iso()
            self._finished_at = None
            self._error = None
            self._cancel = threading.Event()
            self._done = threading.Event()
            self._thread = threading.Thread(
                target=self._run,
                name="ataques-de-recurso",
                daemon=True,
            )
            self._thread.start()
        return self.status()

    def _run(self) -> None:
        attack = self._attack
        plan = list(self._plan)
        error: str | None = None
        try:
            for repetition, sequence, condition, defense in plan:
                if self._cancel.is_set():
                    break
                with self._lock:
                    self._current = {
                        "sequencia": sequence,
                        "repeticao": repetition,
                        "condicao": condition.as_dict(),
                        "defesa_conexao": defense,
                    }
                try:
                    self.manager.start(
                        "",
                        condition.algorithm_key is not None,
                        condition.algorithm_key,
                        mode="ataque",
                        condition_key=condition.key,
                        attack_key=attack.key,
                        connection_defense=(
                            True if defense is None else defense
                        ),
                    )
                except ExperimentError as exc:
                    error = str(exc)
                    break

                while not self.manager.wait_until_done(0.2):
                    if self._cancel.is_set():
                        self.manager.stop()
                        self.manager.wait_until_done(6.0)
                        break

                summary = self.manager.summary()
                if (
                    summary is not None
                    and summary.get("motivo_encerramento") == "duracao"
                ):
                    with self._lock:
                        self._runs.append(
                            _trim(summary, repetition, sequence, defense)
                        )
                elif summary is None:
                    error = "O ataque não produziu um resumo de métricas."
                    break
                else:
                    if self._cancel.is_set():
                        break
                    error = "Uma execução foi encerrada antes do tempo previsto."
                    break

                with self._lock:
                    self._current = None
                if self._cancel.wait(self.settings.attack_settle_s):
                    break
        except Exception as exc:  # noqa: BLE001 - protege a thread do lote
            logger.exception("Falha inesperada no protocolo de ataques.")
            error = str(exc)
        finally:
            with self._lock:
                total = len(self._plan)
                completed = len(self._runs)
                interrupted = (
                    self._cancel.is_set()
                    or error is not None
                    or completed < total
                )
                self._state = "interrompido" if interrupted else "finalizado"
                self._finished_at = _now_iso()
                self._current = None
                self._error = error
                self._done.set()
            logger.info(
                "Protocolo de ataques finalizado: estado=%s, execuções=%s/%s",
                self._state,
                completed,
                total,
            )

    def stop(self) -> dict[str, object]:
        with self._lock:
            if self._state != "executando":
                return self.status()
            self._cancel.set()
            thread = self._thread
        if self.manager.is_running():
            self.manager.stop()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=12.0)
        return self.status()

    def wait_until_done(self, timeout: float) -> bool:
        with self._lock:
            event = self._done
        return event.wait(timeout)

    def reset(self) -> dict[str, object]:
        with self._lock:
            running = self._state == "executando"
        if running:
            self.stop()
        with self._lock:
            self._state = "ocioso"
            self._attack = None
            self._repetitions = 0
            self._plan = []
            self._runs = []
            self._current = None
            self._started_at = None
            self._finished_at = None
            self._error = None
            self._cancel = threading.Event()
            self._done = threading.Event()
            self._done.set()
            self._thread = None
        logger.info("Resultados dos ataques descartados.")
        return self.status()

    def status(self) -> dict[str, object]:
        with self._lock:
            attack = self._attack
            state = self._state
            plan = list(self._plan)
            runs = list(self._runs)
            current = self._current
            repetitions = self._repetitions
            started_at = self._started_at
            finished_at = self._finished_at
            error = self._error
        total = len(plan)
        completed = len(runs)
        aggregates = (
            aggregate_attack_runs(runs, self.settings, attack)
            if attack is not None
            else []
        )
        estimated = (
            round(
                total * attack.duration_s
                + max(0, total - 1) * self.settings.attack_settle_s,
                1,
            )
            if attack is not None and total
            else None
        )
        messages = {
            "ocioso": "Nenhum ataque de recurso iniciado.",
            "executando": "Protocolo de ataques de recurso em andamento.",
            "finalizado": "Protocolo de ataques de recurso concluído.",
            "interrompido": "Protocolo de ataques interrompido; há dados parciais.",
        }
        return {
            "estado": state,
            "mensagem": messages.get(state, "Estado desconhecido."),
            "ataque": attack.as_dict() if attack else None,
            "repeticoes": repetitions,
            "total_execucoes": total,
            "concluidas": completed,
            "progresso": round((completed / total) * 100.0, 1) if total else 0.0,
            "execucao_atual": current,
            "iniciado_em": started_at,
            "finalizado_em": finished_at,
            "erro": error,
            "estimativa_s": estimated,
            "ordem_planejada": [
                {
                    "sequencia": sequence,
                    "repeticao": repetition,
                    "condicao": condition.as_dict(),
                    "defesa_conexao": defense,
                }
                for repetition, sequence, condition, defense in plan
            ],
            "resultados_individuais": runs,
            "agregados": aggregates,
            "protocolo": self._protocol(attack, repetitions, total),
        }

    def _protocol(
        self,
        attack: AttackScenario | None,
        repetitions: int,
        total: int,
    ) -> dict[str, object]:
        return {
            "descricao": (
                "As quatro condições de limitação são executadas com o mesmo "
                "gerador de ataque. No ataque lento, cada condição é repetida "
                "com a defesa de conexão desligada e ligada."
            ),
            "condicoes": [
                condition.as_dict() for condition in self.settings.conditions
            ],
            "repeticoes": repetitions,
            "total_execucoes": total,
            "defesa_conexao": {
                "timeout_cabecalhos_s": self.settings.slow_header_timeout_s,
                "timeout_seguranca_s": self.settings.slow_safety_timeout_s,
                "max_por_cliente": self.settings.slow_max_connections_per_client,
                "max_conexoes_servico": self.settings.slow_max_service_connections,
            },
            "requisicao_cara_ms": self.settings.expensive_processing_ms,
            "requisicao_cara_jitter_ms": self.settings.expensive_processing_jitter_ms,
            "requisicao_cara_min_ms": self.settings.expensive_processing_ms
            - self.settings.expensive_processing_jitter_ms,
            "requisicao_cara_max_ms": self.settings.expensive_processing_ms
            + self.settings.expensive_processing_jitter_ms,
            "taxa_nominal_req_s": self.settings.rate_limit_per_second,
            "janela_s": self.settings.window_seconds,
            "limite_por_janela": self.settings.window_limit,
            "intervalo_entre_execucoes_s": self.settings.attack_settle_s,
            "metrica_principal": (
                "Sucesso da sonda legítima automática e bloqueios causados "
                "por conexões lentas."
            ),
            "ataque": attack.as_dict() if attack else None,
        }


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
