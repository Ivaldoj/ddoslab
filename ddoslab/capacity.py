"""Capacidade de atendimento intencionalmente limitada do serviço local."""

from __future__ import annotations

import random
import threading
import time


class ServiceCapacity:
    """Controla quantas requisições podem ser processadas ao mesmo tempo.

    O processamento usa uma pausa aleatória, uniforme em uma faixa simétrica
    ao redor da média configurada, para representar trabalho de CPU/IO sem
    esgotar a máquina.
    """

    def __init__(
        self,
        max_concurrent: int,
        processing_ms: int,
        jitter_ms: int = 0,
    ) -> None:
        if max_concurrent < 1:
            raise ValueError("A concorrência máxima deve ser positiva.")
        if processing_ms < 1:
            raise ValueError("O processamento simulado deve ser positivo.")
        if jitter_ms < 0 or jitter_ms >= processing_ms:
            raise ValueError("A variação do processamento é inválida.")
        self.max_concurrent = max_concurrent
        self.processing_ms = processing_ms
        self.jitter_ms = jitter_ms
        self._random = random.Random()
        self._semaphore = threading.BoundedSemaphore(max_concurrent)
        self._active = 0
        self._lock = threading.Lock()

    def try_acquire(self) -> bool:
        """Tenta ocupar uma vaga sem enfileirar a requisição."""
        acquired = self._semaphore.acquire(blocking=False)
        if acquired:
            with self._lock:
                self._active += 1
        return acquired

    def release(self) -> None:
        with self._lock:
            self._active = max(0, self._active - 1)
        self._semaphore.release()

    def process(
        self,
        processing_ms: int | None = None,
        jitter_ms: int | None = None,
    ) -> float:
        """Executa o processamento sintético e devolve a duração sorteada."""
        base_ms = self.processing_ms if processing_ms is None else processing_ms
        spread_ms = self.jitter_ms if jitter_ms is None else jitter_ms
        minimo = max(1.0, float(base_ms - spread_ms))
        maximo = max(minimo, float(base_ms + spread_ms))
        duration_ms = self._random.uniform(minimo, maximo)
        time.sleep(duration_ms / 1000.0)
        return duration_ms

    @property
    def active(self) -> int:
        with self._lock:
            return self._active

    def status(self) -> dict[str, object]:
        return {
            "ocupadas": self.active,
            "maximo": self.max_concurrent,
            "processamento_simulado_ms": self.processing_ms,
            "processamento_jitter_ms": self.jitter_ms,
            "processamento_min_ms": max(1, self.processing_ms - self.jitter_ms),
            "processamento_max_ms": self.processing_ms + self.jitter_ms,
        }
