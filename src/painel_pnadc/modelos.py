"""Tipos compartilhados entre leitura, validação e publicação."""

from __future__ import annotations

from dataclasses import dataclass, field

from painel_pnadc.periodos import grade

Chave = tuple[str, str]
"""(sigla do território, período)."""


@dataclass(frozen=True, slots=True)
class Observacao:
    valor: float | None
    cv: float | None


@dataclass(slots=True)
class Serie:
    """Um indicador em uma periodicidade, para todos os territórios."""

    indicador: str
    dados: dict[Chave, Observacao] = field(default_factory=dict)

    @property
    def periodos_com_dado(self) -> list[str]:
        return sorted({p for (_, p), obs in self.dados.items() if obs.valor is not None})

    @property
    def ultimo_periodo(self) -> str:
        periodos = self.periodos_com_dado
        if not periodos:
            raise ValueError(f"{self.indicador}: série sem nenhum valor")
        return periodos[-1]

    def valor(self, sigla: str, periodo: str) -> float | None:
        obs = self.dados.get((sigla, periodo))
        return obs.valor if obs else None

    def cv(self, sigla: str, periodo: str) -> float | None:
        obs = self.dados.get((sigla, periodo))
        return obs.cv if obs else None

    def territorios(self) -> set[str]:
        return {sigla for sigla, _ in self.dados}

    def grade(self, inicio: str) -> list[str]:
        """Grade completa do início declarado no catálogo até o último período com dado."""
        return grade(inicio, self.ultimo_periodo)


Conjunto = dict[str, Serie]
"""Séries de uma periodicidade, por id de indicador."""
