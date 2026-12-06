DROP TABLE IF EXISTS agendamento;
DROP TABLE IF EXISTS servico;
DROP TABLE IF EXISTS usuario;

CREATE TABLE usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT UNIQUE NOT NULL,
    senha_hash TEXT NOT NULL
);

-- preco fica em centavos pra nao ter problema de arredondamento com float
CREATE TABLE servico (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    duracao_minutos INTEGER NOT NULL CHECK (duracao_minutos > 0),
    preco_centavos INTEGER NOT NULL CHECK (preco_centavos >= 0),
    ativo INTEGER NOT NULL DEFAULT 1
);

-- inicio e fim ficam como texto 'AAAA-MM-DD HH:MM'
-- nesse formato a ordem alfabetica e a mesma ordem do tempo, entao da pra comparar direto no SQL
CREATE TABLE agendamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_nome TEXT NOT NULL,
    cliente_telefone TEXT NOT NULL,
    servico_id INTEGER NOT NULL REFERENCES servico (id),
    inicio TEXT NOT NULL,
    fim TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmado' CHECK (status IN ('confirmado', 'cancelado')),
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_agendamento_inicio ON agendamento (inicio);

INSERT INTO servico (nome, duracao_minutos, preco_centavos) VALUES
    ('Corte', 30, 3500),
    ('Barba', 30, 2500),
    ('Corte + barba', 60, 5500),
    ('Sobrancelha', 15, 1000);
