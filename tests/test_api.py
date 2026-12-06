"""Testes das rotas HTTP, validação e respostas do serviço limitado."""

from __future__ import annotations

import pytest

from ddoslab.config import Settings


def test_painel_e_renderizado_em_portugues(client):
    resposta = client.get("/")
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 200
    assert 'lang="pt-BR"' in html
    assert "DDoSLab" in html
    assert "Distribuição simulada" in html
    assert "Acessar o serviço agora" in html
    assert "Comparação automatizada" in html
    assert "Janela fixa" in html
    assert "Janela deslizante" in html
    assert "Balde de fichas" in html
    assert "Conexões lentas e requisições caras" in html
    assert "Iniciar ataques" in html
    assert "Ivaldo Pureza Freire Júnior" in html
    assert "Diogo Soares Alves Barreto de Carvalho" in html


def test_estado_expoe_metricas_limites_e_seguranca(client):
    resposta = client.get("/api/estado")
    dados = resposta.get_json()

    assert resposta.status_code == 200
    assert resposta.headers["Cache-Control"] == "no-store"
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'self'" in resposta.headers["Content-Security-Policy"]
    assert dados["servidor"]["endereco_local"] == "127.0.0.1:5000"
    assert dados["experimento"]["estado"] == "ocioso"
    assert dados["metricas"]["total"]["total"] == 0
    assert len(dados["metricas"]["serie_temporal"]) == 60
    assert len(dados["cenarios"]) == 3
    assert len(dados["algoritmos"]) == 3
    assert len(dados["condicoes"]) == 4
    assert dados["comparacao_automatica"]["estado"] == "ocioso"
    assert dados["comparacao_ataques"]["estado"] == "ocioso"
    assert len(dados["ataques"]) == 2
    assert dados["conexoes"]["defesa_ativa"] is True
    assert dados["limites"]["limite_por_janela"] == 2
    assert dados["limites"]["defesa_conexao"]["max_conexoes_servico"] == 6


def test_servico_bem_sucedido_registra_metrica(client):
    resposta = client.get(
        "/api/servico",
        headers={"X-DDoSLab-Client": "cliente-teste"},
    )
    dados = resposta.get_json()

    assert resposta.status_code == 200
    assert dados["mensagem"] == "Requisição atendida."
    assert dados["cliente"] == "cliente-teste"
    assert resposta.headers["X-DDoSLab-Client"] == "cliente-teste"
    assert resposta.headers["X-DDoSLab-Papel"] == "legitimo"

    estado = client.get("/api/estado").get_json()
    assert estado["metricas"]["total"]["sucesso"] == 1
    assert estado["metricas"]["por_cliente"][0]["cliente"] == "cliente-teste"


def test_limitador_por_cliente_e_real(app, client):
    app.extensions["ddoslab"]["rate_limit"].configure(True, "token_bucket")
    cabecalhos = {"X-DDoSLab-Client": "cliente-limitado"}

    assert client.get("/api/servico", headers=cabecalhos).status_code == 200
    assert client.get("/api/servico", headers=cabecalhos).status_code == 200
    terceira = client.get("/api/servico", headers=cabecalhos)

    assert terceira.status_code == 429
    assert terceira.headers["Retry-After"] == "1"
    assert terceira.get_json()["protecao_ativa"] is True
    assert terceira.get_json()["algoritmo"] == "token_bucket"

    estado = client.get("/api/estado").get_json()
    assert estado["metricas"]["por_papel"]["legitimo"]["rejeitado"] == 1


def test_capacidade_esgotada_responde_503(app, client):
    capacidade = app.extensions["ddoslab"]["capacity"]
    vagas_ocupadas = 0
    while capacidade.try_acquire():
        vagas_ocupadas += 1
    assert vagas_ocupadas == capacidade.max_concurrent
    try:
        resposta = client.get("/api/servico")
    finally:
        for _ in range(vagas_ocupadas):
            capacidade.release()

    assert resposta.status_code == 503
    assert resposta.get_json()["mensagem"] == "Capacidade de atendimento esgotada."

    estado = client.get("/api/estado").get_json()
    assert estado["metricas"]["total"]["falha_capacidade"] == 1


def test_iniciar_com_cenario_invalido_falha_em_portugues(client):
    resposta = client.post(
        "/api/experimento/iniciar",
        json={"cenario": "externo", "protecao": False},
    )

    assert resposta.status_code == 409
    assert "Cenário inválido" in resposta.get_json()["erro"]


def test_iniciar_sem_json_valido_falha(client):
    resposta = client.post(
        "/api/experimento/iniciar",
        data="não é json",
        content_type="text/plain",
    )

    assert resposta.status_code == 400
    assert "JSON válido" in resposta.get_json()["erro"]


def test_iniciar_recusa_configuracao_de_alvo_externo(client):
    resposta = client.post(
        "/api/experimento/iniciar",
        json={
            "cenario": "moderado",
            "protecao": False,
            "alvo": "http://exemplo.invalido",
        },
    )

    assert resposta.status_code == 400
    assert "alvo externo" in resposta.get_json()["erro"]


