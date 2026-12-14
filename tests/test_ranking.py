from painel_pnadc.modelos import Observacao, Serie
from painel_pnadc.ranking import ranquear


def test_ordem_decrescente_com_empate_dividindo_a_posicao():
    valores = {"PI": 6.8, "MA": 6.8, "BA": 9.0, "SC": 2.1, "BR": 99.0, "NE": 50.0}
    serie = Serie("desocupacao", {(s, "2025"): Observacao(v, 1.0) for s, v in valores.items()})
    obtido = [(p.posicao, p.territorio.sigla, p.empate) for p in ranquear(serie, "2025")]
    assert obtido == [(1, "BA", False), (2, "MA", True), (2, "PI", True), (4, "SC", False)]


def test_uf_sem_valor_fica_fora():
    serie = Serie("x", {("PI", "2025"): Observacao(None, None), ("BA", "2025"): Observacao(1, 1)})
    assert [p.territorio.sigla for p in ranquear(serie, "2025")] == ["BA"]
