import pytest

from painel_pnadc.periodos import grade, rotulo, rotulo_curto


def test_grade_trimestral_vira_o_ano():
    assert grade("202503", "202602") == ["202503", "202504", "202601", "202602"]


def test_grade_anual_e_de_um_periodo():
    assert grade("2012", "2014") == ["2012", "2013", "2014"]
    assert grade("2012", "2012") == ["2012"]


def test_serie_trimestral_completa_tem_59_periodos():
    assert len(grade("201201", "202603")) == 59


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [("2012", "202601"), ("202602", "202601"), ("202605", "202701"), ("20AB", "2026"), ("1", "2")],
)
def test_grade_recusa_periodo_invalido(inicio, fim):
    with pytest.raises(ValueError, match=r"períod|trimestre|início"):
        grade(inicio, fim)


def test_rotulos():
    assert rotulo("202603") == "3º trimestre de 2026"
    assert rotulo("2025") == "2025"
    assert rotulo_curto("202603") == "3T2026"
    assert rotulo_curto("2025") == "2025"
