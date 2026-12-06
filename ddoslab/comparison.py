"""Comparação automatizada entre linha de base e algoritmos de mitigação."""

from __future__ import annotations

import logging
import math
import threading
from datetime import datetime

from .config import Condition, Scenario, Settings
from .experiment import ExperimentError, ExperimentManager

logger = logging.getLogger(__name__)

METRIC_NAMES = (
    "taxa_sucesso_legitimo",
    "sucessos_legitimos",
    "sucessos_total",
    "rejeitados_429",
    "falhas_503",
    "falhas_disponibilidade",
    "p50_legitimo_ms",
    "p95_legitimo_ms",
    "p50_total_ms",
    "p95_total_ms",
)


def build_balanced_order(
    conditions: tuple[Condition, ...],
    repetitions: int,
) -> list[tuple[int, int, Condition]]:
    """Gera uma ordem balanceada por rotação entre as condições.

    Cada repetição contém todas as condições uma vez. A rotação distribui
    as condições entre as posições iniciais, reduzindo o efeito de ordem.
    """
    if repetitions < 4 or repetitions % 4 != 0:
        raise ValueError(
            "O número de repetições deve ser múltiplo de quatro (4 ou 8)."
        )
    order: list[tuple[int, int, Condition]] = []
    sequence = 1
    base = list(conditions)
    for repetition in range(1, repetitions + 1):
        shift = (repetition - 1) % len(base)
        rotated = base[shift:] + base[:shift]
        for condition in rotated:
            order.append((repetition, sequence, condition))
            sequence += 1
    return order


def run_metrics(run: dict[str, object]) -> dict[str, float | None]:
    """Extrai as métricas comparáveis de um resumo individual."""
    legitimo = run.get("legitimo") or {}
    total = run.get("total") or {}
    return {
        "taxa_sucesso_legitimo": _number(legitimo.get("taxa_sucesso")),
        "sucessos_legitimos": _number(legitimo.get("sucesso")),
        "sucessos_total": _number(total.get("sucesso")),
        "rejeitados_429": _number(total.get("rejeitado")),
        "falhas_503": _number(total.get("falha_capacidade")),
        "falhas_disponibilidade": _number(
            total.get("falhas_disponibilidade")
        ),
        "p50_legitimo_ms": _number(legitimo.get("latencia_p50_ms")),
        "p95_legitimo_ms": _number(legitimo.get("latencia_p95_ms")),
        "p50_total_ms": _number(total.get("latencia_p50_ms")),
        "p95_total_ms": _number(total.get("latencia_p95_ms")),
    }


def aggregate_condition_runs(
    runs: list[dict[str, object]],
    conditions: tuple[Condition, ...],
) -> list[dict[str, object]]:
    """Agrega execuções por condição, incluindo dispersão entre repetições."""
    grouped: dict[str, list[dict[str, object]]] = {
        condition.key: [] for condition in conditions
    }
    for run in runs:
        condition = run.get("condicao") or {}
        key = condition.get("chave")
        if key in grouped:
            grouped[key].append(run)

    aggregates = []
    for condition in conditions:
        selected = grouped[condition.key]
        metrics = {
            name: _stats([run_metrics(run)[name] for run in selected])
            for name in METRIC_NAMES
        }
        aggregates.append(
            {
                "condicao": condition.as_dict(),
                "execucoes": len(selected),
                "metricas": metrics,
            }
        )
    return aggregates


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
        desvio = math.sqrt(variance)
    else:
        desvio = 0.0
    minimo = min(valid)
    maximo = max(valid)
    return {
        "amostras": len(valid),
        "media": round(media, 2),
        "desvio_padrao": round(desvio, 2),
        "minimo": round(minimo, 2),
        "maximo": round(maximo, 2),
        "amplitude": round(maximo - minimo, 2),
    }


def _number(value: object) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def trim_run(
    summary: dict[str, object],
    repetition: int,
    sequence: int,
) -> dict[str, object]:
    """Mantém no resultado comparativo os campos necessários para auditoria."""
    return {
        "sequencia": sequence,
        "repeticao": repetition,
        "id_execucao": summary.get("id_execucao"),
        "modo": summary.get("modo"),
        "cenario": summary.get("cenario"),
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
    }


class ComparisonError(Exception):
    """Erro de validação ou estado da comparação automatizada."""


