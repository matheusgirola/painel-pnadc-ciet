import json

import pytest

from painel_pnadc.catalogo import POR_ID
from painel_pnadc.sidra.leitor import ErroLeitura, ler_serie, numero

RENDIMENTO = POR_ID["rendimento_habitual"]


@pytest.fixture
def corpo(raiz):
    """Resposta real da tabela 5436, recortada em Brasil, Nordeste e Piauí (dez/2026)."""
    caminho = raiz / "tests" / "fixtures" / "sidra_5436_recorte.json"
    return json.loads(caminho.read_text(encoding="utf-8"))


@pytest.mark.parametrize("simbolo", ["...", "..", "X", ""])
def test_simbolos_de_ausencia(simbolo):
    assert numero(simbolo) is None


def test_traco_e_zero_e_numero_e_numero():
    assert numero("-") == 0.0
    assert numero("6.8") == 6.8


def test_simbolo_desconhecido_para_a_leitura():
    with pytest.raises(ErroLeitura, match="desconhecido"):
        numero("n/d")


def test_le_resposta_real(corpo):
    serie = ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)
    assert serie.territorios() == {"BR", "NE", "PI"}
    assert serie.valor("PI", "202603") == 2677
    assert serie.cv("PI", "202603") == 4.9
    assert serie.valor("BR", "202603") == 3790
    assert serie.valor("PI", "202002") is None
    assert serie.ultimo_periodo == "202603"


def test_recusa_variavel_renomeada(corpo):
    corpo[0]["variavel"] = "Rendimento efetivo"
    with pytest.raises(ErroLeitura, match="agora se chama"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)


def test_recusa_unidade_trocada(corpo):
    corpo[0]["unidade"] = "Mil Reais"
    with pytest.raises(ErroLeitura, match="unidade"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)


def test_recusa_variavel_ausente(corpo):
    with pytest.raises(ErroLeitura, match="5941"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo[:1])


def test_recusa_categoria_que_nao_e_o_total(corpo):
    corpo[0]["resultados"][0]["classificacoes"][0]["categoria"] = {"4": "Homens"}
    with pytest.raises(ErroLeitura, match="classificação"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)


def test_recusa_mais_de_um_resultado(corpo):
    corpo[0]["resultados"] *= 2
    with pytest.raises(ErroLeitura, match="1 resultado"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)


def test_recusa_territorio_desconhecido(corpo):
    corpo[0]["resultados"][0]["series"][0]["localidade"]["id"] = "99"
    with pytest.raises(ErroLeitura, match="território"):
        ler_serie(RENDIMENTO, RENDIMENTO.trimestral, corpo)
