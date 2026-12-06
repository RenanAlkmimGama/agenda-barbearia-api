import pytest

# o "agora" dos testes e segunda 07/12/2026 as 08:00 (ver conftest.py)
AGENDAMENTO = {
    "nome": "João Silva",
    "telefone": "(61) 99999-8888",
    "servico_id": 1,  # corte, 30 min
    "data": "2026-12-07",
    "hora": "10:00",
}


def agendar(client, **mudancas):
    return client.post("/api/agendamentos", json={**AGENDAMENTO, **mudancas})


def test_agendamento_valido(client):
    resposta = agendar(client)
    assert resposta.status_code == 201

    dados = resposta.get_json()
    assert dados["hora"] == "10:00"
    assert dados["fim"] == "10:30"
    assert dados["telefone"] == "61999998888"
    assert dados["status"] == "confirmado"


def test_horario_agendado_sai_dos_livres(client):
    agendar(client)
    resposta = client.get("/api/horarios?data=2026-12-07&servico_id=1")
    assert "10:00" not in resposta.get_json()["horarios"]


def test_nao_deixa_marcar_horario_ocupado(client):
    agendar(client)
    assert agendar(client, nome="Pedro").status_code == 409


def test_servico_longo_respeita_o_proximo_cliente(client):
    agendar(client)  # 10:00 as 10:30
    resposta = agendar(client, servico_id=3, hora="09:30")  # corte + barba, 60 min
    assert resposta.status_code == 409


@pytest.mark.parametrize("data, hora", [
    ("2026-12-06", "10:00"),  # ontem
    ("2026-12-07", "07:30"),  # hoje, mas ja passou
])
def test_nao_deixa_marcar_no_passado(client, data, hora):
    assert agendar(client, data=data, hora=hora).status_code == 400


def test_domingo_fechado(client):
    resposta = agendar(client, data="2026-12-13")
    assert resposta.status_code == 400
    assert "não abre" in resposta.get_json()["erro"]


@pytest.mark.parametrize("hora", ["08:30", "19:00", "10:15"])
def test_fora_do_expediente(client, hora):
    assert agendar(client, hora=hora).status_code == 400


def test_servico_que_terminaria_depois_de_fechar(client):
    assert agendar(client, servico_id=3, hora="18:30").status_code == 400


@pytest.mark.parametrize("telefone", ["123", "abc", "", "6199999888877"])
def test_telefone_invalido(client, telefone):
    assert agendar(client, telefone=telefone).status_code == 400


def test_telefone_com_55_na_frente(client):
    resposta = agendar(client, telefone="+55 61 99999-8888")
    assert resposta.get_json()["telefone"] == "61999998888"


@pytest.mark.parametrize("data, hora", [("07/12/2026", "10:00"), ("2026-12-07", "10h")])
def test_formato_de_data_errado(client, data, hora):
    assert agendar(client, data=data, hora=hora).status_code == 400


def test_servico_que_nao_existe(client):
    assert agendar(client, servico_id=999).status_code == 404


def test_horarios_sem_data(client):
    assert client.get("/api/horarios?servico_id=1").status_code == 400


def test_agenda_do_dia_precisa_de_login(client):
    assert client.get("/api/agendamentos?data=2026-12-07").status_code == 401


def test_agenda_do_dia_em_ordem(client, auth):
    agendar(client, hora="11:00")
    agendar(client, hora="09:00", nome="Pedro")

    resposta = client.get("/api/agendamentos?data=2026-12-07", headers=auth)
    assert [a["hora"] for a in resposta.get_json()] == ["09:00", "11:00"]


def test_cancelar_libera_o_horario(client, auth):
    agendamento_id = agendar(client).get_json()["id"]

    resposta = client.patch(f"/api/agendamentos/{agendamento_id}/cancelar", headers=auth)
    assert resposta.get_json()["status"] == "cancelado"
    assert agendar(client, nome="Pedro").status_code == 201


def test_nao_cancela_duas_vezes(client, auth):
    agendamento_id = agendar(client).get_json()["id"]
    client.patch(f"/api/agendamentos/{agendamento_id}/cancelar", headers=auth)

    resposta = client.patch(f"/api/agendamentos/{agendamento_id}/cancelar", headers=auth)
    assert resposta.status_code == 400
