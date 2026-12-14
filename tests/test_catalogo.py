from painel_pnadc.catalogo import (
    INDICADORES,
    PANDEMIA_TRIMESTRAL,
    POR_ID,
    FonteSidra,
    indicadores_de,
    tabelas_sidra,
)
from painel_pnadc.territorios import TERRITORIOS, UFS


def test_sao_27_ufs_mais_brasil_e_nordeste():
    assert len(UFS) == 27
    assert len(TERRITORIOS) == 29
    assert len({t.sigla for t in TERRITORIOS}) == 29


def test_ids_unicos_e_toda_periodicidade_coberta():
    assert len(POR_ID) == len(INDICADORES)
    assert len(indicadores_de("trimestral")) == 8
    assert len(indicadores_de("anual")) == 11


def test_per_capita_e_gini_so_no_anual():
    for id_ in ("rendimento_per_capita", "gini_domiciliar", "gini_trabalho"):
        assert POR_ID[id_].trimestral is None
        assert POR_ID[id_].anual is not None


def test_rendimento_trimestral_preserva_a_omissao_da_pandemia():
    fonte = POR_ID["rendimento_habitual"].trimestral
    assert isinstance(fonte, FonteSidra)
    assert fonte.tabela == "5436"
    assert [lacuna.periodos for lacuna in fonte.lacunas] == [PANDEMIA_TRIMESTRAL]
    assert PANDEMIA_TRIMESTRAL[0] == "202002"
    assert PANDEMIA_TRIMESTRAL[-1] == "202201"
    assert len(PANDEMIA_TRIMESTRAL) == 8


def test_tabelas_sem_repeticao():
    tabelas = tabelas_sidra()
    assert len(tabelas) == len(set(tabelas))
    assert "4093" not in tabelas  # traz "..." para UFs na pandemia
