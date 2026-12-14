import pytest

from painel_pnadc.armazenamento import ErroArquivo, conjunto_para_csv, ler_csv, ler_manifesto
from painel_pnadc.catalogo import POR_ID, FonteLocal
from painel_pnadc.fontes_locais import ler_fonte_local
from painel_pnadc.modelos import Serie

CABECALHO = "indicador,periodo,sigla,valor,cv\n"
LOCAL = FonteLocal("desalento.csv", "Microdados da PNAD Contínua", "2024")


@pytest.fixture
def escrever(tmp_path):
    def _escrever(texto):
        caminho = tmp_path / LOCAL.arquivo
        caminho.write_text(texto, encoding="utf-8")
        return caminho

    return _escrever


def test_csv_vai_e_volta_sem_perda(raiz):
    caminho = raiz / "dados" / "anual.csv"
    texto = caminho.read_text(encoding="utf-8")
    assert conjunto_para_csv(ler_csv(caminho), "anual") == texto


def test_le_agregado_local(escrever, tmp_path):
    escrever(CABECALHO + "desalento,2024,PI,8.7,9.0\ndesalento,2025,PI,7.8,\n")
    serie = ler_fonte_local(POR_ID["desalento"], LOCAL, tmp_path)
    assert serie.valor("PI", "2024") == 8.7
    assert serie.cv("PI", "2025") is None


@pytest.mark.parametrize(
    "texto",
    [
        "a,b\n1,2\n",
        CABECALHO + "pobreza,2024,PI,8.7,9.0\n",
        CABECALHO + "desalento,2024,XX,8.7,9.0\n",
        CABECALHO + "desalento,24,PI,8.7,9.0\n",
        CABECALHO + "desalento,2024,PI,oito,9.0\n",
        CABECALHO + "desalento,2024,PI\n",
        CABECALHO + "desalento,2024,PI,8.7,9.0\n" * 2,
    ],
    ids=["colunas", "indicador", "sigla", "periodo", "valor", "curta", "repetida"],
)
def test_recusa_csv_fora_do_esquema(escrever, texto):
    with pytest.raises(ErroArquivo):
        ler_csv(escrever(texto))


def test_fonte_local_exige_arquivo_e_indicador_certos(escrever, tmp_path):
    with pytest.raises(ErroArquivo, match="falta"):
        ler_fonte_local(POR_ID["desalento"], LOCAL, tmp_path)
    escrever(CABECALHO + "informalidade,2024,PI,50.0,2.0\n")
    with pytest.raises(ErroArquivo, match="esperado só"):
        ler_fonte_local(POR_ID["desalento"], LOCAL, tmp_path)


def test_manifesto_ausente_e_serie_vazia(tmp_path):
    assert ler_manifesto(tmp_path / "nada.json") is None
    with pytest.raises(ValueError, match="nenhum valor"):
        _ = Serie("x").ultimo_periodo


def test_nenhum_arquivo_versionado_passa_de_5_mb(raiz):
    pastas = [raiz / p for p in ("dados", "site", "src", "tests")]
    grandes = [a for p in pastas for a in p.rglob("*") if a.is_file() and a.stat().st_size > 5e6]
    assert grandes == []
