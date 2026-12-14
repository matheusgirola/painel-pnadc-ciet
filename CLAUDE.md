# Painel PNADC · CIET

Leia `CONTEXTO_PROJETO.md` antes de começar: decisões tomadas, situação e pendências.
Operação e comandos estão no `README.md`.

## Regras que não aparecem no código à primeira vista

- **Não trocar a tabela 5436 pela 6472** nem preencher 2020T2-2022T1 do rendimento trimestral.
  A omissão é proposital.
- **Baixar sempre a série inteira.** O preço de referência muda a cada divulgação.
- **`catalogo.py` é a única fonte** de tabelas, variáveis, unidades e lacunas. Lacuna não
  declarada ali interrompe a atualização, de propósito.
- **O JavaScript só desenha.** Ranking, rótulos de período, lacunas e sinal de CV são
  calculados em `publicar.py`, onde há teste.
- **Nada de CDN.** A política de segurança do `index.html` bloqueia outros endereços.
- **Microdados nunca entram no repositório**, que é público. Só agregados, em `dados/locais/`.
- `docs/nota_metodologica.md` é gerado: mude `textos.py` e rode `uv run painel nota`.
- `dados/*.csv` e `manifesto.json` só mudam por `painel atualizar`, nunca à mão.
- Push na `main` publica o site. Push do robô não dispara `ci.yml`, por isso `atualizar.yml`
  publica ele mesmo.

## Antes de concluir uma mudança

```bash
uv run ruff format . && uv run ruff check . && uv run mypy src
uv run pytest -m "not rede" --browser-channel msedge --cov
```

Textos em português, diretos, sem travessão e sem jargão de programação na interface.
