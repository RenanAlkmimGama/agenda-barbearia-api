import os
import secrets

from flask import Flask, jsonify


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)

    app.config.from_mapping(
        # sem SECRET_KEY no .env gera uma chave aleatoria
        # (funciona, mas todo mundo tem que logar de novo quando o servidor reinicia)
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.path.join(app.instance_path, "agenda.sqlite"),
        # horario de funcionamento da barbearia
        HORA_ABERTURA="09:00",
        HORA_FECHAMENTO="19:00",
        INTERVALO_MINUTOS=30,
        DIAS_ABERTOS=[0, 1, 2, 3, 4, 5],  # segunda a sabado (0 = segunda)
    )

    if config:
        app.config.update(config)

    if not os.environ.get("SECRET_KEY") and not (config or {}).get("SECRET_KEY") and not app.debug:
        # em producao isso derruba o login a cada reinicio e quebra com mais de um processo
        app.logger.warning("SECRET_KEY nao definida: usando uma chave aleatoria. Defina no .env antes do deploy.")

    os.makedirs(app.instance_path, exist_ok=True)

    # deixa os acentos legiveis e mantem a ordem dos campos no JSON
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    from . import agendamentos, auth, db, servicos
    from .erros import erro

    db.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(servicos.bp)
    app.register_blueprint(agendamentos.bp)
    app.cli.add_command(auth.criar_admin_command)

    @app.get("/")
    def pagina_agendamento():
        return app.send_static_file("index.html")

    @app.get("/admin")
    def pagina_admin():
        return app.send_static_file("admin.html")

    @app.get("/api/status")
    def status():
        return jsonify({"status": "ok"})

    @app.errorhandler(404)
    def nao_encontrado(e):
        return erro("Não encontrado.", 404)

    @app.errorhandler(405)
    def metodo_nao_permitido(e):
        return erro("Método não permitido.", 405)

    return app
