// Números em português e criação de elementos. Nenhum texto entra como HTML.

const numeros = new Map();

function numero(valor, casas) {
  if (!numeros.has(casas)) {
    numeros.set(casas, new Intl.NumberFormat("pt-BR", {
      minimumFractionDigits: casas, maximumFractionDigits: casas, useGrouping: "always",
    }));
  }
  return numeros.get(casas).format(valor);
}

export function formatar(valor, { unidade, casas }) {
  if (valor === null || valor === undefined) return "sem dado";
  const texto = numero(valor, casas);
  if (unidade === "%") return `${texto}%`;
  return unidade === "R$" ? `R$ ${texto}` : texto;
}

export const formatarCv = (cv) => (cv === null ? "não informado" : `${numero(cv, 1)}%`);

export const formatarData = (iso) => iso.split("-").reverse().join("/");

/** Cria um elemento: `el("a", { href: "#" }, "texto", outroElemento)`. */
export function el(nome, atributos = {}, ...filhos) {
  const no = document.createElement(nome);
  for (const [chave, valor] of Object.entries(atributos)) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (chave === "class") no.className = valor;
    else no.setAttribute(chave, valor === true ? "" : valor);
  }
  no.append(...filhos.filter((f) => f !== null && f !== undefined));
  return no;
}
