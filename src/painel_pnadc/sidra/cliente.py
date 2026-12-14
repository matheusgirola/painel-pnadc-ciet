"""Cliente da API v3 de agregados do IBGE (os mesmos dados do SIDRA)."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Any, Self

import httpx

from painel_pnadc.catalogo import FonteSidra

URL_BASE = "https://servicodados.ibge.gov.br/api/v3/agregados"
LOCALIDADES = "N1[all]|N2[2]|N3[all]"  # Brasil, Nordeste e as 27 UFs
TIMEOUT = 120.0
TENTATIVAS = 4
STATUS_TEMPORARIOS = frozenset({429, 500, 502, 503, 504})

log = logging.getLogger(__name__)


class ErroSidra(RuntimeError):
    """A API não respondeu como esperado."""


@dataclass(frozen=True, slots=True)
class Versao:
    """Assinatura de uma tabela: muda quando o IBGE publica ou revisa dados."""

    modificacao: str  # data ISO da modificação mais recente
    ultimo_periodo: str


class ClienteSidra:
    def __init__(
        self,
        http: httpx.Client | None = None,
        *,
        tentativas: int = TENTATIVAS,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._proprio = http is None
        self._http = http or httpx.Client(timeout=TIMEOUT, follow_redirects=True)
        self._tentativas = tentativas
        self._dormir = dormir

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        tipo: type[BaseException] | None,
        erro: BaseException | None,
        rastro: TracebackType | None,
    ) -> None:
        if self._proprio:
            self._http.close()

    def versao(self, tabela: str) -> Versao:
        """Data da última modificação e último período da tabela."""
        periodos = self._obter(f"{URL_BASE}/{tabela}/periodos")
        if not isinstance(periodos, list) or not periodos:
            raise ErroSidra(f"tabela {tabela}: lista de períodos vazia")
        try:
            datas = [datetime.strptime(p["modificacao"], "%d/%m/%Y").date() for p in periodos]
            ultimo = max(str(p["id"]) for p in periodos)
        except (KeyError, TypeError, ValueError) as erro:
            raise ErroSidra(f"tabela {tabela}: lista de períodos em formato novo") from erro
        return Versao(max(datas).isoformat(), ultimo)

    def serie(self, fonte: FonteSidra) -> list[dict[str, Any]]:
        """Série completa do valor e do CV, em todos os períodos e territórios."""
        parametros = {"localidades": LOCALIDADES}
        if fonte.categoria:
            parametros["classificacao"] = f"{fonte.categoria[0]}[{fonte.categoria[1]}]"
        url = (
            f"{URL_BASE}/{fonte.tabela}/periodos/all/variaveis/{fonte.variavel}|{fonte.variavel_cv}"
        )
        corpo = self._obter(url, parametros)
        if not isinstance(corpo, list) or not corpo:
            raise ErroSidra(f"tabela {fonte.tabela}: resposta sem variáveis")
        return corpo

    def _obter(self, url: str, parametros: dict[str, str] | None = None) -> Any:
        motivo = ""
        for tentativa in range(1, self._tentativas + 1):
            try:
                resposta = self._http.get(url, params=parametros)
                if resposta.status_code not in STATUS_TEMPORARIOS:
                    resposta.raise_for_status()
                    return resposta.json()
                motivo = f"HTTP {resposta.status_code}"
            except httpx.HTTPStatusError as erro:
                # 403/404 não melhoram com insistência.
                raise ErroSidra(f"HTTP {erro.response.status_code} em {url}") from erro
            except (httpx.TransportError, ValueError) as erro:
                motivo = f"{type(erro).__name__}: {erro}"
            if tentativa < self._tentativas:
                espera = 5.0 * 2 ** (tentativa - 1)
                log.warning("%s; nova tentativa em %.0f s", motivo, espera)
                self._dormir(espera)
        raise ErroSidra(f"{motivo} após {self._tentativas} tentativas em {url}")
