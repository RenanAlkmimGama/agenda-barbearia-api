from flask import jsonify


def erro(mensagem, status=400):
    return jsonify({"erro": mensagem}), status