class ComparisonRunner:
    """Executa, em sequência, todas as condições com repetições balanceadas."""

    def __init__(self, settings: Settings, manager: ExperimentManager) -> None:
        self.settings = settings
        self.manager = manager
        self._lock = threading.RLock()
        self._state = "ocioso"
        self._scenario = None
        self._repetitions = 0
        self._order: list[tuple[int, int, Condition]] = []
        self._runs: list[dict[str, object]] = []
        self._current: dict[str, object] | None = None
        self._started_at: str | None = None
        self._finished_at: str | None = None
        self._error: str | None = None
        self._cancel = threading.Event()
        self._done = threading.Event()
        self._done.set()
        self._thread: threading.Thread | None = None

    def start(
        self,
        scenario_key: str,
        repetitions: int,
    ) -> dict[str, object]:
        scenario = self.settings.scenario(scenario_key)
        if scenario is None:
            raise ComparisonError(
                "Cenário inválido. Selecione uma opção permitida."
            )
        if repetitions not in self.settings.comparison_repetitions:
            raise ComparisonError(
                "Número de repetições inválido para o protocolo."
            )
        with self._lock:
            if self._state == "executando":
                raise ComparisonError("Já existe uma comparação em execução.")
        if self.manager.is_running():
            raise ComparisonError(
                "Aguarde ou pare o experimento manual antes de comparar."
            )

        self.manager.reset()
        order = build_balanced_order(self.settings.conditions, repetitions)
        with self._lock:
            self._state = "executando"
            self._scenario = scenario
            self._repetitions = repetitions
            self._order = order
            self._runs = []
            self._current = None
            self._started_at = _now_iso()
            self._finished_at = None
            self._error = None
            self._cancel = threading.Event()
            self._done = threading.Event()
            self._thread = threading.Thread(
                target=self._run,
                name="comparacao-automatizada",
                daemon=True,
            )
            self._thread.start()
        return self.status()

    def _run(self) -> None:
        scenario = self._scenario
        order = list(self._order)
        error: str | None = None
        try:
            for repetition, sequence, condition in order:
                if self._cancel.is_set():
                    break
                with self._lock:
                    self._current = {
                        "sequencia": sequence,
                        "repeticao": repetition,
                        "condicao": condition.as_dict(),
                    }
                try:
                    self.manager.start(
                        scenario.key,
                        condition.algorithm_key is not None,
                        condition.algorithm_key,
                        mode="comparativo",
                        condition_key=condition.key,
                    )
                except ExperimentError as exc:
                    error = str(exc)
                    break

                while not self.manager.wait_until_done(0.2):
                    if self._cancel.is_set():
                        self.manager.stop()
                        self.manager.wait_until_done(5.0)
                        break

                summary = self.manager.summary()
                if (
                    summary is not None
                    and summary.get("motivo_encerramento") == "duracao"
                ):
                    run = trim_run(summary, repetition, sequence)
                    with self._lock:
                        self._runs.append(run)
                elif summary is None:
                    error = "A execução não produziu um resumo de métricas."
                    break
                else:
                    if self._cancel.is_set():
                        break
                    error = "Uma execução foi encerrada antes do tempo previsto."
                    break

                with self._lock:
                    self._current = None
                if self._cancel.wait(self.settings.comparison_settle_s):
                    break
        except Exception as exc:  # noqa: BLE001 - protege a thread do lote
            logger.exception("Falha inesperada na comparação automatizada.")
            error = str(exc)
        finally:
            with self._lock:
                total = len(self._order)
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
                "Comparação finalizada: estado=%s, execuções=%s/%s",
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
            self._scenario = None
            self._repetitions = 0
            self._order = []
            self._runs = []
            self._current = None
            self._started_at = None
            self._finished_at = None
            self._error = None
            self._cancel = threading.Event()
            self._done = threading.Event()
            self._done.set()
            self._thread = None
        logger.info("Resultados da comparação automatizada descartados.")
        return self.status()

    def status(self) -> dict[str, object]:
        with self._lock:
            state = self._state
            scenario = self._scenario
            repetitions = self._repetitions
            order = list(self._order)
            runs = list(self._runs)
            current = self._current
            started_at = self._started_at
            finished_at = self._finished_at
            error = self._error
        total = len(order)
        completed = len(runs)
        aggregates = aggregate_condition_runs(runs, self.settings.conditions)
        planned_order = [
            {
                "sequencia": sequence,
                "repeticao": repetition,
                "condicao": condition.as_dict(),
            }
            for repetition, sequence, condition in order
        ]
        mensagens = {
            "ocioso": "Nenhuma comparação automatizada iniciada.",
            "executando": "Comparação automatizada em andamento.",
            "finalizado": "Comparação automatizada concluída.",
            "interrompido": "Comparação automatizada interrompida; há resultados parciais.",
        }
        return {
            "estado": state,
            "mensagem": mensagens.get(state, "Estado desconhecido."),
            "cenario": scenario.as_dict() if scenario else None,
            "repeticoes": repetitions,
            "total_execucoes": total,
            "concluidas": completed,
            "progresso": round((completed / total) * 100.0, 1) if total else 0.0,
            "execucao_atual": current,
            "iniciado_em": started_at,
            "finalizado_em": finished_at,
            "erro": error,
            "ordem_planejada": planned_order,
            "resultados_individuais": runs,
            "agregados": aggregates,
            "protocolo": self._protocol(scenario, repetitions, total),
        }

    def _protocol(
        self,
        scenario: Scenario | None,
        repetitions: int,
        total: int,
    ) -> dict[str, object]:
        return {
            "descricao": (
                "Cada condição é executada com o mesmo cenário, limites de "
                "tráfego, capacidade e critério de medição. A ordem é "
                "balanceada por rotação entre repetições."
            ),
            "condicoes": [
                condition.as_dict() for condition in self.settings.conditions
            ],
            "taxa_nominal_req_s": self.settings.rate_limit_per_second,
            "capacidade_balde": self.settings.rate_limit_burst,
            "janela_s": self.settings.window_seconds,
            "limite_por_janela": self.settings.window_limit,
            "capacidade_servico": self.settings.max_concurrent,
            "processamento_simulado_ms": self.settings.processing_ms,
            "processamento_jitter_ms": self.settings.processing_jitter_ms,
            "processamento_min_ms": self.settings.processing_ms
            - self.settings.processing_jitter_ms,
            "processamento_max_ms": self.settings.processing_ms
            + self.settings.processing_jitter_ms,
            "intervalo_entre_execucoes_s": self.settings.comparison_settle_s,
            "metrica_principal": (
                "Taxa de sucesso da sonda legítima automática, medida por "
                "requisições HTTP reais."
            ),
            "estimativa_s": (
                self.settings.comparison_estimated_seconds(
                    scenario, repetitions
                )
                if scenario and repetitions
                else None
            ),
            "total_execucoes": total,
        }


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
