// Abas Trimestral e Anual: o mesmo componente, com dados diferentes.

import { el, formatar, formatarCv } from "./formato.js";
import { desenharGrafico, eixoComecaEmZero } from "./grafico.js";

export function mostrarDados(alvo, aba, idIndicador, aoEscolher) {
  const indicador = aba.indicadores.find((i) => i.id === idIndicador) ?? aba.indicadores[0];
  if (!alvo.querySelector("#indicador")) {
    alvo.replaceChildren(document.getElementById("modelo-dados").content.cloneNode(true));
  }
  const campo = (nome) => alvo.querySelector(`[data-campo="${nome}"]`);

  const seletor = alvo.querySelector("#indicador");
  seletor.replaceChildren(
    ...aba.indicadores.map((i) => el("option", { value: i.id }, i.nome)));
  seletor.value = indicador.id;
  seletor.onchange = () => aoEscolher(seletor.value);

  campo("nome").textContent = indicador.nome;
  campo("definicao").textContent = indicador.definicao;
  campo("ver-nota").href = `#nota/${indicador.id}`;
  campo("periodo").textContent = maiuscula(indicador.ultimo.rotulo);
  campo("precos").textContent = indicador.precos ? `. ${indicador.precos}.` : "";

  alvo.querySelector(".cartoes").replaceChildren(...cartoes(indicador));

  campo("sub-grafico").textContent =
    `${unidade(indicador)}, ${indicador.periodos[0].curto} a ${indicador.ultimo.curto}.` +
    (eixoComecaEmZero(indicador) ? "" : " O eixo vertical não começa em zero.");
  alvo.querySelector(".legenda").replaceChildren(...legenda(indicador, aba.territorios));
  desenharGrafico(alvo.querySelector("#grafico"), indicador, aba.territorios, aba.cv_alerta);
  campo("notas-grafico").replaceChildren(...notasDoGrafico(indicador));
  preencherSerie(alvo.querySelector("#tabela-serie"), indicador, aba.territorios);

  campo("sub-ranking").textContent =
    `${maiuscula(indicador.ultimo.rotulo)}, do maior para o menor valor`;
  preencherRanking(alvo.querySelector("#tabela-ranking"), indicador);
  campo("notas-ranking").replaceChildren(...notasDoRanking(indicador, aba.cv_alerta));
  campo("csv").href = `dados/${indicador.csv}`;

  const fonte = campo("fonte");
  fonte.textContent = indicador.fonte.descricao;
  if (indicador.fonte.url) fonte.href = indicador.fonte.url;
  else fonte.removeAttribute("href");
  return indicador;
}

const maiuscula = (texto) => texto.charAt(0).toUpperCase() + texto.slice(1);

const unidade = ({ unidade: u }) =>
  ({ "%": "Em porcentagem", "R$": "Em reais por mês", "índice": "Índice de 0 a 1" })[u];

const ordinal = (posicao) => `${posicao}º`;

function marcaDeAlerta(alerta) {
  return alerta ? el("span", { class: "alerta", title: "Estimativa pouco precisa" }, "*") : null;
}

function cartoes(indicador) {
  const [piaui, ...outros] = indicador.cartoes.map((c) =>
    el("article", { class: `cartao${c.sigla === "PI" ? " destaque" : ""}`, "data-sigla": c.sigla },
      el("h3", {}, c.nome),
      el("p", { class: "valor" }, formatar(c.valor, indicador), marcaDeAlerta(c.alerta)),
      el("p", { class: "obs" }, `${formatar(c.antes.valor, indicador)} em ${c.antes.curto}`)));
  const posicao = indicador.posicao_piaui;
  const cartaoPosicao = el("article", { class: "cartao", "data-sigla": "posicao" },
    el("h3", {}, "Posição do Piauí"),
    el("p", { class: "valor" },
      posicao ? ordinal(posicao.posicao) : "sem dado",
      posicao ? el("small", {}, ` de ${posicao.total} UFs`) : null),
    el("p", { class: "obs" },
      posicao?.empate ? "Empatado. 1º é o maior valor" : "1º é o maior valor"));
  return [piaui, cartaoPosicao, ...outros];
}

function legenda(indicador, territorios) {
  const itens = territorios.map((t) =>
    el("li", {}, el("span", { class: `traco traco-${t.sigla}` }), t.nome));
  if (indicador.pandemia) {
    itens.push(el("li", {}, el("span", { class: "faixa" }), "Pandemia"));
  }
  return itens;
}

function notasDoGrafico(indicador) {
  const notas = indicador.lacunas.map((motivo) => el("p", {}, motivo));
  if (indicador.pandemia) {
    notas.push(el("p", {}, `Faixa sombreada: ${indicador.pandemia.rotulo}. `,
      el("a", { href: "#nota/pandemia" }, "O que mudou na coleta"), "."));
  }
  return notas;
}

function preencherSerie(tabela, indicador, territorios) {
  const linhas = indicador.periodos.map((p, n) =>
    el("tr", {}, el("th", { scope: "row" }, p.curto),
      ...territorios.map((t) =>
        el("td", { class: "num" }, formatar(indicador.series[t.sigla].valores[n], indicador)))));
  tabela.replaceChildren(
    el("caption", {}, `${indicador.nome}: série completa`),
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Período"),
      ...territorios.map((t) => el("th", { scope: "col", class: "num" }, t.nome)))),
    el("tbody", {}, ...linhas.reverse()));
}

function preencherRanking(tabela, indicador) {
  // Brasil e Nordeste entram na altura do seu valor, sem posição.
  const linhas = indicador.ranking.map((l) => ({ ...l, referencia: false }));
  for (const referencia of indicador.referencias) {
    if (referencia.valor === null) continue;
    const onde = linhas.findIndex((l) => l.valor < referencia.valor);
    linhas.splice(onde < 0 ? linhas.length : onde, 0, { ...referencia, referencia: true });
  }
  tabela.replaceChildren(
    el("caption", {}, `${indicador.nome}, ${indicador.ultimo.rotulo}: ranking das UFs`),
    el("thead", {}, el("tr", {},
      el("th", { scope: "col" }, "Posição"),
      el("th", { scope: "col" }, "Território"),
      el("th", { scope: "col", class: "num" }, "Valor"),
      el("th", { scope: "col", class: "num" },
        el("abbr", { title: "Coeficiente de variação" }, "CV")))),
    el("tbody", {}, ...linhas.map((l) => linhaDoRanking(l, indicador))));
}

function linhaDoRanking(linha, indicador) {
  const classe = linha.referencia ? "referencia" : linha.sigla === "PI" ? "piaui" : null;
  return el("tr", { class: classe, "data-sigla": linha.sigla },
    el("td", {}, linha.referencia ? "" : ordinal(linha.posicao)),
    el("th", { scope: "row" }, linha.nome),
    el("td", { class: "num" }, formatar(linha.valor, indicador)),
    el("td", { class: "num cv" }, formatarCv(linha.cv), marcaDeAlerta(linha.alerta)));
}

function notasDoRanking(indicador, cvAlerta) {
  const notas = [];
  if (indicador.ranking.some((l) => l.empate)) {
    notas.push("UFs com o mesmo valor publicado dividem a posição.");
  }
  if ([...indicador.ranking, ...indicador.referencias].some((l) => l.alerta)) {
    notas.push(`* CV de ${cvAlerta}% ou mais: estimativa pouco precisa.`);
  }
  return [el("p", {}, [...notas, "Diferenças pequenas entre UFs podem não ser significativas. "].join(" "),
    el("a", { href: "#nota/ranking" }, "Como ler o ranking"), ".")];
}
