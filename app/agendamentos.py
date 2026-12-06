import re
from datetime import datetime, timedelta

from flask import Blueprint, current_app, jsonify, request

from . import agenda
from .auth import login_obrigatorio
from .db import get_db
from .erros import erro
from .servicos import buscar_servico

bp = Blueprint("agendamentos", __name__, url_prefix="/api")

SELECT_AGENDAMENTO = (
    "SELECT a.*, s.nome AS servico_nome FROM agendamento a"
    " JOIN servico s ON s.id = a.servico_id"
)


def ler_data(texto):
    try:
        return datetime.strptime(texto or "", "%Y-%m-%d").date()
    except ValueError:
        return None


def limpar_telefone(texto):
    """Deixa so os numeros. Aceita com ou sem o 55 do Brasil na frente."""
    numeros = re.sub(r"\D", "", texto or "")
    if len(numeros) in (12, 13) and numeros.startswith("55"):
        numeros = numeros[2:]
    if len(numeros) not in (10, 11):
        return None
    return numeros


def horarios_ocupados(dia):
    linhas = get_db().execute(
        "SELECT inicio, fim FROM agendamento"
        " WHERE status = 'confirmado' AND inicio BETWEEN ? AND ?",
        (f"{dia} 00:00", f"{dia} 23:59"),
    ).fetchall()
    return [
        (
            datetime.strptime(linha["inicio"], agenda.FORMATO),
            datetime.strptime(linha["fim"], agenda.FORMATO),
        )
        for linha in linhas
    ]


def buscar_agendamento(agendamento_id):
    return get_db().execute(
        SELECT_AGENDAMENTO + " WHERE a.id = ?", (agendamento_id,)
    ).fetchone()


def agendamento_para_dict(linha):
    inicio = datetime.strptime(linha["inicio"], agenda.FORMATO)
    fim = datetime.strptime(linha["fim"], agenda.FORMATO)
    return {
        "id": linha["id"],
        "cliente": linha["cliente_nome"],
        "telefone": linha["cliente_telefone"],
        "servico": linha["servico_nome"],
        "data": inicio.date().isoformat(),
        "hora": inicio.strftime("%H:%M"),
        "fim": fim.strftime("%H:%M"),
        "status": linha["status"],
    }


@bp.get("/horarios")
def listar_horarios():
    dia = ler_data(request.args.get("data"))
    if dia is None:
        return erro("Informe a data no formato AAAA-MM-DD.")

    servico_id = request.args.get("servico_id", type=int)
    if servico_id is None:
        return erro("Informe o servico_id.")

    servico = buscar_servico(servico_id)
    if servico is None:
        return erro("Serviço não encontrado.", 404)

    livres = agenda.horarios_livres(
        dia, servico["duracao_minutos"], horarios_ocupados(dia), current_app.config
    )
    return jsonify({
        "data": dia.isoformat(),
        "servico_id": servico["id"],
        "horarios": [hora.strftime("%H:%M") for hora in livres],
    })


@bp.post("/agendamentos")
def criar_agendamento():
    dados = request.get_json(silent=True) or {}
    config = current_app.config

    nome = str(dados.get("nome", "")).strip()
    if not 2 <= len(nome) <= 80:
        return erro("Informe o nome (entre 2 e 80 caracteres).")

    telefone = limpar_telefone(str(dados.get("telefone", "")))
    if telefone is None:
        return erro("Telefone inválido. Use DDD + número, ex: 61999998888.")

    try:
        servico_id = int(dados.get("servico_id"))
    except (TypeError, ValueError):
        return erro("Informe o servico_id.")

    servico = buscar_servico(servico_id)
    if servico is None:
        return erro("Serviço não encontrado.", 404)

    try:
        inicio = datetime.strptime(f"{dados.get('data')} {dados.get('hora')}", agenda.FORMATO)
    except ValueError:
        return erro("Data ou hora inválida. Use data AAAA-MM-DD e hora HH:MM.")
    fim = inicio + timedelta(minutes=servico["duracao_minutos"])

    if inicio <= agenda.agora():
        return erro("Não dá para agendar num horário que já passou.")
    if not agenda.abre_no_dia(inicio.date(), config):
        return erro("A barbearia não abre nesse dia.")
    if inicio not in agenda.gerar_grade(inicio.date(), config):
        return erro("Esse horário está fora do expediente.")
    if fim > agenda.horario_fechamento(inicio.date(), config):
        return erro("O serviço terminaria depois do horário de fechamento.")

    db = get_db()
    # BEGIN IMMEDIATE trava a escrita no banco ate o commit.
    # sem isso, duas pessoas agendando ao mesmo tempo poderiam passar
    # pela checagem de conflito antes de qualquer uma salvar
    db.execute("BEGIN IMMEDIATE")
    if agenda.tem_conflito(inicio, fim, horarios_ocupados(inicio.date())):
        db.rollback()
        return erro("Esse horário já está ocupado. Escolha outro.", 409)

    cursor = db.execute(
        "INSERT INTO agendamento (cliente_nome, cliente_telefone, servico_id, inicio, fim)"
        " VALUES (?, ?, ?, ?, ?)",
        (
            nome,
            telefone,
            servico["id"],
            inicio.strftime(agenda.FORMATO),
            fim.strftime(agenda.FORMATO),
        ),
    )
    db.commit()

    return jsonify(agendamento_para_dict(buscar_agendamento(cursor.lastrowid))), 201


@bp.get("/agendamentos")
@login_obrigatorio
def listar_agendamentos():
    texto = request.args.get("data")
    dia = ler_data(texto) if texto else agenda.agora().date()
    if dia is None:
        return erro("Informe a data no formato AAAA-MM-DD.")

    linhas = get_db().execute(
        SELECT_AGENDAMENTO + " WHERE a.inicio BETWEEN ? AND ? ORDER BY a.inicio",
        (f"{dia} 00:00", f"{dia} 23:59"),
    ).fetchall()
    return jsonify([agendamento_para_dict(linha) for linha in linhas])


@bp.patch("/agendamentos/<int:agendamento_id>/cancelar")
@login_obrigatorio
def cancelar_agendamento(agendamento_id):
    linha = buscar_agendamento(agendamento_id)
    if linha is None:
        return erro("Agendamento não encontrado.", 404)
    if linha["status"] == "cancelado":
        return erro("Esse agendamento já foi cancelado.")

    db = get_db()
    db.execute(
        "UPDATE agendamento SET status = 'cancelado' WHERE id = ?", (agendamento_id,)
    )
    db.commit()
    return jsonify(agendamento_para_dict(buscar_agendamento(agendamento_id)))
