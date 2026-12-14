import { el, formatar, formatarCv } from "./formato.js";

const css = (nome) => getComputedStyle(document.documentElement).getPropertyValue(nome).trim();

// Traços diferentes além da cor: o verde tem pouco contraste no branco.
const TRACOS = {
  PI: { cor: "--azul-royal", largura: 3.5, tipo: "solid", z: 5 },
  NE: { cor: "--verde-lima", largura: 2.5, tipo: [7, 4], z: 4 },
  BR: { cor: "--faint", largura: 2, tipo: "solid", z: 3 },
};

const MARGEM_ESQUERDA = 62;
const ALTURA_DO_ROTULO = 18;

let grafico = null;
let redesenhar = null;
const observador = new ResizeObserver(() => redesenhar?.());

export function encerrarGrafico() {
  observador.disconnect();
  grafico?.dispose();
  grafico = null;
  redesenhar = null;
}

export function desenharGrafico(alvo, indicador, territorios, cvAlerta) {
  encerrarGrafico();
  grafico = window.echarts.init(alvo, null, { renderer: "svg" });
  redesenhar = () => {
    grafico.resize();
    grafico.setOption(opcoes(indicador, territorios, cvAlerta, alvo.clientWidth));
    grafico.setOption({ series: separarRotulos(indicador, territorios) });
  };
  redesenhar();
  alvo.setAttribute("aria-label", descrever(indicador, territorios));
  observador.observe(alvo);
}

/** Afasta os rótulos da ponta das linhas quando os últimos valores quase coincidem. */
function separarRotulos(indicador, territorios) {
  const rotulos = territorios.map(({ sigla }) => {
    const valor = indicador.series[sigla].valores.at(-1);
    return { sigla, y: valor === null ? null : grafico.convertToPixel({ yAxisIndex: 0 }, valor) };
  }).filter((r) => r.y !== null).sort((a, b) => a.y - b.y);
  const posicoes = rotulos.map((r) => r.y);
  // Cada passada empurra vizinhos sobrepostos em partes iguais, para cima e para baixo.
  for (let passada = 0; passada < 20; passada += 1) {
    for (let n = 1; n < posicoes.length; n += 1) {
      const falta = ALTURA_DO_ROTULO - (posicoes[n] - posicoes[n - 1]);
      if (falta > 0) {
        posicoes[n - 1] -= falta / 2;
        posicoes[n] += falta / 2;
      }
    }
  }
  return rotulos.map((r, n) => ({ id: r.sigla, endLabel: { offset: [0, posicoes[n] - r.y] } }));
}

/** O eixo parte do zero sempre que isso não achata as linhas. O subtítulo avisa quando não parte. */
export function eixoComecaEmZero(indicador) {
  const valores = Object.values(indicador.series).flatMap((s) => s.valores).filter((v) => v !== null);
  return Math.min(...valores) <= 0.35 * Math.max(...valores);
}

function opcoes(indicador, territorios, cvAlerta, largura) {
  const estreito = largura < 560;
  const margemDireita = estreito ? 84 : 134;
  const fonte = { fontFamily: "Inter, system-ui, sans-serif", fontSize: 12.5 };
  const trimestral = indicador.periodos[0].curto.includes("T");
  const anos = trimestral ? indicador.periodos.length / 4 : indicador.periodos.length;
  const passo = Math.ceil((44 * anos) / (largura - MARGEM_ESQUERDA - margemDireita));
  const calma = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  return {
    animation: !calma,
    animationDuration: 500,
    textStyle: fonte,
    grid: { left: 6, right: margemDireita, top: 26, bottom: 4, containLabel: true },
    xAxis: {
      type: "category",
      boundaryGap: false,
      data: indicador.periodos.map((p) => p.curto),
      axisLine: { lineStyle: { color: css("--faint") } },
      axisTick: { show: false },
      axisLabel: {
        ...fonte,
        color: css("--muted"),
        interval: (_, rotulo) => mostrarAno(rotulo, trimestral, passo, indicador),
        formatter: (rotulo) => (trimestral ? rotulo.slice(2) : rotulo),
      },
    },
    yAxis: {
      type: "value",
      scale: true,
      min: eixoComecaEmZero(indicador) ? 0 : undefined,
      splitNumber: 5,
      splitLine: { lineStyle: { color: css("--line-soft") } },
      axisLabel: {
        ...fonte,
        color: css("--muted"),
        formatter: (valor) => eixo(valor, indicador),
      },
    },
    tooltip: {
      trigger: "axis",
      confine: true,
      borderColor: css("--line"),
      padding: [10, 12],
      axisPointer: { type: "line", lineStyle: { color: css("--muted"), width: 1, type: "solid" } },
      formatter: ([ponto]) => balao(indicador, territorios, ponto.dataIndex, cvAlerta),
    },
    series: territorios.map((t, n) => serie(t, n, indicador, fonte, estreito)),
  };
}

