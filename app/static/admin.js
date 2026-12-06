const formLogin = document.querySelector("#form-login");
const erroLogin = document.querySelector("#erro-login");
const painel = document.querySelector("#painel");
const campoDia = document.querySelector("#dia");
const lista = document.querySelector("#lista");
const resumo = document.querySelector("#resumo");

let token = sessionStorage.getItem("token");

function hojeISO() {
  const agora = new Date();
  agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
  return agora.toISOString().slice(0, 10);
}

function mostrarPainel() {
  formLogin.hidden = true;
  painel.hidden = false;
  campoDia.value = campoDia.value || hojeISO();
  carregarAgenda();
}

function sair() {
  token = null;
  sessionStorage.removeItem("token");
  painel.hidden = true;
  formLogin.hidden = false;
}

async function chamarApi(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, {
    ...opcoes,
    headers: { Authorization: `Bearer ${token}` },
  });

  if (resposta.status === 401) {
    sair();
    erroLogin.textContent = "Sua sessão expirou. Entre de novo.";
    throw new Error("não autorizado");
  }
  return resposta;
}

// textContent em vez de innerHTML porque o nome vem do que o cliente digitou
// (se usasse innerHTML alguem poderia colocar um <script> no nome)
function celula(texto) {
  const td = document.createElement("td");
  td.textContent = texto;
  return td;
}

function linhaDoAgendamento(agendamento) {
  const linha = document.createElement("tr");
  if (agendamento.status === "cancelado") {
    linha.classList.add("cancelado");
  }

  linha.appendChild(celula(`${agendamento.hora} - ${agendamento.fim}`));

  const tdCliente = celula(agendamento.cliente);
  const linkWhats = document.createElement("a");
  linkWhats.href = `https://wa.me/55${agendamento.telefone}`;
  linkWhats.target = "_blank";
  linkWhats.rel = "noopener";
  linkWhats.textContent = "WhatsApp";
  tdCliente.appendChild(linkWhats);
  linha.appendChild(tdCliente);

  linha.appendChild(celula(agendamento.servico));
  linha.appendChild(celula(agendamento.status));

  const tdAcao = document.createElement("td");
  if (agendamento.status === "confirmado") {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "botao-secundario";
    botao.textContent = "Cancelar";
    botao.addEventListener("click", () => cancelar(agendamento));
    tdAcao.appendChild(botao);
  }
  linha.appendChild(tdAcao);

  return linha;
}

async function carregarAgenda() {
  const resposta = await chamarApi(`/api/agendamentos?data=${campoDia.value}`);
  const agendamentos = await resposta.json();

  const confirmados = agendamentos.filter((a) => a.status === "confirmado").length;
  resumo.textContent = confirmados === 1 ? "1 cliente marcado" : `${confirmados} clientes marcados`;

  lista.innerHTML = "";
  if (agendamentos.length === 0) {
    const linha = document.createElement("tr");
    const td = celula("Nenhum agendamento nesse dia.");
    td.colSpan = 5;
    linha.appendChild(td);
    lista.appendChild(linha);
    return;
  }

  for (const agendamento of agendamentos) {
    lista.appendChild(linhaDoAgendamento(agendamento));
  }
}

async function cancelar(agendamento) {
  if (!confirm(`Cancelar o horário de ${agendamento.cliente} às ${agendamento.hora}?`)) {
    return;
  }
  await chamarApi(`/api/agendamentos/${agendamento.id}/cancelar`, { method: "PATCH" });
  carregarAgenda();
}

formLogin.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  erroLogin.textContent = "";

  const resposta = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      usuario: document.querySelector("#usuario").value,
      senha: document.querySelector("#senha").value,
    }),
  });
  const dados = await resposta.json();

  if (!resposta.ok) {
    erroLogin.textContent = dados.erro;
    return;
  }

  token = dados.token;
  sessionStorage.setItem("token", token);
  mostrarPainel();
});

campoDia.addEventListener("change", carregarAgenda);
document.querySelector("#sair").addEventListener("click", sair);

if (token) {
  mostrarPainel();
}
