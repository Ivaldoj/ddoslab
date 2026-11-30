"""Limitadores de taxa reais: balde de fichas, janela fixa e deslizante."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Protocol

ALGORITHMS = ("token_bucket", "fixed_window", "sliding_window")


class Limiter(Protocol):
    """Contrato mínimo de um limitador por cliente."""

    def consume(self) -> tuple[bool, float]:
        """Tenta consumir uma permissão."""
        ...


class TokenBucket:
    """Balde de fichas thread-safe com relógio injetável para testes."""

    def __init__(
        self,
        rate_per_second: float,
        burst: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if rate_per_second <= 0:
            raise ValueError("A taxa do limitador deve ser positiva.")
        if burst < 1:
            raise ValueError("A rajada do limitador deve ser positiva.")
        self.rate_per_second = float(rate_per_second)
        self.burst = int(burst)
        self._clock = clock
        self._tokens = float(burst)
        self._updated_at = clock()
        self._lock = threading.Lock()

    def consume(self) -> tuple[bool, float]:
        """Tenta consumir uma ficha e devolve (permitido, espera_em_segundos)."""
        with self._lock:
            now = self._clock()
            elapsed = max(0.0, now - self._updated_at)
            self._tokens = min(
                float(self.burst),
                self._tokens + elapsed * self.rate_per_second,
            )
            self._updated_at = now
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return True, 0.0
            missing = 1.0 - self._tokens
            return False, missing / self.rate_per_second


class FixedWindowLimiter:
    """Contador por cliente em janelas fixas alinhadas ao relógio.

    A fronteira é global (epoch dividido pelo tamanho da janela), o que expõe
    corretamente a possibilidade de rajada na transição entre janelas.
    """

    def __init__(
        self,
        rate_per_second: float,
        window_seconds: float,
        limit: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if rate_per_second <= 0:
            raise ValueError("A taxa do limitador deve ser positiva.")
        if window_seconds <= 0:
            raise ValueError("A janela do limitador deve ser positiva.")
        self.rate_per_second = float(rate_per_second)
        self.window_seconds = float(window_seconds)
        self.limit = (
            int(limit)
            if limit is not None
            else max(1, int(round(rate_per_second * window_seconds)))
        )
        self._clock = clock
        self._window_index: int | None = None
        self._count = 0
        self._lock = threading.Lock()

    def consume(self) -> tuple[bool, float]:
        with self._lock:
            now = self._clock()
            window_index = int(now // self.window_seconds)
            if window_index != self._window_index:
                self._window_index = window_index
                self._count = 0
            if self._count < self.limit:
                self._count += 1
                return True, 0.0
            window_end = (window_index + 1) * self.window_seconds
            return False, max(0.0, window_end - now)


class SlidingWindowLimiter:
    """Registro de instantes aceitos em uma janela móvel por cliente."""

    def __init__(
        self,
        rate_per_second: float,
        window_seconds: float,
        limit: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if rate_per_second <= 0:
            raise ValueError("A taxa do limitador deve ser positiva.")
        if window_seconds <= 0:
            raise ValueError("A janela do limitador deve ser positiva.")
        self.rate_per_second = float(rate_per_second)
        self.window_seconds = float(window_seconds)
        self.limit = (
            int(limit)
            if limit is not None
            else max(1, int(round(rate_per_second * window_seconds)))
        )
        self._clock = clock
        self._events: deque[float] = deque()
        self._lock = threading.Lock()

    def consume(self) -> tuple[bool, float]:
        with self._lock:
            now = self._clock()
            cutoff = now - self.window_seconds
            while self._events and self._events[0] <= cutoff:
                self._events.popleft()
            if len(self._events) < self.limit:
                self._events.append(now)
                return True, 0.0
            retry_after = max(0.0, self._events[0] + self.window_seconds - now)
            return False, retry_after


class RateLimiterRegistry:
    """Aplica um limitador independente para cada identificador de cliente."""

    def __init__(
        self,
        rate_per_second: float,
        burst: int,
        window_seconds: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.rate_per_second = float(rate_per_second)
        self.burst = int(burst)
        self.window_seconds = float(window_seconds)
        self.window_limit = max(
            1,
            int(round(self.rate_per_second * self.window_seconds)),
        )
        self._clock = clock
        self._enabled = False
        self._algorithm = "token_bucket"
        self._limiters: dict[str, Limiter] = {}
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        with self._lock:
            return self._enabled

    @property
    def algorithm(self) -> str:
        with self._lock:
            return self._algorithm

    def configure(self, enabled: bool, algorithm: str | None = None) -> None:
        """Liga/desliga a proteção, escolhe o algoritmo e descarta o estado."""
        with self._lock:
            if algorithm is None:
                algorithm = self._algorithm
            if algorithm not in ALGORITHMS:
                raise ValueError("Algoritmo de limitação desconhecido.")
            self._enabled = bool(enabled)
            self._algorithm = algorithm
            self._limiters.clear()

    def reset(self, enabled: bool = False) -> None:
        self.configure(enabled, "token_bucket")

    def _create_limiter(self) -> Limiter:
        if self._algorithm == "token_bucket":
            return TokenBucket(
                self.rate_per_second,
                self.burst,
                clock=self._clock,
            )
        if self._algorithm == "fixed_window":
            return FixedWindowLimiter(
                self.rate_per_second,
                self.window_seconds,
                limit=self.window_limit,
                clock=self._clock,
            )
        return SlidingWindowLimiter(
            self.rate_per_second,
            self.window_seconds,
            limit=self.window_limit,
            clock=self._clock,
        )

    def allow(self, client_id: str) -> tuple[bool, float]:
        """Verifica a taxa do cliente; desligado, permite sem consumir estado."""
        with self._lock:
            enabled = self._enabled
            if not enabled:
                return True, 0.0
            limiter = self._limiters.get(client_id)
            if limiter is None:
                limiter = self._create_limiter()
                self._limiters[client_id] = limiter
        return limiter.consume()

    def retry_after_seconds(self, wait_s: float | None = None) -> int:
        """Tempo de espera arredondado para cima, com mínimo de um segundo."""
        if wait_s is None:
            wait_s = 1.0 / self.rate_per_second
        return max(1, math.ceil(wait_s))

    def active_clients(self) -> int:
        with self._lock:
            return len(self._limiters)

    def status(self) -> dict[str, object]:
        with self._lock:
            return {
                "ativo": self._enabled,
                "algoritmo": self._algorithm,
                "taxa_por_segundo": self.rate_per_second,
                "capacidade_balde": self.burst,
                "janela_s": self.window_seconds,
                "limite_por_janela": self.window_limit,
            }
