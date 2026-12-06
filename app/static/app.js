const form = document.querySelector("#form-agendamento");
const campoServico = document.querySelector("#servico");
const campoData = document.querySelector("#data");
const divHorarios = document.querySelector("#horarios");
const mensagem = document.querySelector("#mensagem");

let horaEscolhida = null;

function hojeISO() {
  // toISOString usa UTC, entao ajusta pro fuso local antes
  const agora = new Date();
  agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
  return agora.toISOString().slice(0, 10);
}

function formatarPreco(valor) {
  return valor.toFixed(2).replace(".", ",");
}

function mostrarMensagem(texto, tipo) {
  mensagem.textContent = texto;
  mensagem.className = `mensagem ${tipo}`;
}

function mostrarDica(texto) {
  divHorarios.innerHTML = "";
  const p = document.createElement("p");
  p.className = "dica";
  p.textContent = texto;
  divHorarios.appendChild(p);
}

async function carregarServicos() {
  const resposta = await fetch("/api/servicos");
  const servicos = await resposta.json();

  for (const servico of servicos) {
    const opcao = document.createElement("option");
    opcao.value = servico.id;
    opcao.textContent = `${servico.nome} (${servico.duracao_minutos} min) - R$ ${formatarPreco(servico.preco)}`;
    campoServico.appendChild(opcao);
  }
}

async function carregarHorarios() {
  horaEscolhida = null;

  if (!campoServico.value || !campoData.value) {
    mostrarDica("Escolha o serviço e o dia para ver os horários livres.");
    return;
  }

  const resposta = await fetch(`/api/horarios?data=${campoData.value}&servico_id=${campoServico.value}`);
  const dados = await resposta.json();

  if (!resposta.ok) {
    mostrarDica(dados.erro);
    return;
  }
  if (dados.horarios.length === 0) {
    mostrarDica("Nenhum horário livre nesse dia.");
    return;
  }

  divHorarios.innerHTML = "";
  for (const hora of dados.horarios) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "horario";
    botao.textContent = hora;
    botao.addEventListener("click", () => {
      document.querySelectorAll(".horario").forEach((b) => b.classList.remove("selecionado"));
      botao.classList.add("selecionado");
      horaEscolhida = hora;
    });
    divHorarios.appendChild(botao);
  }
}

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();

  if (!horaEscolhida) {
    mostrarMensagem("Escolha um horário.", "erro");
    return;
  }

  const resposta = await fetch("/api/agendamentos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      nome: document.querySelector("#nome").value,
      telefone: document.querySelector("#telefone").value,
      servico_id: Number(campoServico.value),
      data: campoData.value,
      hora: horaEscolhida,
    }),
  });
  const dados = await resposta.json();

  if (resposta.ok) {
    const [, mes, dia] = dados.data.split("-");
    mostrarMensagem(`Pronto! ${dados.servico} marcado para ${dia}/${mes} às ${dados.hora}.`, "sucesso");
    document.querySelector("#nome").value = "";
    document.querySelector("#telefone").value = "";
  } else {
    mostrarMensagem(dados.erro, "erro");
  }

  // atualiza a lista, o horario escolhido (ou o que deu conflito) some
  carregarHorarios();
});

campoServico.addEventListener("change", carregarHorarios);
campoData.addEventListener("change", carregarHorarios);

campoData.min = hojeISO();
campoData.value = hojeISO();
carregarServicos();
