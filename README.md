# Painel PNADC · CIET

Piauí em trabalho e renda: indicadores da PNAD Contínua, do IBGE, comparados com o Nordeste,
o Brasil e as demais unidades da federação.

**Painel:** <https://matheusgirola.github.io/painel-pnadc-ciet/>

O painel tem três abas. **Trimestral** e **Anual** mostram o ranking das 27 UFs no último
período e a série completa de Piauí, Nordeste e Brasil. A **Nota metodológica** traz a
definição, a fórmula e a tabela do SIDRA de cada indicador
([versão em texto](docs/nota_metodologica.md)).

## De onde vêm os dados

Tudo sai pronto da [API de agregados do IBGE](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3),
a mesma base do SIDRA, com o coeficiente de variação de cada valor. O repositório guarda
cerca de 0,5 MB em `dados/` e nenhum microdado.

O rendimento trimestral não tem valores do 2º trimestre de 2020 ao 1º de 2022. A tabela 5436
do IBGE omite esse período, marcado pela pandemia, e o painel mantém a omissão.

## Atualização automática

Toda sexta-feira, às 15h de Brasília, o workflow
[Atualizar dados](https://github.com/matheusgirola/painel-pnadc-ciet/actions/workflows/atualizar.yml)
pergunta ao IBGE se alguma tabela mudou. Se mudou, baixa as séries inteiras, valida, testa o
painel, grava os dados e publica. Se algo falha, **o painel continua com a versão anterior** e
o GitHub avisa por e-mail.

Para atualizar antes da sexta: aba **Actions** → **Atualizar dados** → **Run workflow**.

### Quando a atualização falha

Abra a execução em vermelho e leia o passo **Baixar e validar**.

| Mensagem | O que fazer |
|---|---|
| `alerta` (salto ou revisão ampla) | Confira os valores no SIDRA. Se estiverem certos, rode de novo com **Publicar apesar dos alertas** marcado. |
| `erro` (UF ausente, período sumido, valor impossível) | O IBGE publicou algo incompleto ou mudou a tabela. Espere a correção ou ajuste o catálogo. Não há como forçar. |
| `HTTP 403`, `HTTP 5xx` ou tempo esgotado | A API está fora do ar ou recusou o GitHub. Rode de novo mais tarde ou atualize pelo computador. |

Se só o passo de publicação falhar, use **Re-run failed jobs** na mesma execução: os dados já
foram gravados.

### Atualizar pelo computador

```bash
uv run painel atualizar
git add dados
git commit -m "Atualiza dados da PNAD Contínua"
git push
```

O push testa e publica.

## Desenvolvimento

Requer [uv](https://docs.astral.sh/uv/), que instala o Python 3.12 e as dependências.

```bash
uv sync
uv run painel servir                             # painel em http://localhost:8000
uv run ruff format . && uv run ruff check . && uv run mypy src
uv run pytest -m "not rede and not e2e" --cov    # testes rápidos
uv run pytest -m e2e --browser-channel msedge    # testes no navegador, com o Edge
```

| Pasta | Conteúdo |
|---|---|
| `src/painel_pnadc/` | Catálogo, download, validação e montagem do site |
| `dados/` | Séries em CSV e `manifesto.json`, com a versão de cada tabela |
| `site/` | HTML, CSS e JavaScript, sem etapa de compilação |
| `tests/` | Testes unitários e, em `e2e/`, no navegador |
| `.github/workflows/` | Testes, atualização e publicação |

### Acrescentar um indicador

1. Declare o `Indicador` em `src/painel_pnadc/catalogo.py`, com tabela, variável e variável do
   CV. Períodos que o IBGE não publica entram como `Lacuna`, com o motivo.
2. Escreva a nota dele em `src/painel_pnadc/textos.py`.
3. Rode `uv run painel atualizar --forcar` e `uv run painel nota`.
4. Confira alguns valores no SIDRA e rode os testes.

Para um indicador calculado dos microdados, use `FonteLocal` no catálogo e coloque só a tabela
final em `dados/locais/`, com as colunas `indicador,periodo,sigla,valor,cv`. Os microdados
ficam fora do repositório.

## Créditos

Dados: IBGE, Pesquisa Nacional por Amostra de Domicílios Contínua. O painel usa
[Apache ECharts](https://echarts.apache.org/) e as fontes Inter, Space Grotesk e JetBrains
Mono; as licenças estão em `site/`.
