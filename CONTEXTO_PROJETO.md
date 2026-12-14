# Contexto do projeto

Arquivo vivo: decisões, onde paramos e o que falta. Atualizar ao fim de cada etapa.

## Objetivo

Painel público do CIET no GitHub Pages com a evolução do Piauí em indicadores da PNAD
Contínua. Três abas: **Trimestral**, **Anual** e **Nota metodológica**. Cada aba de dados
tem a tabela das 27 UFs no último período (do maior para o menor) e o gráfico da série
completa com Piauí, Nordeste e Brasil.

## Onde paramos (14/12/2026)

| Etapa | Situação |
|---|---|
| 1. Base e dados (catálogo, SIDRA, validação, CLI, testes) | concluída |
| 2. Textos da nota metodológica (`textos.py`, `nota.py`, `painel nota`) | concluída |
| 3. Site com as três abas (`publicar.py`, `site/`, `painel construir` e `painel servir`) | concluída |
| 4. GitHub Actions, README, CLAUDE.md, publicação | concluída: no ar em <https://matheusgirola.github.io/painel-pnadc-ciet/> |

## Decisões

1. **Fonte: SIDRA pela API v3** (`servicodados.ibge.gov.br`). Todos os indicadores saem
   prontos, com CV. Os microdados (~15 GB) nunca vão ao GitHub; agregados futuros entram
   por `dados/locais/` com `FonteLocal` (depois, rodar `painel atualizar --forcar`).
2. **Pandemia:** o rendimento trimestral usa a tabela **5436**, que omite 2020T2–2022T1. A
   omissão é proposital e o painel a preserva como lacuna sombreada. **Não trocar pela 6472**,
   que publica o período. Os demais indicadores ficam contínuos, com o mesmo sombreado.
3. **Atualização automática** às sextas, 15h de Brasília. Passou na validação, publica;
   falhou, mantém a versão anterior e o job fica vermelho.
4. **Sempre baixar a série inteira.** O preço de referência muda a cada divulgação.
5. **Gini "dos rendimentos"** = domiciliar per capita (7435). O do trabalho (7453) é extra.
   Rendimento per capita pela 7533, não pela 7395 (módulo de TIC, sem 2020).
6. **Regra de salto:** 1,5 vez a maior variação já vista em qualquer território. A versão do
   plano (por território) teria barrado 15 de 38 trimestres e 7 de 7 anos passados.
7. Repositório público `matheusgirola/painel-pnadc-ciet`: Actions e Pages ficam gratuitos.

## Nota metodológica (Etapa 2)

- `textos.py` guarda só a redação. `nota.py` junta textos, catálogo e limiares: `montar()`
  devolve dados prontos para o JSON do site e `em_markdown()` gera
  `docs/nota_metodologica.md`. Depois de mudar texto ou catálogo, rodar `uv run painel nota`;
  um teste acusa se o arquivo ficou para trás.
- **Fórmulas provadas com contingentes do SIDRA** (Piauí, 2025; tabelas 4360, 4666, 4191 e
  4680): as sete taxas saem iguais às publicadas, salvo arredondamento em mil pessoas.
- **Rendimentos e Ginis de 2025** (Brasil e Nordeste) iguais aos do informativo do IBGE.
- **As tabelas anuais de trabalho usam o banco por visita** (Nota técnica 01/2024), o mesmo
  dos rendimentos: 1ª visita, e 5ª em 2020-2022. A 4660 bate com o informativo nesses anos.
- **Preço do trimestral = último trimestre:** na 6472, nominal e real só coincidem nele.
- **Desalento:** o glossário do IBGE está no FTP, que não responde desta rede. Os motivos
  seguem Saboia, Baeta e Gomes (2020, p. 8). Trocar pela fonte do IBGE se alguém a abrir:
  `ftp.ibge.gov.br/.../Mensal/glossario_pnadc_mensal.pdf`.
- **Per capita:** o código da variável derivada nos microdados anuais (provável `VD5008`) não
  foi confirmado e ficou fora da nota.

## Site (Etapa 3)

- **Divisão:** `publicar.py` monta `_site/` (não versionado) com o `site/` e os dados em JSON:
  ranking, rótulos de período, lacunas e sinais de CV saem prontos. O JavaScript só desenha,
  em módulos puros (`painel.js` navegação, `dados.js` abas, `grafico.js`, `nota.js`,
  `formato.js`), sem etapa de compilação.
- **Endereços diretos:** `#trimestral/desocupacao`, `#anual/gini_domiciliar`, `#nota/pandemia`.
- **Cores validadas** (`validate_palette.js`, com o Node que vem no Playwright): Piauí `#034DA2`
  cheio, Nordeste `#7CC24F` tracejado, Brasil `#8493AC` fino. Separam-se também para
  daltônicos. O verde tem contraste de 2,17 no branco: por isso traço, rótulo na ponta e a
  série em tabela são obrigatórios, não enfeite.
- **Eixo vertical:** parte do zero se o menor valor for até 35% do maior; senão, o subtítulo
  avisa. Um teste confere o aviso contra o eixo desenhado.
- **CSV para baixar:** um por indicador, com `;` e vírgula decimal, para abrir no Excel em
  português.
- **Sem CDN:** ECharts 6.1.0 (versão *common*) e as fontes ficam no repositório, com as
  licenças. Uma política de segurança no `index.html` bloqueia qualquer outro endereço.
- `painel construir` só apaga a pasta de destino se ela tiver a marca `.gerado-pelo-painel`.
- **Testes no navegador:** localmente usam o Edge instalado; no GitHub, instalar o Chromium.

## Publicação (Etapa 4)

- **Três workflows.** `ci.yml` testa e, na `main`, publica. `atualizar.yml` roda às sextas,
  valida, testa o painel com os dados novos, grava e publica. Os dois chamam `publicar.yml`:
  push feito pelo robô não dispara `ci.yml`.
- **Ensaio:** alterar `atualizar.yml` dispara um download completo na máquina do GitHub, sem
  gravar nem publicar. Passou em 14/12/2026: **a API do IBGE aceita as máquinas do GitHub**.
  Se um dia recusar, agendar `painel atualizar` no Windows, com push.
- **Commit do robô testado** em 14/12/2026 (`429a325`, com a opção de baixar tudo). Falta
  ver no GitHub só a publicação logo após dados novos, o que depende de novidade do IBGE.
- **60 dias:** sem novidade, o manifesto é regravado a cada 30 dias para o GitHub não desligar
  o agendamento.
- Actions de terceiros fixadas pelo código do commit, com a versão no comentário.
- **Simulação local de 14/12/2026:** download completo em 34 s, idêntico ao versionado; com um
  trimestre e um ano fictícios a mais, os testes passam (os dez valores conferidos são pulados).
- `gh` não está instalado: acompanhar as execuções pela página ou pela API pública.
- Próxima divulgação trimestral: 19/02/2027. Anuais em 2026: 20/02 (trabalho) e 08/05
  (rendimento per capita e Gini).
- `tests/test_publicar.py` confere valores do Piauí de 3T2026 e 2025. Trocar pelos da nova
  divulgação quando convier.

## Comandos

```bash
uv sync
uv run painel verificar      # o que o IBGE mudou
uv run painel atualizar      # baixa, valida e grava
uv run painel nota           # regrava docs/nota_metodologica.md
uv run ruff format . && uv run ruff check . && uv run mypy src
uv run pytest -m "not rede and not e2e" --cov
uv run pytest -m e2e --browser-channel msedge   # testes no navegador
uv run painel construir      # monta _site/
uv run painel servir         # monta e abre em http://localhost:8000
```
