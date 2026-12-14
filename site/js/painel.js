// Navegação: o endereço guarda a aba e o indicador (#trimestral/desocupacao, #nota/desalento).

import { mostrarDados } from "./dados.js";
import { el, formatarData } from "./formato.js";
import { encerrarGrafico } from "./grafico.js";
import { mostrarNota, rolarPara } from "./nota.js";

const ABAS = ["trimestral", "anual", "nota"];
const conteudo = document.getElementById("conteudo");
const botoes = [...document.querySelectorAll(".aba")];
const baixados = new Map();

let abaAtual = null;
let indicadorAtual = null;
let pedido = 0;

function baixar(nome) {
  if (!baixados.has(nome)) {
    // "no-cache" revalida com o servidor: depois de uma atualização ninguém vê dado velho.
    const resposta = fetch(`dados/${nome}.json`, { cache: "no-cache" }).then((r) => {
      if (!r.ok) throw new Error(`${nome}.json: resposta ${r.status}`);
      return r.json();
    });
    resposta.catch(() => baixados.delete(nome));
    baixados.set(nome, resposta);
  }
  return baixados.get(nome);
}

function lerEndereco() {
  const [aba, item] = location.hash.slice(1).split("/");
  return ABAS.includes(aba) ? { aba, item } : { aba: "trimestral", item: undefined };
}

async function navegar() {
  const { aba, item } = lerEndereco();
  const este = ++pedido;
  marcarAba(aba);
  try {
    const dados = await baixar(aba);
    await document.fonts.ready; // o gráfico mede os rótulos com a fonte certa
    if (este !== pedido) return; // o leitor já foi para outro lugar
    if (aba === "nota") abrirNota(dados, item);
    else abrirDados(aba, dados, item);
    abaAtual = aba;
  } catch (erro) {
    if (este !== pedido) return;
    console.error(erro);
    encerrarGrafico();
    abaAtual = null;
    conteudo.replaceChildren(el("p", { class: "aviso", role: "alert" },
      "Não foi possível carregar os dados. Verifique a conexão e recarregue a página."));
  }
}

function abrirNota(dados, item) {
  if (abaAtual !== "nota") {
    encerrarGrafico();
    mostrarNota(conteudo, dados);
  }
  rolarPara(item);
}

function abrirDados(aba, dados, item) {
  const ir = (id) => { location.hash = `${aba}/${id}`; };
  const mostrado = mostrarDados(conteudo, dados, item ?? indicadorAtual, ir);
  indicadorAtual = mostrado.id;
  document.getElementById("atualizacao").textContent =
    `Última atualização dos dados: ${formatarData(dados.atualizado_em)}.`;
  if (abaAtual === "nota") window.scrollTo(0, 0);
}

function marcarAba(aba) {
  for (const botao of botoes) {
    const ativa = botao.dataset.aba === aba;
    botao.setAttribute("aria-selected", String(ativa));
    botao.tabIndex = ativa ? 0 : -1;
    if (ativa) conteudo.setAttribute("aria-labelledby", botao.id);
  }
}

function irParaAba(aba) {
  location.hash = aba !== "nota" && indicadorAtual ? `${aba}/${indicadorAtual}` : aba;
}

botoes.forEach((botao, n) => {
  botao.addEventListener("click", () => irParaAba(botao.dataset.aba));
  botao.addEventListener("keydown", (evento) => {
    const passo = { ArrowRight: 1, ArrowLeft: -1 }[evento.key];
    if (!passo) return;
    evento.preventDefault();
    const proximo = botoes[(n + passo + botoes.length) % botoes.length];
    proximo.focus();
    irParaAba(proximo.dataset.aba);
  });
});

document.querySelector(".pular").addEventListener("click", (evento) => {
  evento.preventDefault();
  conteudo.focus();
});

window.addEventListener("hashchange", navegar);
navegar();
