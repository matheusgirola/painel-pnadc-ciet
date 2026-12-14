// Aba Nota metodológica, montada a partir de dados/nota.json.

import { el } from "./formato.js";

export function mostrarNota(alvo, nota) {
  const texto = el("article", { class: "texto" },
    el("h2", { id: "nota-inicio" }, "Nota metodológica"),
    el("p", {}, nota.apresentacao),
    ...nota.secoes.flatMap(secao),
    el("h2", { id: "nota-indicadores" }, "Indicadores"),
    ...nota.indicadores.map(ficha),
    el("h2", { id: "nota-parametros" }, "Parâmetros adotados"),
    parametros(nota.parametros),
    el("h2", { id: "nota-referencias" }, "Referências"),
    el("div", { class: "referencias" }, ...nota.referencias.map(referencia)));
  alvo.replaceChildren(el("div", { class: "nota" }, indice(nota), texto));
}

/** Leva à seção ou ao indicador pedido no endereço (#nota/desalento). */
export function rolarPara(id) {
  const titulo = id && document.getElementById(`nota-${id}`);
  if (titulo) titulo.scrollIntoView();
  else window.scrollTo(0, 0);
}

function indice(nota) {
  const lista = (itens) => el("ul", {},
    ...itens.map(([id, nome]) => el("li", {}, el("a", { href: `#nota/${id}` }, nome))));
  return el("nav", { class: "indice", "aria-label": "Índice da nota" },
    el("h2", {}, "Sobre os dados"),
    lista(nota.secoes.map((s) => [s.id, s.titulo])),
    el("h2", {}, "Indicadores"),
    lista(nota.indicadores.map((i) => [i.id, i.nome])),
    el("h2", {}, "Apêndice"),
    lista([["parametros", "Parâmetros adotados"], ["referencias", "Referências"]]));
}

const credito = (citacoes) => (citacoes.length
  ? el("p", { class: "credito" }, `Fonte: ${citacoes.map((c) => c.replace(/^\(|\)$/g, "")).join("; ")}.`)
  : null);

function secao({ id, titulo, paragrafos, citacoes }) {
  return [
    el("h3", { id: `nota-${id}` }, titulo),
    ...paragrafos.map((p) => el("p", {}, p)),
    credito(citacoes),
  ].filter(Boolean);
}

function ficha(i) {
  return el("section", { class: "ficha" },
    el("h3", { id: `nota-${i.id}` }, i.nome),
    el("p", {}, i.definicao),
    el("h4", {}, "Cálculo"),
    el("div", { class: "formula" },
      el("div", { class: "fracao" },
        el("span", {}, i.formula.numerador), el("span", {}, i.formula.denominador)),
      el("span", {}, i.formula.resultado)),
    el("h4", {}, "Leitura"),
    el("p", {}, i.leitura),
    el("h4", {}, "Cuidados"),
    el("ul", {}, ...i.limitacoes.map((l) => el("li", {}, l))),
    el("h4", {}, "Dados"),
    el("ul", {}, ...i.fontes.map(fonte)),
    el("h4", {}, "Variáveis nos microdados"),
    el("ul", {}, ...i.variaveis.map((v) =>
      el("li", {}, el("code", {}, v.codigo), ` ${v.descricao}`))),
    credito(i.citacoes));
}

function fonte(f) {
  const trimestral = f.periodicidade === "trimestral";
  return el("li", {}, trimestral ? "Trimestral: " : "Anual: ",
    f.url ? el("a", { href: f.url }, f.descricao) : f.descricao,
    `, desde ${trimestral ? "o " : ""}${f.inicio}. ${f.lacunas.join(" ")}`);
}

function parametros(linhas) {
  return el("table", { class: "tabela" },
    el("thead", {}, el("tr", {},
      el("th", { scope: "col" }, "Parâmetro"), el("th", { scope: "col" }, "Valor adotado"))),
    el("tbody", {}, ...linhas.map((l) =>
      el("tr", {}, el("th", { scope: "row" }, l.parametro), el("td", {}, l.valor)))));
}

const referencia = (r) => el("p", {}, `${r.abnt} Disponível em: `, el("a", { href: r.url }, r.url), ".");
