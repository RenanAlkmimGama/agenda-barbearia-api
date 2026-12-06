from flask import Blueprint, jsonify, request

from .auth import login_obrigatorio
from .db import get_db
from .erros import erro

bp = Blueprint("servicos", __name__, url_prefix="/api/servicos")


def servico_para_dict(linha):
    return {
        "id": linha["id"],
        "nome": linha["nome"],
        "duracao_minutos": linha["duracao_minutos"],
        "preco": linha["preco_centavos"] / 100,
    }


def buscar_servico(servico_id):
    return get_db().execute(
        "SELECT * FROM servico WHERE id = ? AND ativo = 1", (servico_id,)
    ).fetchone()


def eh_numero(valor):
    # bool e subclasse de int em python, entao True passaria como 1
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def validar_servico(dados, parcial=False):
    """Devolve (campos, mensagem_de_erro).

    No PATCH (parcial=True) so valida o que foi enviado.
    """
    campos = {}

    if "nome" in dados or not parcial:
        nome = str(dados.get("nome", "")).strip()
        if not 2 <= len(nome) <= 60:
            return None, "O nome do serviço precisa ter entre 2 e 60 caracteres."
        campos["nome"] = nome

    if "duracao_minutos" in dados or not parcial:
        duracao = dados.get("duracao_minutos")
        if not isinstance(duracao, int) or isinstance(duracao, bool) or not 5 <= duracao <= 240:
            return None, "A duração precisa ser um número inteiro entre 5 e 240 minutos."
        campos["duracao_minutos"] = duracao

    if "preco" in dados or not parcial:
        preco = dados.get("preco")
        if not eh_numero(preco) or preco < 0:
            return None, "O preço precisa ser um número maior ou igual a zero."
        campos["preco_centavos"] = round(preco * 100)

    if not campos:
        return None, "Nenhum campo para atualizar."

    return campos, None


@bp.get("")
def listar():
    linhas = get_db().execute(
        "SELECT * FROM servico WHERE ativo = 1 ORDER BY id"
    ).fetchall()
    return jsonify([servico_para_dict(linha) for linha in linhas])


@bp.post("")
@login_obrigatorio
def criar():
    campos, mensagem = validar_servico(request.get_json(silent=True) or {})
    if mensagem:
        return erro(mensagem)

    db = get_db()
    cursor = db.execute(
        "INSERT INTO servico (nome, duracao_minutos, preco_centavos) VALUES (?, ?, ?)",
        (campos["nome"], campos["duracao_minutos"], campos["preco_centavos"]),
    )
    db.commit()
    return jsonify(servico_para_dict(buscar_servico(cursor.lastrowid))), 201


@bp.patch("/<int:servico_id>")
@login_obrigatorio
def atualizar(servico_id):
    if buscar_servico(servico_id) is None:
        return erro("Serviço não encontrado.", 404)

    campos, mensagem = validar_servico(request.get_json(silent=True) or {}, parcial=True)
    if mensagem:
        return erro(mensagem)

    # os nomes das colunas vem da validacao (nunca do que o usuario mandou),
    # por isso da pra montar o SET assim sem risco de SQL injection
    sets = ", ".join(f"{coluna} = ?" for coluna in campos)
    db = get_db()
    db.execute(f"UPDATE servico SET {sets} WHERE id = ?", (*campos.values(), servico_id))
    db.commit()
    return jsonify(servico_para_dict(buscar_servico(servico_id)))


@bp.delete("/<int:servico_id>")
@login_obrigatorio
def remover(servico_id):
    if buscar_servico(servico_id) is None:
        return erro("Serviço não encontrado.", 404)

    # nao apaga de verdade pra nao quebrar os agendamentos antigos desse servico
    db = get_db()
    db.execute("UPDATE servico SET ativo = 0 WHERE id = ?", (servico_id,))
    db.commit()
    return "", 204
