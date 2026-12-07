"""Regras de horario da barbearia.

Fica separado das rotas pra dar pra testar sem precisar de banco nem de requisicao.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

FORMATO = "%Y-%m-%d %H:%M"

# a barbearia funciona no horario de Brasilia, mesmo se o servidor estiver em UTC
FUSO = ZoneInfo("America/Sao_Paulo")


def agora():
    # fica numa funcao pra os testes conseguirem "congelar" o relogio.
    # tira o fuso no final porque o resto do codigo trabalha com datetime sem fuso
    return datetime.now(FUSO).replace(tzinfo=None, second=0, microsecond=0)


def para_hora(texto):
    return datetime.strptime(texto, "%H:%M").time()


def abre_no_dia(dia, config):
    return dia.weekday() in config["DIAS_ABERTOS"]


def horario_fechamento(dia, config):
    return datetime.combine(dia, para_hora(config["HORA_FECHAMENTO"]))


def gerar_grade(dia, config):
    """Todos os horarios de inicio do dia (09:00, 09:30, ...), sem olhar a agenda."""
    if not abre_no_dia(dia, config):
        return []

    inicio = datetime.combine(dia, para_hora(config["HORA_ABERTURA"]))
    fechamento = horario_fechamento(dia, config)
    passo = timedelta(minutes=config["INTERVALO_MINUTOS"])

    grade = []
    while inicio < fechamento:
        grade.append(inicio)
        inicio += passo
    return grade


def tem_conflito(inicio, fim, ocupados):
    # dois intervalos se cruzam quando um comeca antes do outro terminar.
    # se um termina 10:30 e o outro comeca 10:30, nao conta como conflito
    return any(inicio < oc_fim and fim > oc_inicio for oc_inicio, oc_fim in ocupados)


def horarios_livres(dia, duracao_minutos, ocupados, config, momento_atual=None):
    momento_atual = momento_atual or agora()
    duracao = timedelta(minutes=duracao_minutos)
    fechamento = horario_fechamento(dia, config)

    livres = []
    for inicio in gerar_grade(dia, config):
        fim = inicio + duracao
        if inicio <= momento_atual or fim > fechamento:
            continue
        if tem_conflito(inicio, fim, ocupados):
            continue
        livres.append(inicio)
    return livres