/** Um rótulo por ano, pulando anos se faltar espaço. O último ano sempre aparece. */
function mostrarAno(rotulo, trimestral, passo, { periodos }) {
  if (trimestral && !rotulo.startsWith("1T")) return false;
  const ano = (texto) => Number(texto.slice(-4));
  return (ano(periodos.at(-1).curto) - ano(rotulo)) % passo === 0;
}

function eixo(valor, indicador) {
  if (indicador.unidade === "índice") return formatar(valor, { unidade: "", casas: 2 });
  return formatar(valor, { unidade: indicador.unidade, casas: Number.isInteger(valor) ? 0 : 1 });
}

function serie(territorio, ordem, indicador, fonte, estreito) {
  const traco = TRACOS[territorio.sigla];
  const cor = css(traco.cor);
  return {
    id: territorio.sigla,
    name: territorio.nome,
    type: "line",
    z: traco.z,
    data: indicador.series[territorio.sigla].valores,
    connectNulls: false, // a lacuna da fonte continua visível
    showSymbol: false,
    symbol: "circle",
    symbolSize: 9,
    itemStyle: { color: cor, borderColor: "#fff", borderWidth: 2 },
    lineStyle: { color: cor, width: traco.largura, type: traco.tipo, cap: "butt", join: "round" },
    emphasis: { disabled: false, lineStyle: { width: traco.largura } },
    endLabel: {
      show: true,
      ...fonte,
      color: css("--ink"),
      fontWeight: territorio.sigla === "PI" ? 700 : 500,
      distance: 8,
      formatter: ({ value }) =>
        `${estreito ? territorio.sigla : territorio.nome} ${formatar(value, indicador)}`,
    },
    markArea: ordem === 0 ? faixaDaPandemia(indicador, fonte) : undefined,
  };
}

function faixaDaPandemia({ pandemia, periodos }, fonte) {
  if (!pandemia) return undefined;
  return {
    silent: true,
    itemStyle: { color: css("--line"), opacity: 0.6 },
    label: { ...fonte, position: "top", distance: 6, color: css("--muted") },
    data: [[
      { name: "Pandemia", xAxis: periodos[pandemia.inicio].curto },
      { xAxis: periodos[pandemia.fim].curto },
    ]],
  };
}

function balao(indicador, territorios, posicao, cvAlerta) {
  const linhas = territorios.map(({ sigla, nome }) => {
    const { valores, cvs } = indicador.series[sigla];
    const cv = cvs[posicao];
    const impreciso = cv !== null && cv >= cvAlerta ? ` (CV ${formatarCv(cv)})` : "";
    return el("div", {},
      el("span", { class: `traco traco-${sigla}` }),
      nome,
      el("b", {}, formatar(valores[posicao], indicador) + impreciso));
  });
  return el("div", { class: "balao" },
    el("strong", {}, indicador.periodos[posicao].rotulo), ...linhas);
}

/** Texto para leitores de tela: início e fim de cada linha. */
function descrever(indicador, territorios) {
  const trechos = territorios.map(({ sigla, nome }) => {
    const { valores } = indicador.series[sigla];
    return `${nome}, de ${formatar(valores[0], indicador)} a ${formatar(valores.at(-1), indicador)}`;
  });
  const { periodos } = indicador;
  return `Gráfico de linhas. ${indicador.nome}, do ${periodos[0].rotulo} ao ` +
    `${periodos.at(-1).rotulo}: ${trechos.join("; ")}.`;
}
