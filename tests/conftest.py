from datetime import datetime

import pytest
from werkzeug.security import generate_password_hash

from app import agenda, create_app
from app.db import get_db, init_db

# segunda-feira, 07/12/2026 as 08:00 (antes da barbearia abrir).
# os testes usam esse horario fixo pra nao dependerem do dia em que rodam
AGORA_FIXO = datetime(2026, 12, 7, 8, 0)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(agenda, "agora", lambda: AGORA_FIXO)

    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "teste.sqlite"),
        "SECRET_KEY": "chave-usada-so-nos-testes-0123456789",
    })

    with app.app_context():
        init_db()
        db = get_db()
        db.execute(
            "INSERT INTO usuario (usuario, senha_hash) VALUES (?, ?)",
            ("barbeiro", generate_password_hash("senha123")),
        )
        db.commit()

    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth(client):
    resposta = client.post("/api/login", json={"usuario": "barbeiro", "senha": "senha123"})
    token = resposta.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
