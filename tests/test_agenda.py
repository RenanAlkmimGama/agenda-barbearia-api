from datetime import date, datetime

from app.agenda import gerar_grade, horarios_livres, tem_conflito

CONFIG = {
    "HORA_ABERTURA": "09:00",
    "HORA_FECHAMENTO": "19:00",
    "INTERVALO_MINUTOS": 30,
    "DIAS_ABERTOS": [0, 1, 2, 3, 4, 5],
}
SEGUNDA = date(2026, 12, 7)
DOMINGO = date(2026, 12, 13)
ANTES_DE_ABRIR = datetime(2026, 12, 7, 8, 0)


def h(texto):
    return datetime.combine(SEGUNDA, datetime.strptime(texto, "%H:%M").time())


def test_grade_vai_das_9_ate_18h30():
    grade = gerar_grade(SEGUNDA, CONFIG)
    assert len(grade) == 20
    assert grade[0] == h("09:00")
    assert grade[-1] == h("18:30")


def test_domingo_nao_tem_horario():
    assert gerar_grade(DOMINGO, CONFIG) == []


def test_servico_de_uma_hora_comeca_no_maximo_18h():
    livres = horarios_livres(SEGUNDA, 60, [], CONFIG, ANTES_DE_ABRIR)
    assert livres[-1] == h("18:00")


def test_horario_ocupado_sai_da_lista():
    ocupados = [(h("10:00"), h("10:30"))]
    livres = horarios_livres(SEGUNDA, 30, ocupados, CONFIG, ANTES_DE_ABRIR)
    assert h("10:00") not in livres
    assert h("09:30") in livres
    assert h("10:30") in livres


def test_servico_longo_nao_invade_o_proximo_cliente():
    # corte + barba (60 min) as 09:30 terminaria 10:30 e bateria no das 10:00
    ocupados = [(h("10:00"), h("10:30"))]
    livres = horarios_livres(SEGUNDA, 60, ocupados, CONFIG, ANTES_DE_ABRIR)
    assert h("09:30") not in livres
    assert h("09:00") in livres


def test_horarios_que_ja_passaram_nao_aparecem():
    meio_dia = datetime(2026, 12, 7, 12, 0)
    livres = horarios_livres(SEGUNDA, 30, [], CONFIG, meio_dia)
    assert livres[0] == h("12:30")


def test_agora_usa_horario_de_brasilia():
    from zoneinfo import ZoneInfo

    from app.agenda import agora

    momento = agora()
    em_brasilia = datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None)
    assert momento.tzinfo is None
    assert abs((em_brasilia - momento).total_seconds()) < 120


def test_conflito():
    ocupado = [(h("10:00"), h("10:30"))]
    assert tem_conflito(h("10:15"), h("10:45"), ocupado)
    assert tem_conflito(h("09:30"), h("11:00"), ocupado)
    # um termina 10:30 e o outro comeca 10:30: pode
    assert not tem_conflito(h("10:30"), h("11:00"), ocupado)
