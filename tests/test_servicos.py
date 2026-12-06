LUZES = {"nome": "Luzes", "duracao_minutos": 90, "preco": 120.5}


def test_lista_servicos_padrao(client):
    resposta = client.get("/api/servicos")
    assert resposta.status_code == 200
    nomes = [s["nome"] for s in resposta.get_json()]
    assert nomes == ["Corte", "Barba", "Corte + barba", "Sobrancelha"]


def test_criar_servico_precisa_de_login(client):
    assert client.post("/api/servicos", json=LUZES).status_code == 401


def test_criar_servico(client, auth):
    resposta = client.post("/api/servicos", json=LUZES, headers=auth)
    assert resposta.status_code == 201
    assert resposta.get_json()["preco"] == 120.5


def test_duracao_invalida(client, auth):
    for duracao in [0, 300, "30", True]:
        resposta = client.post("/api/servicos", json={**LUZES, "duracao_minutos": duracao}, headers=auth)
        assert resposta.status_code == 400


def test_preco_negativo(client, auth):
    resposta = client.post("/api/servicos", json={**LUZES, "preco": -1}, headers=auth)
    assert resposta.status_code == 400


def test_atualizar_so_o_preco(client, auth):
    resposta = client.patch("/api/servicos/1", json={"preco": 40}, headers=auth)
    assert resposta.status_code == 200
    servico = resposta.get_json()
    assert servico["preco"] == 40
    assert servico["nome"] == "Corte"


def test_atualizar_servico_que_nao_existe(client, auth):
    assert client.patch("/api/servicos/999", json={"preco": 40}, headers=auth).status_code == 404


def test_remover_tira_da_lista(client, auth):
    assert client.delete("/api/servicos/1", headers=auth).status_code == 204
    ids = [s["id"] for s in client.get("/api/servicos").get_json()]
    assert 1 not in ids
