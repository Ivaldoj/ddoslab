"""Controle de conexões lentas, tempo limite de cabeçalhos e limite por cliente."""

from __future__ import annotations

import itertools
import threading
import time
from dataclasses import dataclass

from .config import Settings


@dataclass
class ConnectionRecord:
    """Estado de uma conexão TCP observada pelo servidor de laboratório."""

    identifier: int
    client_ip: str
    opened_at: float
    is_slow: bool = False
    headers_complete: bool = False
    closed: bool = False
    rejected: bool = False
    timed_out: bool = False


class ConnectionGuard:
    """Aplica defesa de conexão e mantém métricas reais do ataque lento.

    Conexões rápidas, como as do painel, não entram na contagem de conexões
    lentas. Apenas conexões que permanecem sem cabeçalhos completos após o
    limiar são classificadas como lentas.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.RLock()
        self._ids = itertools.count(1)
        self._defense_enabled = True
        self._slow_active: dict[int, ConnectionRecord] = {}
        self._slow_by_ip: dict[str, int] = {}
        self._slow_detected = 0
        self._rejected = 0
        self._expired = 0
        self._blocked_service = 0

    @property
    def defense_enabled(self) -> bool:
        with self._lock:
            return self._defense_enabled

    @property
    def detection_threshold_s(self) -> float:
        return self.settings.slow_detection_threshold_s

    def begin_run(self, defense_enabled: bool) -> None:
        """Reinicia os contadores e configura a defesa para uma execução."""
        with self._lock:
            self._defense_enabled = bool(defense_enabled)
            self._slow_active.clear()
            self._slow_by_ip.clear()
            self._slow_detected = 0
            self._rejected = 0
            self._expired = 0
            self._blocked_service = 0

    def reset(self) -> None:
        self.begin_run(True)

    def open_connection(self, client_ip: str) -> ConnectionRecord:
        with self._lock:
            record = ConnectionRecord(
                identifier=next(self._ids),
                client_ip=client_ip,
                opened_at=time.monotonic(),
            )
        return record

    def begin_request(self, record: ConnectionRecord) -> None:
        """Prepara o registro para um novo request no mesmo keep-alive."""
        with self._lock:
            if record.closed:
                return
            record.headers_complete = False
            record.timed_out = False
            record.rejected = False

    def header_timeout_s(self) -> float:
        with self._lock:
            if self._defense_enabled:
                return self.settings.slow_header_timeout_s
            return self.settings.slow_safety_timeout_s

    def per_client_limit(self) -> int | None:
        with self._lock:
            if self._defense_enabled:
                return self.settings.slow_max_connections_per_client
            return None

    def mark_slow(self, record: ConnectionRecord) -> bool:
        """Classifica a conexão como lenta e devolve se ela pode continuar."""
        with self._lock:
            if (
                record.closed
                or record.headers_complete
                or record.is_slow
            ):
                return True
            record.is_slow = True
            self._slow_detected += 1
            self._slow_active[record.identifier] = record
            self._slow_by_ip[record.client_ip] = (
                self._slow_by_ip.get(record.client_ip, 0) + 1
            )
            too_many_total = (
                len(self._slow_active)
                > self.settings.slow_max_total_connections
            )
            too_many_client = (
                self._defense_enabled
                and self._slow_by_ip[record.client_ip]
                > self.settings.slow_max_connections_per_client
            )
            if too_many_total or too_many_client:
                record.rejected = True
                self._rejected += 1
                return False
            return True

    def headers_complete(
        self,
        record: ConnectionRecord,
        is_service: bool,
    ) -> None:
        with self._lock:
            if record.closed or record.headers_complete:
                return
            record.headers_complete = True
            if record.is_slow:
                self._remove_slow(record)

    def mark_timeout(self, record: ConnectionRecord) -> bool:
        with self._lock:
            if record.closed or record.headers_complete:
                return False
            if not record.timed_out:
                record.timed_out = True
                self._expired += 1
                # A vaga lógica é liberada no tempo limite, mesmo que o soquete
                # do cliente demore a perceber o encerramento no sistema.
                self._remove_slow(record)
            return True

    def close_connection(self, record: ConnectionRecord) -> None:
        with self._lock:
            if record.closed:
                return
            record.closed = True
            self._remove_slow(record)

    def _remove_slow(self, record: ConnectionRecord) -> None:
        if record.identifier not in self._slow_active:
            return
        self._slow_active.pop(record.identifier, None)
        remaining = max(
            0,
            self._slow_by_ip.get(record.client_ip, 0) - 1,
        )
        if remaining:
            self._slow_by_ip[record.client_ip] = remaining
        else:
            self._slow_by_ip.pop(record.client_ip, None)

    def service_admission(self) -> bool:
        """Autoriza uma requisição do serviço se não houver lentas suficientes."""
        with self._lock:
            if len(self._slow_active) >= self.settings.slow_max_service_connections:
                self._blocked_service += 1
                return False
            return True

    def snapshot(self) -> dict[str, object]:
        with self._lock:
            return {
                "defesa_ativa": self._defense_enabled,
                "conexoes_lentas_ativas": len(self._slow_active),
                "conexoes_lentas_detectadas": self._slow_detected,
                "conexoes_lentas_rejeitadas": self._rejected,
                "conexoes_lentas_expiradas": self._expired,
                "requisicoes_servico_bloqueadas": self._blocked_service,
                "limite_conexoes_servico": self.settings.slow_max_service_connections,
                "limite_por_cliente": (
                    self.settings.slow_max_connections_per_client
                    if self._defense_enabled
                    else None
                ),
                "timeout_cabecalhos_s": (
                    self.settings.slow_header_timeout_s
                    if self._defense_enabled
                    else self.settings.slow_safety_timeout_s
                ),
                "timeout_defesa_s": self.settings.slow_header_timeout_s,
                "timeout_seguranca_s": self.settings.slow_safety_timeout_s,
                "clientes_lentos": len(self._slow_by_ip),
            }
