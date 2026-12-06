import functools
import sqlite3
from datetime import datetime, timedelta, timezone

import click
import jwt
from flask import Blueprint, current_app, g, jsonify, request
from flask.cli import with_appcontext
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .erros import erro

bp = Blueprint("auth", __name__, url_prefix="/api")

HORAS_VALIDADE_TOKEN = 8


def gerar_token(usuario_id):
    payload = {
        "sub": str(usuario_id),
        "exp": datetime.now(timezone.utc) + timedelta(hours=HORAS_VALIDADE_TOKEN),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def login_obrigatorio(view):
    """Decorator pras rotas que so o barbeiro pode acessar."""

    @functools.wraps(view)
    def wrapper(*args, **kwargs):
        cabecalho = request.headers.get("Authorization", "")
        if not cabecalho.startswith("Bearer "):
            return erro("Faça login para acessar.", 401)

        token = cabecalho.removeprefix("Bearer ")
        try:
            dados = jwt.decode(
                token, current_app.config["SECRET_KEY"], algorithms=["HS256"]
            )
        except jwt.ExpiredSignatureError:
            return erro("Sessão expirada, faça login de novo.", 401)
        except jwt.InvalidTokenError:
            return erro("Token inválido.", 401)

        g.usuario_id = int(dados["sub"])
        return view(*args, **kwargs)

    return wrapper


@bp.post("/login")
def login():
    dados = request.get_json(silent=True) or {}
    usuario = str(dados.get("usuario", ""))
    senha = str(dados.get("senha", ""))

    linha = get_db().execute(
        "SELECT id, senha_hash FROM usuario WHERE usuario = ?", (usuario,)
    ).fetchone()

    # mesma mensagem pros dois casos, pra nao dar dica de qual usuario existe
    if linha is None or not check_password_hash(linha["senha_hash"], senha):
        return erro("Usuário ou senha incorretos.", 401)

    return jsonify({"token": gerar_token(linha["id"])})


@click.command("criar-admin")
@click.argument("usuario")
@click.option("--senha", prompt=True, hide_input=True, confirmation_prompt=True)
@with_appcontext
def criar_admin_command(usuario, senha):
    """Cria o usuario do barbeiro pra entrar na area admin."""
    if len(senha) < 6:
        raise click.BadParameter("a senha precisa ter pelo menos 6 caracteres")

    db = get_db()
    try:
        db.execute(
            "INSERT INTO usuario (usuario, senha_hash) VALUES (?, ?)",
            (usuario, generate_password_hash(senha)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise click.ClickException(f"o usuario '{usuario}' ja existe")

    click.echo(f"Usuario '{usuario}' criado.")
