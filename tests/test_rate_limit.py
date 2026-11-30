"""Testes dos algoritmos reais de limitação de taxa."""

from __future__ import annotations

import pytest

from ddoslab.rate_limit import (
    FixedWindowLimiter,
    RateLimiterRegistry,
    SlidingWindowLimiter,
    TokenBucket,
)


class RelogioFalso:
    """Relógio monotônico controlável para testes dos limitadores."""

    def __init__(self, inicial: float = 100.0) -> None:
        self.agora = inicial

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


def test_balde_permite_rajada_e_depois_rejeita():
    relogio = RelogioFalso()
    balde = TokenBucket(2.0, 2, clock=relogio)

    assert balde.consume()[0] is True
    assert balde.consume()[0] is True
    permitido, espera = balde.consume()

    assert permitido is False
    assert espera == pytest.approx(0.5)


def test_balde_recarrega_com_o_tempo():
    relogio = RelogioFalso()
    balde = TokenBucket(2.0, 2, clock=relogio)
    balde.consume()
    balde.consume()
    assert balde.consume()[0] is False

    relogio.avancar(0.5)
    assert balde.consume()[0] is True
    assert balde.consume()[0] is False


def test_janela_fixa_respeita_limite_da_janela():
    relogio = RelogioFalso(100.0)
    limitador = FixedWindowLimiter(2.0, 1.0, limit=2, clock=relogio)

    assert limitador.consume()[0] is True
    relogio.avancar(0.1)
    assert limitador.consume()[0] is True
    permitido, espera = limitador.consume()

    assert permitido is False
    assert espera == pytest.approx(0.9)


def test_janela_fixa_reinicia_na_proxima_janela():
    relogio = RelogioFalso(100.0)
    limitador = FixedWindowLimiter(2.0, 1.0, limit=2, clock=relogio)
    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is False

    relogio.avancar(1.0)
    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is True


def test_janela_fixa_expoe_rajada_na_fronteira():
    relogio = RelogioFalso(100.9)
    limitador = FixedWindowLimiter(2.0, 1.0, limit=2, clock=relogio)

    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is True
    relogio.avancar(0.1)
    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is True


def test_janela_deslizante_nao_permite_mais_que_o_limite():
    relogio = RelogioFalso(100.0)
    limitador = SlidingWindowLimiter(2.0, 1.0, limit=2, clock=relogio)

    assert limitador.consume()[0] is True
    relogio.avancar(0.1)
    assert limitador.consume()[0] is True
    permitido, espera = limitador.consume()

    assert permitido is False
    assert espera == pytest.approx(0.9)


def test_janela_deslizante_libera_conforme_os_instantes_expiram():
    relogio = RelogioFalso(100.0)
    limitador = SlidingWindowLimiter(2.0, 1.0, limit=2, clock=relogio)
    limitador.consume()
    relogio.avancar(0.1)
    limitador.consume()
    assert limitador.consume()[0] is False

    relogio.avancar(0.9)
    assert limitador.consume()[0] is True
    assert limitador.consume()[0] is False

    relogio.avancar(0.1)
    assert limitador.consume()[0] is True


def test_limitador_mantem_baldes_independentes():
    relogio = RelogioFalso()
    limitador = RateLimiterRegistry(2.0, 1, clock=relogio)
    limitador.configure(True)

    assert limitador.allow("cliente-a")[0] is True
    assert limitador.allow("cliente-a")[0] is False
    assert limitador.allow("cliente-b")[0] is True
    assert limitador.active_clients() == 2


def test_limitador_desligado_permite_tudo():
    relogio = RelogioFalso()
    limitador = RateLimiterRegistry(1.0, 1, clock=relogio)
    limitador.configure(False)

    for _ in range(20):
        assert limitador.allow("cliente-a")[0] is True
    assert limitador.active_clients() == 0


def test_reconfigurar_limpa_o_estado_dos_baldes():
    relogio = RelogioFalso()
    limitador = RateLimiterRegistry(2.0, 1, clock=relogio)
    limitador.configure(True)
    assert limitador.allow("cliente-a")[0] is True
    assert limitador.allow("cliente-a")[0] is False

    limitador.configure(True)
    assert limitador.allow("cliente-a")[0] is True


def test_registro_seleciona_os_tres_algoritmos():
    relogio = RelogioFalso()
    limitador = RateLimiterRegistry(2.0, 2, window_seconds=1.0, clock=relogio)

    limitador.configure(True, "token_bucket")
    assert limitador.algorithm == "token_bucket"
    assert limitador.status()["limite_por_janela"] == 2
    assert limitador.allow("a")[0] is True

    limitador.configure(True, "fixed_window")
    assert limitador.algorithm == "fixed_window"
    assert limitador.allow("a")[0] is True

    limitador.configure(True, "sliding_window")
    assert limitador.algorithm == "sliding_window"
    assert limitador.allow("a")[0] is True


def test_registro_recusa_algoritmo_desconhecido():
    limitador = RateLimiterRegistry(2.0, 2)

    with pytest.raises(ValueError):
        limitador.configure(True, "algoritmo-inexistente")


def test_rejeicao_traz_retry_after_minimo():
    limitador = RateLimiterRegistry(10.0, 2)
    assert limitador.retry_after_seconds() == 1
    assert limitador.retry_after_seconds(0.1) == 1
    assert limitador.retry_after_seconds(1.2) == 2
