"""Testes unitários da defesa de conexões lentas."""

from __future__ import annotations

from ddoslab.config import Settings
from ddoslab.connection_guard import ConnectionGuard


def test_ataque_lento_sem_defesa_bloqueia_servico():
    guard = ConnectionGuard(Settings())
    guard.begin_run(False)

    registros = [
        guard.open_connection(f"127.0.0.{10 + indice}")
        for indice in range(7)
    ]
    for registro in registros:
        assert guard.mark_slow(registro) is True

    snapshot = guard.snapshot()
    assert snapshot["conexoes_lentas_ativas"] == 7
    assert snapshot["defesa_ativa"] is False
    assert guard.service_admission() is False
    assert guard.snapshot()["requisicoes_servico_bloqueadas"] == 1

    guard.close_connection(registros[0])
    guard.close_connection(registros[1])
    assert guard.service_admission() is True


def test_defesa_limita_conexoes_lentas_por_cliente():
    guard = ConnectionGuard(Settings())
    guard.begin_run(True)

    primeira = guard.open_connection("127.0.0.50")
    segunda = guard.open_connection("127.0.0.50")
    outra = guard.open_connection("127.0.0.51")

    assert guard.mark_slow(primeira) is True
    assert guard.mark_slow(segunda) is False
    assert guard.mark_slow(outra) is True
    snapshot = guard.snapshot()
    assert snapshot["conexoes_lentas_rejeitadas"] == 1
    assert snapshot["limite_por_cliente"] == 1

    guard.close_connection(segunda)
    assert guard.snapshot()["conexoes_lentas_ativas"] == 2


def test_timeout_libera_vaga_logica_da_conexao_lenta():
    guard = ConnectionGuard(Settings())
    guard.begin_run(True)
    registro = guard.open_connection("127.0.0.60")
    assert guard.mark_slow(registro) is True
    assert guard.snapshot()["conexoes_lentas_ativas"] == 1

    assert guard.mark_timeout(registro) is True
    snapshot = guard.snapshot()
    assert snapshot["conexoes_lentas_ativas"] == 0
    assert snapshot["conexoes_lentas_expiradas"] == 1


def test_cabecalhos_completos_removem_conexao_da_contagem_lenta():
    guard = ConnectionGuard(Settings())
    guard.begin_run(True)
    registro = guard.open_connection("127.0.0.61")
    guard.mark_slow(registro)
    assert guard.snapshot()["conexoes_lentas_ativas"] == 1

    guard.headers_complete(registro, is_service=True)
    assert guard.snapshot()["conexoes_lentas_ativas"] == 0
    assert guard.snapshot()["conexoes_lentas_detectadas"] == 1


def test_defesa_desligada_nao_aplica_limite_por_cliente():
    guard = ConnectionGuard(Settings())
    guard.begin_run(False)
    registros = [guard.open_connection("127.0.0.70") for _ in range(3)]

    assert all(guard.mark_slow(registro) for registro in registros)
    assert guard.snapshot()["limite_por_cliente"] is None
    assert guard.snapshot()["timeout_cabecalhos_s"] == Settings().slow_safety_timeout_s
