"""O site num navegador de verdade.

Local, com o Edge já instalado: ``uv run pytest -m e2e --browser-channel msedge``.
"""

import json
import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise

import pytest
from playwright.sync_api import expect

from painel_pnadc.atualizacao import Pastas
from painel_pnadc.publicar import construir

pytestmark = pytest.mark.e2e


class Silencioso(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="session")
def pasta_site(tmp_path_factory, request):
    raiz = request.config.rootpath
    destino = tmp_path_factory.mktemp("site") / "_site"
    construir(raiz / "site", Pastas(raiz / "dados"), destino)
    return destino


@pytest.fixture(scope="session")
def endereco(pasta_site):
    pedidos = partial(Silencioso, directory=str(pasta_site))
    with ThreadingHTTPServer(("127.0.0.1", 0), pedidos) as servidor:
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{servidor.server_port}/"
        servidor.shutdown()


@pytest.fixture
def painel(page, endereco):
    """Abre páginas e, no fim, exige console limpo e nenhum pedido a outro site."""
    problemas = []
    page.on("console", lambda m: problemas.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: problemas.append(str(e)))
    page.on(
        "request",
        lambda r: None if r.url.startswith(("data:", endereco)) else problemas.append(r.url),
    )

    def abrir(caminho=""):
        page.goto("about:blank")
        page.goto(endereco + caminho)
        return page

    yield abrir
    assert problemas == []


def numeros(pagina):
    textos = pagina.locator("#tabela-ranking tbody tr:not(.referencia) td:nth-child(3)")
    return [float(re.sub(r"[^\d,]", "", t).replace(",", ".")) for t in textos.all_inner_texts()]


def test_abre_na_trimestral_com_27_ufs_em_ordem(painel):
    pagina = painel()
    expect(pagina.get_by_role("tab", name="Trimestral")).to_have_attribute("aria-selected", "true")
    expect(pagina.locator("#tabela-ranking tbody tr")).to_have_count(29)  # 27 UFs, BR e NE
    valores = numeros(pagina)
    assert len(valores) == 27
    assert valores == sorted(valores, reverse=True)
    expect(pagina.locator("#tabela-ranking tr.piaui")).to_contain_text("Piauí")
    expect(pagina.locator("#grafico svg")).to_be_visible()


@pytest.mark.parametrize("aba", ["trimestral", "anual"])
def test_todos_os_indicadores_desenham(painel, pasta_site, aba):
    dados = json.loads((pasta_site / "dados" / f"{aba}.json").read_text(encoding="utf-8"))
    pagina = painel(f"#{aba}")
    for indicador in dados["indicadores"]:
        pagina.get_by_label("Indicador").select_option(indicador["id"])
        expect(pagina.locator("#grafico")).to_have_attribute(
            "aria-label", re.compile(re.escape(indicador["nome"]))
        )
        valores = numeros(pagina)
        assert valores == [linha["valor"] for linha in indicador["ranking"]]
        grafico = pagina.locator("#grafico svg")
        for nome in ("Piauí", "Nordeste", "Brasil"):
            expect(grafico.get_by_text(re.compile(f"^{nome} "))).to_be_visible()
        # O aviso do subtítulo tem de dizer a verdade sobre o eixo desenhado.
        parte_do_zero = grafico.get_by_text(re.compile(r"^(0%|R\$\s0|0,00)$")).count() == 1
        aviso = "não começa em zero" in pagina.locator("[data-campo=sub-grafico]").inner_text()
        assert aviso is not parte_do_zero, indicador["id"]
    assert pagina.url.endswith(f"#{aba}/{dados['indicadores'][-1]['id']}")


def test_rotulos_da_ponta_nao_se_sobrepoem(painel):
    pagina = painel("#trimestral/rendimento_habitual")
    grafico = pagina.locator("#grafico svg")
    caixas = [
        grafico.get_by_text(re.compile(f"^{nome} ")).bounding_box()
        for nome in ("Piauí", "Nordeste", "Brasil")
    ]
    caixas.sort(key=lambda c: c["y"])
    for acima, abaixo in pairwise(caixas):
        assert acima["y"] + acima["height"] <= abaixo["y"] + 1


def test_rendimento_trimestral_mostra_a_lacuna(painel):
    pagina = painel("#trimestral/rendimento_habitual")
    expect(pagina.locator("[data-campo=notas-grafico]")).to_contain_text("5436")
    pagina.get_by_text("Ver a série em tabela").click()
    linha = pagina.locator("#tabela-serie tbody tr")
    for trimestre in ("2T2020", "1T2021", "1T2022"):
        expect(linha.filter(has_text=trimestre).locator("td").first).to_have_text("sem dado")
    for trimestre in ("1T2020", "2T2022"):
        expect(linha.filter(has_text=trimestre).locator("td").first).to_contain_text("R$")


def test_balao_mostra_as_tres_series(painel):
    pagina = painel("#trimestral/desocupacao")
    expect(pagina.locator("#grafico svg")).to_be_visible()
    pagina.locator("#grafico").hover(position={"x": 250, "y": 200})
    balao = pagina.locator(".balao")
    expect(balao).to_contain_text("trimestre de")
    for nome in ("Piauí", "Nordeste", "Brasil"):
        expect(balao).to_contain_text(nome)


def test_troca_de_aba_mantem_o_indicador_e_o_teclado_funciona(painel):
    pagina = painel("#trimestral/desalento")
    expect(pagina.get_by_label("Indicador")).to_have_value("desalento")
    pagina.get_by_role("tab", name="Trimestral").focus()
    pagina.keyboard.press("ArrowRight")
    expect(pagina.get_by_role("tab", name="Anual")).to_be_focused()
    expect(pagina.locator("[data-campo=periodo]")).to_have_text(re.compile(r"^\d{4}$"))
    expect(pagina.get_by_label("Indicador")).to_have_value("desalento")


def test_indicador_so_anual_nao_quebra_a_trimestral(painel):
    pagina = painel("#trimestral/gini_domiciliar")
    expect(pagina.get_by_label("Indicador")).to_have_value("desocupacao")


def test_nota_abre_no_indicador_pedido(painel):
    pagina = painel("#trimestral/desalento")
    pagina.get_by_role("link", name="Como é calculado").click()
    expect(pagina.locator("#nota-desalento")).to_be_in_viewport()
    expect(pagina.locator(".ficha")).to_have_count(11)


def test_baixa_csv(painel):
    pagina = painel("#anual/gini_domiciliar")
    with pagina.expect_download() as baixado:
        pagina.get_by_role("link", name="Baixar CSV").click()
    assert baixado.value.suggested_filename == "pnadc_anual_gini_domiciliar.csv"


@pytest.mark.parametrize("caminho", ["#trimestral/rendimento_habitual", "#anual", "#nota"])
@pytest.mark.parametrize("largura", [320, 375, 768, 1024])
def test_cabe_na_tela(painel, page, caminho, largura):
    page.set_viewport_size({"width": largura, "height": 800})
    pagina = painel(caminho)
    expect(pagina.locator("#grafico svg, .texto").first).to_be_visible()
    assert pagina.evaluate("document.documentElement.scrollWidth") <= largura


def test_falha_de_rede_avisa_o_leitor(page, endereco):
    page.route("**/dados/anual.json", lambda rota: rota.abort())
    page.goto(endereco + "#anual")
    expect(page.get_by_role("alert")).to_contain_text("Não foi possível carregar")
    page.get_by_role("tab", name="Trimestral").click()  # o resto do painel segue funcionando
    expect(page.locator("#grafico svg")).to_be_visible()
