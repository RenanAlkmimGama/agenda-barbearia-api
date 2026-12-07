# Agenda Barbearia API

[![testes](https://github.com/RenanAlkmimGama/agenda-barbearia-api/actions/workflows/testes.yml/badge.svg)](https://github.com/RenanAlkmimGama/agenda-barbearia-api/actions/workflows/testes.yml)

API de agendamento para barbearia, feita em Python com Flask e SQLite.

Comecei esse projeto porque estou montando um bot de WhatsApp para barbearias (com n8n e Z-API) e precisava de um backend para guardar os serviços e os horários. A ideia é que o bot e a página de agendamento usem a mesma API, então o barbeiro vê tudo numa agenda só.

| Agendamento do cliente | Área do barbeiro |
| --- | --- |
| ![Tela de agendamento](docs/agendamento.png) | ![Área do barbeiro](docs/admin.png) |

## O que ela faz

- Lista os serviços com duração e preço
- Calcula os horários livres do dia, levando em conta a duração do serviço (um corte + barba de 1h não pode começar 30 min antes de outro cliente)
- Cria agendamentos validando dia de funcionamento, expediente, horários que já passaram e conflito com outro cliente
- Área do barbeiro com login (JWT) para ver a agenda do dia e cancelar horários
- Cadastro, edição e remoção de serviços (só com login)
- Página simples em HTML/CSS/JavaScript para o cliente agendar pelo celular

## Tecnologias

- Python 3 e Flask
- SQLite (com SQL puro, sem ORM)
- PyJWT para o login
- pytest para os testes
- GitHub Actions rodando os testes a cada push
- HTML, CSS e JavaScript sem framework no front

## Como rodar

Precisa do Python 3.10 ou mais novo.

```bash
# criar e ativar o ambiente virtual
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Linux/Mac

pip install -r requirements.txt

# criar o banco (ja vem com 4 servicos cadastrados)
flask --app app init-db

# criar o usuario do barbeiro (vai pedir a senha)
flask --app app criar-admin barbeiro

flask --app app run --debug
```

Depois é só abrir:

- http://127.0.0.1:5000 para agendar como cliente
- http://127.0.0.1:5000/admin para a área do barbeiro

Para não ter que logar de novo toda vez que o servidor reinicia, copie o `.env.example` para `.env` e coloque uma `SECRET_KEY`.

## Testes

```bash
pytest
```

Os testes usam um banco temporário e um horário fixo (segunda-feira, 08:00), então não dependem do dia em que rodam.

## Endpoints

| Método | Rota | Login | O que faz |
| --- | --- | --- | --- |
| GET | `/api/servicos` | não | Lista os serviços ativos |
| POST | `/api/servicos` | sim | Cria um serviço |
| PATCH | `/api/servicos/<id>` | sim | Altera nome, duração ou preço |
| DELETE | `/api/servicos/<id>` | sim | Desativa o serviço |
| GET | `/api/horarios?data=AAAA-MM-DD&servico_id=1` | não | Horários livres do dia para o serviço |
| POST | `/api/agendamentos` | não | Cria um agendamento |
| GET | `/api/agendamentos?data=AAAA-MM-DD` | sim | Agenda do dia |
| PATCH | `/api/agendamentos/<id>/cancelar` | sim | Cancela um agendamento |
| POST | `/api/login` | não | Devolve o token JWT |

Nas rotas com login, mande o token no cabeçalho `Authorization: Bearer <token>`.

### Exemplo

```bash
curl -X POST http://127.0.0.1:5000/api/agendamentos \
  -H "Content-Type: application/json" \
  -d '{"nome": "João Silva", "telefone": "61999998888", "servico_id": 1, "data": "2026-12-07", "hora": "10:00"}'
```

```json
{
  "id": 1,
  "cliente": "João Silva",
  "telefone": "61999998888",
  "servico": "Corte",
  "data": "2026-12-07",
  "hora": "10:00",
  "fim": "10:30",
  "status": "confirmado"
}
```

Se o horário já estiver ocupado a API devolve `409`, e para dados inválidos devolve `400` com a mensagem no campo `erro`.

## Algumas decisões

- **Preço em centavos** no banco, para não ter erro de arredondamento com float.
- **Serviço removido só fica inativo**, para não quebrar o histórico dos agendamentos antigos.
- **Conflito de horário dentro de uma transação** (`BEGIN IMMEDIATE`): assim dois clientes agendando ao mesmo tempo não conseguem pegar o mesmo horário.
- **Regras de horário separadas das rotas** (`app/agenda.py`), o que deixou mais fácil testar sem banco.
- No painel do barbeiro o nome do cliente é colocado com `textContent` e não `innerHTML`, para evitar XSS, já que é um texto que qualquer pessoa digita.

## Configuração

O horário de funcionamento fica em `app/__init__.py`:

```python
HORA_ABERTURA="09:00",
HORA_FECHAMENTO="19:00",
INTERVALO_MINUTOS=30,
DIAS_ABERTOS=[0, 1, 2, 3, 4, 5],  # segunda a sabado
```

## Próximos passos

- [ ] Ligar no bot do WhatsApp pelo n8n (o bot chama `/api/horarios` e `/api/agendamentos`)
- [ ] Mandar lembrete pelo WhatsApp um dia antes do horário
- [ ] Suporte a mais de um barbeiro
- [ ] Fazer o deploy

## Licença

MIT
