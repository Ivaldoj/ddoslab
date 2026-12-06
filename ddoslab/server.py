"""Servidor HTTP instrumentado para conexões lentas do laboratório."""

from __future__ import annotations

import socket
import sys
import threading
from urllib.parse import urlsplit

from werkzeug.serving import ThreadedWSGIServer, WSGIRequestHandler

from .connection_guard import ConnectionGuard, ConnectionRecord


class _HeaderTrackingReader:
    """Encapsula o rfile e registra se o bloco de cabeçalhos terminou."""

    def __init__(self, raw) -> None:
        self._raw = raw
        self._request_line_seen = False
        self.saw_header_end = False

    def reset(self) -> None:
        self._request_line_seen = False
        self.saw_header_end = False

    def readline(self, *args, **kwargs):
        line = self._raw.readline(*args, **kwargs)
        if not self._request_line_seen:
            if line:
                self._request_line_seen = True
        elif line in (b"\r\n", b"\n"):
            self.saw_header_end = True
        return line

    def __getattr__(self, name):
        return getattr(self._raw, name)


class LaboratoryRequestHandler(WSGIRequestHandler):
    """Lê cabeçalhos com detecção de lentidão e prazos de segurança."""

    server: "LaboratoryWSGIServer"

    def setup(self) -> None:
        super().setup()
        self._guard_reader = _HeaderTrackingReader(self.rfile)
        self.rfile = self._guard_reader
        self._guard_record: ConnectionRecord | None = None
        self._slow_timer: threading.Timer | None = None
        self._header_timer: threading.Timer | None = None
        self._headers_done = False
        self._guard_aborted = False
        guard = getattr(self.server, "connection_guard", None)
        if guard is not None:
            self._guard_record = guard.open_connection(self.client_address[0])

    def handle_one_request(self) -> None:
        self._headers_done = False
        self._guard_aborted = False
        self._guard_reader.reset()
        guard = getattr(self.server, "connection_guard", None)
        if guard is not None and self._guard_record is not None:
            guard.begin_request(self._guard_record)
        self._start_guard_timers()
        try:
            super().handle_one_request()
        except (TimeoutError, ConnectionError, OSError):
            self.close_connection = True
        finally:
            self._cancel_guard_timers()

    def parse_request(self) -> bool:
        parsed = super().parse_request()
        if not parsed:
            return False
        if self._guard_aborted or not self._guard_reader.saw_header_end:
            self.close_connection = True
            return False
        self._headers_done = True
        self._cancel_guard_timers()
        guard = getattr(self.server, "connection_guard", None)
        if guard is not None and self._guard_record is not None:
            path = urlsplit(self.path).path
            guard.headers_complete(
                self._guard_record,
                path.startswith("/api/servico"),
            )
        return True

    def _start_guard_timers(self) -> None:
        guard = getattr(self.server, "connection_guard", None)
        if guard is None or self._guard_record is None:
            return
        self._cancel_guard_timers()
        self._slow_timer = threading.Timer(
            guard.detection_threshold_s,
            self._mark_slow,
        )
        self._slow_timer.daemon = True
        self._slow_timer.start()
        self._header_timer = threading.Timer(
            guard.header_timeout_s(),
            self._timeout_headers,
        )
        self._header_timer.daemon = True
        self._header_timer.start()

    def _cancel_guard_timers(self) -> None:
        for timer in (self._slow_timer, self._header_timer):
            if timer is not None:
                timer.cancel()
        self._slow_timer = None
        self._header_timer = None

    def _mark_slow(self) -> None:
        if self._headers_done or self._guard_record is None:
            return
        guard = getattr(self.server, "connection_guard", None)
        if guard is None:
            return
        if not guard.mark_slow(self._guard_record):
            self._guard_shutdown()

    def _timeout_headers(self) -> None:
        if self._headers_done or self._guard_record is None:
            return
        guard = getattr(self.server, "connection_guard", None)
        if guard is None:
            return
        if guard.mark_timeout(self._guard_record):
            self._guard_shutdown()

    def _guard_shutdown(self) -> None:
        self._guard_aborted = True
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.connection.close()
        except OSError:
            pass

    def finish(self) -> None:
        self._cancel_guard_timers()
        guard = getattr(self.server, "connection_guard", None)
        if guard is not None and self._guard_record is not None:
            guard.close_connection(self._guard_record)
        try:
            super().finish()
        except OSError:
            pass


class LaboratoryWSGIServer(ThreadedWSGIServer):
    """Servidor concorrente com guarda de conexões compartilhada."""

    daemon_threads = True

    def __init__(
        self,
        host: str,
        port: int,
        app,
        guard: ConnectionGuard,
    ) -> None:
        self.connection_guard = guard
        super().__init__(
            host,
            port,
            app,
            handler=LaboratoryRequestHandler,
        )

    def handle_error(self, request, client_address) -> None:
        error = sys.exc_info()[1]
        if isinstance(error, (ConnectionError, TimeoutError, OSError)):
            return
        super().handle_error(request, client_address)


def make_laboratory_server(
    host: str,
    port: int,
    app,
    guard: ConnectionGuard,
) -> LaboratoryWSGIServer:
    return LaboratoryWSGIServer(host, port, app, guard)
