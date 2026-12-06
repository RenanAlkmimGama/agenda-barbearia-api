from datetime import datetime, timedelta, timezone

import jwt


def test_login_certo(client):
    resposta = client.post("/api/login", json={"usuario": "barbeiro", "senha": "senha123"})
    assert resposta.status_code == 200
    assert "token" in resposta.get_json()


def test_senha_errada(client):
    resposta = client.post("/api/login", json={"usuario": "barbeiro", "senha": "errada"})
    assert resposta.status_code == 401


def test_usuario_que_nao_existe(client):
    resposta = client.post("/api/login", json={"usuario": "ninguem", "senha": "senha123"})
    assert resposta.status_code == 401


def test_rota_protegida_sem_token(client):
    assert client.get("/api/agendamentos").status_code == 401


def test_token_invalido(client):
    resposta = client.get("/api/agendamentos", headers={"Authorization": "Bearer abc.def.ghi"})
    assert resposta.status_code == 401


def test_token_expirado(app, client):
    vencido = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = jwt.encode({"sub": "1", "exp": vencido}, app.config["SECRET_KEY"], algorithm="HS256")

    resposta = client.get("/api/agendamentos", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 401
    assert "expirada" in resposta.get_json()["erro"]


def test_comando_criar_admin(app):
    resultado = app.test_cli_runner().invoke(args=["criar-admin", "dono", "--senha", "outrasenha"])
    assert "criado" in resultado.output


def test_comando_criar_admin_repetido(app):
    resultado = app.test_cli_runner().invoke(args=["criar-admin", "barbeiro", "--senha", "outrasenha"])
    assert resultado.exit_code != 0
    assert "ja existe" in resultado.output
