import httpx
import pytest
import respx

from painel_pnadc.catalogo import POR_ID
from painel_pnadc.sidra.cliente import URL_BASE, ClienteSidra, ErroSidra

URL = f"{URL_BASE}/4099/periodos"
PERIODOS = [
    {"id": "201201", "modificacao": "15/08/2025"},
    {"id": "202603", "modificacao": "18/11/2026"},
    {"id": "202602", "modificacao": "14/08/2026"},
]


@respx.mock
def test_versao_usa_a_modificacao_mais_recente(cliente):
    respx.get(URL).respond(json=PERIODOS)
    versao = cliente.versao("4099")
    assert (versao.modificacao, versao.ultimo_periodo) == ("2026-11-18", "202603")


@respx.mock
@pytest.mark.parametrize("falha", [httpx.Response(503), httpx.ConnectTimeout("lento")])
def test_insiste_em_falha_temporaria(cliente, falha):
    rota = respx.get(URL).mock(side_effect=[falha, httpx.Response(200, json=PERIODOS)])
    cliente.versao("4099")
    assert rota.call_count == 2


@respx.mock
def test_desiste_depois_das_tentativas():
    rota = respx.get(URL).respond(503)
    esperas = []
    with (
        httpx.Client() as http,
        pytest.raises(ErroSidra, match="503 após 3"),
    ):
        ClienteSidra(http, tentativas=3, dormir=esperas.append).versao("4099")
    assert rota.call_count == 3
    assert esperas == [5.0, 10.0]


@respx.mock
def test_nao_insiste_em_403(cliente):
    rota = respx.get(URL).respond(403)
    with pytest.raises(ErroSidra, match="403"):
        cliente.versao("4099")
    assert rota.call_count == 1


@respx.mock
@pytest.mark.parametrize("corpo", [[], {}, [{"id": "202603"}], [{"id": "1", "modificacao": "?"}]])
def test_recusa_lista_de_periodos_estranha(cliente, corpo):
    respx.get(URL).respond(json=corpo)
    with pytest.raises(ErroSidra):
        cliente.versao("4099")


@respx.mock
def test_serie_pede_o_total_da_classificacao(cliente):
    rota = respx.get(url__startswith=f"{URL_BASE}/5436/").respond(json=[{"id": "5933"}])
    cliente.serie(POR_ID["rendimento_habitual"].trimestral)
    pedido = rota.calls.last.request.url
    assert pedido.params["classificacao"] == "2[6794]"
    assert pedido.params["localidades"] == "N1[all]|N2[2]|N3[all]"
    assert pedido.path.endswith("/periodos/all/variaveis/5933|5941")


@respx.mock
def test_serie_vazia_e_erro(cliente):
    respx.get(url__startswith=URL_BASE).respond(json=[])
    with pytest.raises(ErroSidra, match="sem variáveis"):
        cliente.serie(POR_ID["desocupacao"].anual)


@pytest.mark.rede
def test_api_de_verdade_responde():
    with ClienteSidra() as cliente:
        assert cliente.versao("4099").ultimo_periodo >= "202603"
