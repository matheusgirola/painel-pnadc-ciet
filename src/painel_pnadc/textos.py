"""Textos da nota metodológica.

Aqui fica só o que é redação: definição, fórmula, leitura e limites de cada indicador. Tabela,
período e lacunas vêm do catálogo, e limiares vêm do código que os aplica. Quem junta tudo é
``nota.py``, para que texto e dado não possam divergir.

Toda afirmação sobre a pesquisa aponta a fonte. As páginas foram conferidas nos documentos.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Referencia:
    chamada: str
    abnt: str
    url: str


@dataclass(frozen=True, slots=True)
class Citacao:
    referencia: str
    pagina: str | None = None

    def __str__(self) -> str:
        chamada = REFERENCIAS[self.referencia].chamada
        return f"({chamada}, p. {self.pagina})" if self.pagina else f"({chamada})"


@dataclass(frozen=True, slots=True)
class Formula:
    """Fração em palavras. ``resultado`` diz o que a conta devolve e em que unidade."""

    numerador: str
    denominador: str
    resultado: str


@dataclass(frozen=True, slots=True)
class TextoIndicador:
    definicao: str
    formula: Formula
    leitura: str
    limitacoes: tuple[str, ...]
    # Códigos nos microdados trimestrais, para quem quiser reproduzir.
    variaveis: tuple[tuple[str, str], ...]
    citacoes: tuple[Citacao, ...]


@dataclass(frozen=True, slots=True)
class Secao:
    id: str
    titulo: str
    paragrafos: tuple[str, ...]
    citacoes: tuple[Citacao, ...] = ()


_BIBLIOTECA = "https://biblioteca.ibge.gov.br/visualizacao/livros"

REFERENCIAS: dict[str, Referencia] = {
    "subutilizacao_2016": Referencia(
        "IBGE, 2016",
        "IBGE. Pesquisa Nacional por Amostra de Domicílios Contínua: medidas de subutilização "
        "da força de trabalho. Rio de Janeiro: IBGE, 12 set. 2016. Nota técnica 02/2016.",
        f"{_BIBLIOTECA}/liv101820.pdf",
    ),
    "sintese_2022": Referencia(
        "IBGE, 2022",
        "IBGE. Síntese de indicadores sociais: uma análise das condições de vida da população "
        "brasileira: 2022. Rio de Janeiro: IBGE, 2022. 154 p. (Estudos e pesquisas. Informação "
        "demográfica e socioeconômica, n. 49).",
        f"{_BIBLIOTECA}/liv101979.pdf",
    ),
    "retrospectiva_2024": Referencia(
        "IBGE, 2024",
        "IBGE. Pesquisa Nacional por Amostra de Domicílios Contínua: sobre a retrospectiva "
        "anual de mercado de trabalho. Rio de Janeiro: IBGE, 31 jan. 2024. Nota técnica "
        "01/2024.",
        f"{_BIBLIOTECA}/liv102064.pdf",
    ),
    "notas_2025": Referencia(
        "IBGE, 2025",
        "IBGE. Pesquisa Nacional por Amostra de Domicílios Contínua: notas técnicas: versão "
        "1.19. Rio de Janeiro: IBGE, 2025.",
        f"{_BIBLIOTECA}/liv102172_notas_tecnicas.pdf",
    ),
    "rendimento_2026": Referencia(
        "IBGE, 2026",
        "IBGE. Pesquisa Nacional por Amostra de Domicílios Contínua: rendimento de todas as "
        "fontes 2025. Rio de Janeiro: IBGE, 2026. Informativo.",
        f"{_BIBLIOTECA}/liv102275_informativo.pdf",
    ),
    "topo_2015": Referencia(
        "MEDEIROS; SOUZA; CASTRO, 2015",
        "MEDEIROS, Marcelo; SOUZA, Pedro H. G. Ferreira de; CASTRO, Fábio Avila de. O topo da "
        "distribuição de renda no Brasil: primeiras estimativas com dados tributários e "
        "comparação com pesquisas domiciliares (2006-2012). Dados: Revista de Ciências "
        "Sociais, Rio de Janeiro, v. 58, n. 1, p. 7-36, 2015.",
        "https://doi.org/10.1590/00115258201537",
    ),
    "desalentados_2020": Referencia(
        "SABOIA; BAETA; GOMES, 2020",
        "SABOIA, João; BAETA, Fernanda; GOMES, Gustavo. Desalentados no Brasil: caracterização "
        "e evolução no período 2014/2019. Rio de Janeiro: IE/UFRJ, 2020. (Texto para "
        "discussão, 003).",
        "https://www.ie.ufrj.br/images/IE/TDS/2020/TD_IE_003_2020_SABOIA_BAETA_GOMES.pdf",
    ),
}

_V_IDADE = ("V2009", "idade; 14 anos ou mais é a idade de trabalhar")
_V_FORCA = ("VD4001", "condição em relação à força de trabalho")
_V_OCUPACAO = ("VD4002", "condição de ocupação")
_V_HABITUAL = ("VD4019", "rendimento habitual de todos os trabalhos")
_V_DOMICILIO = ("VD2002", "condição no domicílio, usada para as exclusões")

INDICADORES: dict[str, TextoIndicador] = {
    "desocupacao": TextoIndicador(
        definicao=(
            "Percentual da força de trabalho que não tinha ocupação na semana de referência, "
            "tomou alguma providência para conseguir uma nos 30 dias anteriores e estava "
            "disponível para começar. Também entra quem já havia conseguido trabalho e iria "
            "começá-lo em menos de quatro meses. É a medida conhecida como taxa de desemprego."
        ),
        formula=Formula(
            "Pessoas desocupadas",
            "Pessoas na força de trabalho (ocupadas + desocupadas)",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas que trabalham ou procuram trabalho, quantas procuram e não "
            "encontram. Valor maior indica situação pior."
        ),
        limitacoes=(
            "A taxa pode cair sem que o emprego cresça, porque quem desiste de procurar sai da "
            "força de trabalho e deixa de ser contado. Leia-a junto com a taxa de participação e "
            "a de desalento.",
            "Não distingue a qualidade da ocupação: uma hora de trabalho remunerado na semana "
            "basta para a pessoa ser considerada ocupada.",
        ),
        variaveis=(_V_FORCA, _V_OCUPACAO),
        citacoes=(Citacao("notas_2025", "36-37"),),
    ),
    "informalidade": TextoIndicador(
        definicao=(
            "Percentual dos ocupados que, no trabalho principal, são empregados do setor "
            "privado sem carteira assinada, trabalhadores domésticos sem carteira assinada, "
            "empregadores sem CNPJ, trabalhadores por conta própria sem CNPJ ou trabalhadores "
            "familiares auxiliares."
        ),
        formula=Formula(
            "Ocupados em uma das cinco situações informais no trabalho principal",
            "Total de pessoas ocupadas",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas ocupadas, quantas estão em um trabalho sem registro formal. "
            "Valor maior indica mais informalidade."
        ),
        limitacoes=(
            "O próprio IBGE chama a medida de proxy, isto é, uma aproximação: ela parte da "
            "carteira assinada e do CNPJ e não verifica direitos ou contribuições.",
            "Considera apenas o trabalho principal.",
            "É uma proporção dos ocupados. Se postos informais forem destruídos, a taxa cai sem "
            "que haja melhora do emprego formal.",
        ),
        variaveis=(
            _V_OCUPACAO,
            ("VD4009", "posição na ocupação e carteira assinada"),
            ("V4019", "registro no CNPJ"),
        ),
        citacoes=(Citacao("notas_2025", "40"),),
    ),
    "desalento": TextoIndicador(
        definicao=(
            "Percentual de pessoas que gostariam de trabalhar e estavam disponíveis, mas não "
            "procuraram ocupação porque não havia trabalho na localidade, não conseguiam "
            "trabalho adequado, eram consideradas muito jovens ou muito idosas ou não tinham "
            "experiência ou qualificação. Os desalentados estão fora da força de trabalho e "
            "integram a força de trabalho potencial."
        ),
        formula=Formula(
            "Pessoas desalentadas",
            "Pessoas na força de trabalho + pessoas desalentadas",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas na força de trabalho ou em desalento, quantas não procuraram "
            "trabalho por achar que não conseguiriam. Valor maior indica situação pior."
        ),
        limitacoes=(
            "O denominador não é a população de 14 anos ou mais. Ele soma a força de trabalho e "
            "os próprios desalentados, de modo que a taxa não é a parcela da população em "
            "desalento.",
            "O indicador depende do motivo declarado para não ter procurado trabalho.",
            "As Notas técnicas do IBGE não trazem este verbete. A descrição dos motivos segue "
            "Saboia, Baeta e Gomes (2020), que usam os dados da PNAD Contínua; o denominador é "
            "o que consta no título da tabela do SIDRA.",
        ),
        variaveis=(
            _V_FORCA,
            ("VD4005", "pessoas desalentadas"),
            ("V4074A", "motivo de não ter procurado trabalho"),
        ),
        citacoes=(Citacao("subutilizacao_2016"), Citacao("desalentados_2020", "8")),
    ),
    "rendimento_habitual": TextoIndicador(
        definicao=(
            "Média do que as pessoas ocupadas normalmente ganham em um mês completo, somados "
            "todos os seus trabalhos, descontada a inflação. O rendimento é bruto, antes de "
            "impostos e contribuições."
        ),
        formula=Formula(
            "Soma dos rendimentos habituais de todos os trabalhos, a preços constantes",
            "Pessoas ocupadas com rendimento de trabalho",
            "em R$ por mês",
        ),
        leitura=(
            "Quanto ganha por mês, em média, quem trabalha e tem rendimento. Valor maior indica "
            "remuneração média maior."
        ),
        limitacoes=(
            "É uma média: poucos rendimentos muito altos a elevam, e ela não descreve o "
            "trabalhador típico.",
            "Sobe também quando os trabalhadores de menor rendimento perdem a ocupação, porque "
            "eles saem da conta. Leia-o junto com o nível da ocupação.",
            "Não inclui os ocupados sem rendimento, como os trabalhadores familiares auxiliares, "
            "nem os benefícios que não são pagos em dinheiro, como moradia e alimentação.",
        ),
        variaveis=(_V_OCUPACAO, _V_HABITUAL),
        citacoes=(Citacao("notas_2025", "44-46"),),
    ),
    "rendimento_per_capita": TextoIndicador(
        definicao=(
            "Média do rendimento domiciliar por morador, descontada a inflação. Em cada "
            "domicílio, somam-se os rendimentos habituais do trabalho e os rendimentos de outras "
            "fontes, como aposentadoria, pensão, programas sociais e aluguel, e divide-se o "
            "total pelo número de moradores. Ficam fora da soma e da contagem os empregados "
            "domésticos que moram no local, seus parentes e os pensionistas, isto é, quem paga "
            "para morar no domicílio."
        ),
        formula=Formula(
            "Rendimentos habituais do trabalho + rendimentos de outras fontes do domicílio",
            "Moradores do domicílio",
            "média entre todas as pessoas, em R$ por mês",
        ),
        leitura=(
            "De quanto cada pessoa disporia por mês se a renda de cada domicílio fosse dividida "
            "igualmente entre os moradores. Valor maior indica renda média maior."
        ),
        limitacoes=(
            "Inclui quem não trabalha, inclusive crianças. Por isso é bem menor que o "
            "rendimento médio do trabalho, e os dois não devem ser comparados.",
            "A divisão igual entre moradores é uma convenção. Não considera economias de escala "
            "nem diferenças de necessidade entre adultos e crianças.",
            "É uma média e não mostra a distribuição. Leia-a junto com o índice de Gini.",
        ),
        variaveis=(_V_HABITUAL, _V_DOMICILIO),
        citacoes=(Citacao("notas_2025", "47 e 107"), Citacao("rendimento_2026", "1")),
    ),
    "gini_domiciliar": TextoIndicador(
        definicao=(
            "Medida da desigualdade na distribuição do rendimento domiciliar per capita entre "
            "todas as pessoas. Mede o quanto a distribuição observada, descrita pela curva de "
            "Lorenz, se afasta da igualdade perfeita."
        ),
        formula=Formula(
            "Diferença média de rendimento entre duas pessoas quaisquer da população",
            "2 × rendimento médio da população",
            "índice de 0 a 1",
        ),
        leitura=(
            "Zero significa que todos têm o mesmo rendimento; 1, que uma única pessoa tem todo o "
            "rendimento. Um índice de 0,5 quer dizer que a diferença média entre duas pessoas "
            "sorteadas ao acaso é igual ao rendimento médio. Valor maior indica mais "
            "desigualdade."
        ),
        limitacoes=(
            "Não diz nada sobre o nível de renda: um lugar pobre pode ter índice baixo.",
            "Distribuições diferentes podem ter o mesmo índice, e ele é pouco sensível ao que "
            "ocorre nos extremos.",
            "Pesquisas domiciliares captam mal os rendimentos mais altos, sobretudo os de "
            "capital, o que tende a subestimar a desigualdade (MEDEIROS; SOUZA; CASTRO, 2015).",
            "A fórmula acima equivale à definição pela curva de Lorenz usada pelo IBGE. O painel "
            "publica o índice calculado pelo IBGE e não o recalcula.",
        ),
        variaveis=(_V_HABITUAL, _V_DOMICILIO),
        citacoes=(
            Citacao("sintese_2022"),
            Citacao("rendimento_2026"),
            Citacao("topo_2015"),
        ),
    ),
    "gini_trabalho": TextoIndicador(
        definicao=(
            "Medida da desigualdade na distribuição do rendimento habitual de todos os trabalhos "
            "entre as pessoas de 14 anos ou mais ocupadas com rendimento."
        ),
        formula=Formula(
            "Diferença média de rendimento do trabalho entre dois ocupados quaisquer",
            "2 × rendimento médio do trabalho",
            "índice de 0 a 1",
        ),
        leitura=(
            "Mesma escala do Gini domiciliar, de 0 (igualdade) a 1 (desigualdade máxima), mas "
            "apenas entre quem tem rendimento do trabalho. Valor maior indica mais desigualdade."
        ),
        limitacoes=(
            "Não deve ser comparado diretamente com o Gini domiciliar per capita: a população é "
            "outra, e o do trabalho não capta aposentadorias, programas sociais nem a partilha da renda "
            "dentro do domicílio.",
            "Quem perde a ocupação sai da conta. O índice pode cair em uma crise que elimine os "
            "postos de menor rendimento.",
        ),
        variaveis=(_V_OCUPACAO, _V_HABITUAL),
        citacoes=(Citacao("sintese_2022"), Citacao("rendimento_2026")),
    ),
    "participacao": TextoIndicador(
        definicao=(
            "Percentual das pessoas em idade de trabalhar, de 14 anos ou mais, que estavam na "
            "força de trabalho, isto é, ocupadas ou desocupadas."
        ),
        formula=Formula(
            "Pessoas na força de trabalho (ocupadas + desocupadas)",
            "Pessoas de 14 anos ou mais",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas em idade de trabalhar, quantas trabalham ou procuram trabalho. "
            "Ajuda a explicar a taxa de desocupação: quando a participação cai, a desocupação "
            "pode cair sem que haja mais emprego."
        ),
        limitacoes=(
            "Depende da estrutura etária, porque não há limite superior de idade: uma população "
            "mais velha tende a ter participação menor.",
            "Valor maior não é necessariamente melhor. A participação também cai quando jovens "
            "ficam mais tempo na escola.",
            "Quem só produz para o próprio consumo, faz trabalho voluntário ou cuida da casa e de "
            "pessoas fica fora da força de trabalho.",
        ),
        variaveis=(_V_IDADE, _V_FORCA),
        citacoes=(Citacao("notas_2025", "35-37"),),
    ),
    "nivel_ocupacao": TextoIndicador(
        definicao=(
            "Percentual das pessoas em idade de trabalhar, de 14 anos ou mais, que estavam "
            "ocupadas na semana de referência. É ocupado quem trabalhou ao menos uma hora em "
            "atividade remunerada, ajudou sem remuneração na atividade de um parente ou morador "
            "do domicílio, ou estava temporariamente afastado do trabalho."
        ),
        formula=Formula(
            "Pessoas ocupadas",
            "Pessoas de 14 anos ou mais",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas em idade de trabalhar, quantas têm trabalho. Valor maior indica "
            "mais ocupação. Não muda quando alguém apenas desiste de procurar, o que o torna bom "
            "complemento da taxa de desocupação."
        ),
        limitacoes=(
            "Conta igualmente ocupações formais e informais, de jornada completa ou de poucas "
            "horas.",
            "Como a participação, depende da estrutura etária da população.",
        ),
        variaveis=(_V_IDADE, _V_OCUPACAO),
        citacoes=(Citacao("notas_2025", "35-37"),),
    ),
    "subutilizacao": TextoIndicador(
        definicao=(
            "Percentual da força de trabalho ampliada cuja disponibilidade não é plenamente "
            "aproveitada. Reúne três grupos: desocupados; subocupados por insuficiência de horas, "
            "que trabalham habitualmente menos de 40 horas por semana, gostariam de trabalhar "
            "mais e estão disponíveis para isso; e a força de trabalho potencial, formada por "
            "quem procurou trabalho mas não estava disponível, ou estava disponível e queria "
            "trabalhar mas não procurou."
        ),
        formula=Formula(
            "Desocupados + subocupados por insuficiência de horas + força de trabalho potencial",
            "Força de trabalho ampliada (força de trabalho + força de trabalho potencial)",
            "× 100, em %",
        ),
        leitura=(
            "É a medida mais ampla de falta de trabalho: alcança quem procura, quem trabalha "
            "menos do que gostaria e quem deixou de procurar. Valor maior indica situação pior."
        ),
        limitacoes=(
            "O denominador é diferente do da taxa de desocupação. A diferença entre as duas taxas "
            "não mede, sozinha, os subocupados e a força de trabalho potencial.",
            "Mede apenas insuficiência de horas. Não capta quem trabalha abaixo da qualificação "
            "que tem.",
        ),
        variaveis=(
            _V_OCUPACAO,
            ("VD4003", "força de trabalho potencial"),
            ("VD4004A", "subocupação por insuficiência de horas"),
        ),
        citacoes=(Citacao("subutilizacao_2016"),),
    ),
    "previdencia": TextoIndicador(
        definicao=(
            "Percentual dos ocupados que contribuíam para a previdência oficial em qualquer um "
            "dos seus trabalhos: INSS, regime dos servidores da União ou institutos estaduais e "
            "municipais."
        ),
        formula=Formula(
            "Ocupados que contribuem para a previdência em qualquer trabalho",
            "Total de pessoas ocupadas",
            "× 100, em %",
        ),
        leitura=(
            "De cada 100 pessoas ocupadas, quantas contribuem e, com isso, tendem a ter cobertura "
            "em caso de doença, maternidade ou velhice. Valor maior indica mais proteção."
        ),
        limitacoes=(
            "Não é o complemento da taxa de informalidade. Um trabalhador por conta própria sem "
            "CNPJ pode contribuir, e um com CNPJ pode não contribuir.",
            "Previdência privada não conta.",
            "O denominador inclui todos os ocupados, até os trabalhadores familiares auxiliares, "
            "que não são classificados quanto à contribuição.",
        ),
        variaveis=(
            _V_OCUPACAO,
            ("VD4012", "contribuição para a previdência em qualquer trabalho"),
        ),
        citacoes=(Citacao("notas_2025", "41"),),
    ),
}

APRESENTACAO = (
    "Esta nota explica de onde vêm os números do painel, como cada indicador é definido e o que "
    "ele permite ou não concluir. O painel acompanha o Piauí em comparação com o Nordeste, o "
    "Brasil e as demais Unidades da Federação. Todos os valores são calculados e publicados pelo "
    "IBGE; o painel apenas os reúne, ordena e apresenta."
)

SECOES: tuple[Secao, ...] = (
    Secao(
        "fonte",
        "Fonte dos dados",
        (
            "Os dados são da Pesquisa Nacional por Amostra de Domicílios Contínua (PNAD "
            "Contínua), do IBGE, obtidos por consulta automática às tabelas do SIDRA. A pesquisa "
            "visita 211.344 domicílios por trimestre em todo o país e é desenhada para produzir "
            "resultados para o Brasil, as grandes regiões e cada Unidade da Federação.",
            "Cada domicílio é entrevistado cinco vezes, uma por trimestre. Esse rodízio permite "
            "divulgar resultados tanto por trimestre quanto por ano.",
        ),
        (Citacao("notas_2025", "10 e 69"),),
    ),
    Secao(
        "trimestral_anual",
        "Por que o valor anual não é a média dos trimestres",
        (
            "As duas abas vêm de bancos de dados diferentes. O resultado trimestral usa todos os "
            "domicílios entrevistados no trimestre. O anual acumula, de janeiro a dezembro, as "
            "entrevistas de uma única visita: a primeira, exceto em 2020, 2021 e 2022, quando o "
            "IBGE usou a quinta, porque a pandemia reduziu a taxa de resposta, sobretudo nas "
            "primeiras visitas.",
            "Por isso, a taxa anual de um território pode ficar acima ou abaixo das quatro taxas "
            "trimestrais do mesmo ano, sem que haja erro. Compare trimestre com trimestre e ano "
            "com ano, nunca um com o outro.",
            "Nas séries trimestrais há ainda a sazonalidade, isto é, oscilações que se repetem "
            "todo ano. Os dados não têm ajuste sazonal, e a comparação mais segura é com o mesmo "
            "trimestre do ano anterior.",
        ),
        (
            Citacao("retrospectiva_2024"),
            Citacao("notas_2025", "69"),
            Citacao("rendimento_2026", "1"),
        ),
    ),
    Secao(
        "precos",
        "Valores em reais",
        (
            "Os rendimentos são reais, ou seja, descontada a inflação medida pelo IPCA, com "
            "índices próprios para cada Unidade da Federação. Os valores trimestrais estão a "
            "preços do trimestre mais recente; os anuais, a preços médios do último ano.",
            "A cada divulgação o IBGE muda o período de referência dos preços e recalcula toda a "
            "série. Um valor antigo consultado hoje pode diferir do que foi visto antes, sem que "
            "a estimativa tenha sido corrigida. O painel sempre substitui a série inteira, para "
            "não misturar preços de épocas diferentes.",
            "O ajuste corrige a inflação ao longo do tempo, mas não as diferenças de custo de "
            "vida entre os estados.",
        ),
        (Citacao("notas_2025", "69-70 e 107"),),
    ),
    Secao(
        "pandemia",
        "Pandemia de covid-19",
        (
            "A pandemia prejudicou a coleta da pesquisa. Os gráficos sombreiam o período que pede "
            "cautela: do 2º trimestre de 2020 ao 1º trimestre de 2022 nas séries trimestrais e de "
            "2020 a 2022 nas anuais, anos em que o IBGE usou a quinta visita.",
            "No rendimento trimestral, a tabela do IBGE adotada pelo painel não publica esse "
            "intervalo. A lacuna é mantida de propósito: a linha do gráfico se interrompe e "
            "nenhum valor é estimado no lugar.",
        ),
        (Citacao("rendimento_2026", "1"),),
    ),
    Secao(
        "precisao",
        "Precisão das estimativas",
        (
            "Os números vêm de uma amostra e têm margem de erro. O painel mostra o coeficiente de "
            "variação (CV) publicado pelo IBGE, que é o erro padrão dividido pela própria "
            "estimativa, em porcentagem. Quanto menor o CV, mais precisa a estimativa. Valores "
            "com CV de {cv_alerta}% ou mais recebem um sinal de atenção, limite adotado pelo "
            "painel.",
            "Uma margem aproximada, com 95% de confiança, sai da conta: estimativa × CV ÷ 100 × "
            "1,96. Uma taxa de 10,0% com CV de 8% tem margem de cerca de 1,6 ponto percentual, ou "
            "seja, vai de 8,4% a 11,6%.",
            "Diferenças pequenas entre estados, ou entre dois períodos, podem ser apenas efeito "
            "da amostra. O painel não faz teste estatístico das diferenças.",
        ),
    ),
    Secao(
        "ranking",
        "Como ler o ranking",
        (
            "A tabela ordena as 27 Unidades da Federação do maior para o menor valor no último "
            "período disponível. O 1º lugar é sempre o maior valor, o que é desfavorável na "
            "desocupação e favorável no rendimento. O texto de cada indicador diz qual é o caso.",
            "Estados com o mesmo valor publicado dividem a posição, e a seguinte é pulada (1º, "
            "2º, 2º, 4º). Brasil e Nordeste aparecem como referência, sem posição. As margens de "
            "erro de estados vizinhos na lista costumam se sobrepor, e uma posição a mais ou a "
            "menos não comprova diferença entre eles.",
        ),
    ),
    Secao(
        "comparabilidade",
        "Comparação ao longo do tempo",
        (
            "O IBGE ajustou conceitos às recomendações internacionais da 19ª Conferência "
            "Internacional dos Estatísticos do Trabalho: o de pessoa ocupada no 4º trimestre de "
            "2015 e o de pessoa desocupada no 2º trimestre de 2016. O painel mostra as séries sem "
            "interrupção, mas comparações que atravessam essas datas pedem cuidado.",
            "O IBGE também pode recalcular séries passadas, como fez com 2012 a 2018 ao adotar "
            "nova projeção de população. Quando isso ocorre, o painel passa a mostrar a série "
            "revisada.",
        ),
        (Citacao("notas_2025", "35-36 e 63-64"),),
    ),
    Secao(
        "atualizacao",
        "Atualização e conferência",
        (
            "Uma rotina automática verifica se o IBGE publicou dados novos. Se houver, baixa as "
            "séries completas e as confere antes de publicar: todos os territórios e períodos "
            "precisam estar presentes, os valores precisam ser plausíveis e as taxas de "
            "desocupação, participação e ocupação precisam ser coerentes entre si.",
            "Variações fora do padrão histórico e revisões amplas do passado também interrompem a "
            "publicação, até que alguém as confira. Enquanto isso, o painel segue com a última "
            "versão válida.",
            "Cada indicador tem o próprio calendário. As tabelas anuais de mercado de trabalho e "
            "as de rendimento domiciliar saem em datas diferentes, e o painel mostra sempre o "
            "período a que o número se refere.",
        ),
    ),
)