def test_protecao_precisa_ser_booleana(client):
    resposta = client.post(
        "/api/experimento/iniciar",
        json={"cenario": "moderado", "protecao": "sim"},
    )

    assert resposta.status_code == 400
    assert "verdadeiro ou falso" in resposta.get_json()["erro"]


def test_algoritmo_invalido_e_recusado(client):
    resposta = client.post(
        "/api/experimento/iniciar",
        json={
            "cenario": "moderado",
            "protecao": True,
            "algoritmo": "algoritmo-inexistente",
        },
    )

    assert resposta.status_code == 400
    assert "Algoritmo de mitigação inválido" in resposta.get_json()["erro"]


def test_comparacao_valida_entrada_sem_iniciar(client):
    cenario_invalido = client.post(
        "/api/comparacao/iniciar",
        json={"cenario": "externo", "repeticoes": 4},
    )
    repeticoes_invalidas = client.post(
        "/api/comparacao/iniciar",
        json={"cenario": "moderado", "repeticoes": 99},
    )
    alvo_externo = client.post(
        "/api/comparacao/iniciar",
        json={"cenario": "moderado", "repeticoes": 4, "alvo": "externo"},
    )

    assert cenario_invalido.status_code == 400
    assert repeticoes_invalidas.status_code == 400
    assert alvo_externo.status_code == 400
    assert "alvo externo" in alvo_externo.get_json()["erro"]
    assert client.get("/api/estado").get_json()["comparacao_automatica"][
        "estado"
    ] == "ocioso"


def test_ataques_validam_entrada_sem_iniciar(client):
    ataque_invalido = client.post(
        "/api/ataques/iniciar",
        json={"ataque": "externo", "repeticoes": 4},
    )
    repeticoes_invalidas = client.post(
        "/api/ataques/iniciar",
        json={"ataque": "lento", "repeticoes": 9},
    )
    alvo_externo = client.post(
        "/api/ataques/iniciar",
        json={"ataque": "lento", "repeticoes": 4, "alvo": "externo"},
    )

    assert ataque_invalido.status_code == 400
    assert repeticoes_invalidas.status_code == 400
    assert alvo_externo.status_code == 400
    assert "alvo externo" in alvo_externo.get_json()["erro"]
    estado = client.get("/api/estado").get_json()
    assert estado["comparacao_ataques"]["estado"] == "ocioso"
    assert estado["experimento"]["estado"] == "ocioso"


def test_reiniciar_sem_execucao_limpa_o_estado(client):
    client.get("/api/servico")
    resposta = client.post("/api/laboratorio/reiniciar", json={})

    assert resposta.status_code == 200
    estado = client.get("/api/estado").get_json()
    assert estado["experimento"]["estado"] == "ocioso"
    assert estado["metricas"]["total"]["total"] == 0
    assert estado["comparacao"] == {"com_protecao": None, "sem_protecao": None}


def test_acao_de_estado_sem_json_e_recusada(client):
    resposta = client.post(
        "/api/laboratorio/reiniciar",
        data="reiniciar=sim",
        content_type="application/x-www-form-urlencoded",
    )

    assert resposta.status_code == 415
    assert "application/json" in resposta.get_json()["erro"]


def test_api_desconhecida_responde_em_portugues(client):
    resposta = client.get("/api/nao-existe")

    assert resposta.status_code == 404
    assert resposta.get_json()["erro"] == "Rota não encontrada."


def test_limites_sao_fixos_e_somente_locais():
    settings = Settings()

    assert settings.host == "127.0.0.1"
    assert settings.service_url.startswith("http://127.0.0.1:5000/")
    assert settings.max_clients == 8
    assert settings.max_planned_requests == 1600
    assert settings.window_seconds == 1.0
    assert settings.window_limit == 2
    assert settings.rate_limit_burst == 2
    assert set(settings.comparison_repetitions) == {4, 8}
    assert settings.comparison_default_repetitions == 4
    assert settings.public_limits()["max_execucoes_comparacao"] == 32
    assert settings.max_attack_clients == 6
    assert settings.attack_repetitions == (4,)
    assert settings.processing_jitter_ms == 60
    assert settings.expensive_processing_jitter_ms == 300
    assert settings.slow_max_service_connections == 6
    assert settings.expensive_processing_ms == 1200
    assert all(
        cenario.planned_requests <= settings.max_planned_requests
        for cenario in settings.scenarios
    )


def test_configuracao_recusa_capacidade_incompativel_com_a_janela():
    with pytest.raises(ValueError):
        Settings(rate_limit_burst=1)


def test_configuracao_exige_repeticoes_multiplas_de_quatro():
    with pytest.raises(ValueError):
        Settings(
            comparison_repetitions=(3, 4),
            comparison_default_repetitions=4,
            max_comparison_repetitions=4,
        )
    with pytest.raises(ValueError):
        Settings(
            attack_repetitions=(2,),
            attack_default_repetitions=2,
        )
    with pytest.raises(ValueError):
        Settings(processing_jitter_ms=180)
    with pytest.raises(ValueError):
        Settings(expensive_processing_jitter_ms=1200)
    with pytest.raises(ValueError):
        Settings(
            processing_ms=180,
            processing_jitter_ms=60,
            expensive_processing_ms=220,
            expensive_processing_jitter_ms=10,
        )
