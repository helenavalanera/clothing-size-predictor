# Estado atual — auditoria técnica

## Escopo e método

Auditoria estática inicial do código, configuração, artefatos, documentação e
testes presentes no workspace, seguida da implementação V2. A implementação não
alterou métricas nem o modelo histórico. A suíte após a V2 passou com **35
testes** (`uv run pytest -q`). Os dados e métricas abaixo foram lidos localmente
dos artefatos do projeto.

## Resumo executivo

O repositório contém o pipeline histórico ModCloth e agora também um motor V2
determinístico para comparar medidas correspondentes por tamanho. A interface
principal mostra diferenças de circunferência e não escolhe tamanho por `P(Fit)`.
Como não há regras de conforto fundamentadas configuradas, a preferência não é
avaliada quantitativamente e o motor não apresenta recomendação.

O estado permanece um protótipo exploratório: não há validação de regras ou do
produto no varejo brasileiro. O baseline estatístico segue disponível como
referência separada e não participa da comparação V2.

## Inventário verificado

| Área | Estado real |
|---|---|
| Stack | Python `>=3.12,<3.13`, `uv`; pandas, NumPy, scikit-learn, matplotlib, seaborn, Streamlit e joblib; pytest e ipykernel no grupo de desenvolvimento. |
| Dados | JSON Lines comprimido ModCloth da UCSD, local em `data/raw/`; 82.790 registros e 47.958 usuários. O arquivo não é versionado. |
| Preparação | `src/data.py` valida colunas necessárias e rótulos, converte altura para cm, converte medidas corporais disponíveis para valores numéricos em polegadas e preserva ausências para imputação no pipeline. |
| Split | `GroupShuffleSplit` por `user_id`, holdout 80/20; asserção de conjuntos disjuntos. O teste registrado tem zero usuários sobrepostos. CV de seleção usa `StratifiedGroupKFold` com três folds. |
| Features | Categoria, tamanho numérico, altura, busto, quadril e cintura; transformer deriva razões corporais. ID do usuário é usado somente como grupo. |
| Pipeline | Engenharia de features, imputação, indicadores de ausências, escala numérica, codificação one-hot da categoria e classificador ficam dentro do pipeline scikit-learn. |
| Treinamento | Regressão logística balanceada e Random Forest balanceada; GridSearchCV varia número de árvores, profundidade e tamanho mínimo da folha. Seleção por F1-macro de CV agrupada. |
| Artefato | `models/model.joblib`, carregado pela inferência. Métricas do experimento em `reports/metrics.json`; relatório textual em `reports/experiments.md`. |
| Inferência | `src/predict.py` valida entradas e oferece previsão individual e em lote com probabilidades das três classes. |
| Motor V2 | `src/fit_engine.py` converte cm/mm/in para cm, compara circunferências correspondentes, calcula peça−corpo, registra ausências e regiões fora do escopo; aceita regras explícitas `FitRule`, mas não há regras validadas configuradas. |
| Interface | Formulário Streamlit central em PT-BR; perfil corporal, categoria, rótulos livres de tamanho, medidas manuais da peça e metodologia (circunferência/plana). Exibe diferenças, limitações, informações ausentes e baseline separado. Link é validado e exibido, mas não acessado. |
| Testes | Testes de split e normalização, validação e contrato da inferência, previsões históricas em lote, unidade/método/categoria/regras do motor e fluxo V2 da interface usando AppTest. |
| Notebook | `notebooks/experiments.ipynb` cobre EDA, split, comparação, matriz de confusão e análise qualitativa de erros. As células não incluem resultados salvos; executar o notebook treina e grava artefatos. |
| Documentação preexistente | README do projeto, `data/README.md` e `reports/experiments.md`. |
| Versionamento | No momento da auditoria, `git ls-files` retornou zero arquivos rastreados. Os arquivos do workspace não estão registrados no índice Git; a persistência/versionabilidade do projeto depende de adicioná-los e criar commits. Não foi feito commit nesta tarefa. |

## Métricas históricas verificadas

| Modelo | F1-macro | Brier multiclasses |
|---|---:|---:|
| Regressão logística (baseline) | 0,3502 | 0,6557 |
| Random Forest ajustada | 0,3584 | 0,6488 |

O modelo selecionado é Random Forest. No holdout, seus F1 por classe são: `small`
0,2652; `fit` 0,5269; `large` 0,2831. A matriz de confusão e as métricas completas
estão em `reports/metrics.json`; estes resultados não foram recalculados nem
modificados durante a implementação V2.

A calibração sigmoide reduziu o Brier de validação de 0,6460 para 0,4752, mas
reduziu o F1-macro de 0,3689 para 0,2709. O critério implementado exige melhora de
Brier sem queda de F1; por isso, a calibração **não foi aplicada**. As
probabilidades do baseline não devem ser interpretadas como chances calibradas
de uma consumidora gostar do caimento. A comparação V2 não usa nem exibe
probabilidades.

## Features, dados ausentes e limites

### O que efetivamente entra no classificador

Variáveis brutas: `category`, `size`, `height_cm`, `bust_in`, `hips_in` e
`waist_in`; o pipeline deriva razões corporais. O identificador de usuário não
entra como feature.

Ausência observada no dataset carregado: altura 4,87%; busto 85,68%; quadril
32,28%; cintura 96,52%. A imputação é aprendida dentro do pipeline, mas não
substitui informação corporal observada; boa parte das previsões usa medidas
corporais imputadas.

### Implementado, parcial, apenas exibido ou planejado

| Capacidade | Classificação | Evidência funcional |
|---|---|---|
| Perfil corporal em cm e preferência justo/regular/solto | Implementado na interface e motor | Medidas correspondentes entram no cálculo V2. Altura/peso não entram. Preferência é registrada, mas não avaliada sem regra validada. |
| Nome, link, categoria, modelagem, composição e elasticidade | Implementado como coleta contextual | Categoria determina as regiões suportadas pelo motor. Link só é validado/exibido; modelagem, tecido e elasticidade não alteram o cálculo. |
| Tamanhos disponíveis e medidas da peça | Comparação V2 implementada | Circunferências correspondentes são normalizadas para cm e exibidas como peça−corpo; não há tolerância de conforto padrão. Medidas planas não são convertidas. |
| Texto de avaliação | Implementado como entrada e apresentação | Texto pode ser exibido; não há NLP, extração de evidência ou agregação. |
| Recomendação e comparação | Comparação implementada; recomendação condicionada | Nenhuma regra validada está configurada, então V2 não recomenda. O `FitRule` só pode produzir candidatos quando regras documentadas e validadas forem passadas explicitamente. |
| Métricas e metodologia | Implementado | Lê `metrics.json` e mostra comparação, F1, matriz de confusão, métricas por classe e sobreposição do split. |
| Extração de URL, OCR, visão computacional, scraping | Não implementado | A URL não é requisitada; não há upload de imagem ou integração com loja. |
| Compatibilidade por folga, categoria e preferência | Parcialmente implementado | Cálculo e mapeamento de regiões existem; não há regras de conforto fundamentadas ativas, então a preferência não gera recomendação. |
| NLP de avaliações e modelo integrado | Planejado | Não há pipeline NLP nem dataset brasileiro vinculado ao produto/variante/resultado. |

## Achados classificados por severidade

Severidade classifica risco para o produto pretendido, não uma vulnerabilidade de
segurança.

| Severidade | Achado verificado | Consequência / tratamento |
|---|---|---|
| **Crítico** | Nenhum defeito crítico foi confirmado para o escopo de protótipo local. | Não equivale a aprovação para lançamento comercial. |
| **Alto** | Não há regras de conforto validadas ou dados brasileiros representativos; o motor V2 deliberadamente não emite recomendação enquanto essa evidência faltar. | Validar regras e fontes por categoria/produto antes de habilitar recomendações. |
| **Alto** | O dataset é histórico e de uma fonte/marca; F1-macro do holdout é 0,3584 e não há validação representativa do varejo brasileiro ou de marcas não vistas. | Tratar como demonstração; coletar dados consentidos e validar por usuário, produto, marca e categoria antes de uso real. |
| **Alto** | O baseline histórico tem probabilidades não calibradas e não representa chance de satisfação. | A V2 não usa essas probabilidades; qualquer exposição futura deve mantê-las como saída experimental e não como chance de servir/gostar. |
| **Médio** | Busto e cintura estão ausentes em 85,68% e 96,52% dos exemplos; o formulário permite prosseguir sem medidas corporais ou medidas da peça. | V2 deve indicar cobertura insuficiente e não mascarar imputação como compatibilidade observada. |
| **Médio** | A categoria do modelo contém valores como `new` e `sale`, além de tipos de vestuário. Não é uma taxonomia de produto adequada a várias lojas. | Definir taxonomia de categoria e mapeamentos rastreáveis antes de integrar marcas. |
| **Médio** | Tamanhos da interface estão na escala ModCloth/EUA; números como `16` e `16W` viram o mesmo valor numérico no modelo. Equivalência BR é aproximada e externa ao dataset. | Não assumir equivalência entre marcas; manter escala/origem e limites visíveis. |
| **Médio** | Testes cobrem cálculos e fluxo local, mas não validam a taxonomia de regiões nem regras de conforto contra fontes/produtos externos. | Obter especificações e validação de domínio antes de adicionar regras ativas. |
| **Médio** | `joblib` e métricas são artefatos separados; o arquivo do modelo não carrega um manifesto explícito de versão de schema, dataset e features. | Acrescentar rastreabilidade na publicação de modelos, sem quebrar o artefato baseline. |
| **Alto** | Nenhum arquivo estava rastreado pelo Git no momento da auditoria. | A revisão e os documentos só se tornam parte de um histórico persistente após versionamento explícito. |
| **Baixo** | `app/components/` existe como diretório previsto, mas a lógica de interface permanece em `app/app.py`. | Manter simples agora; extrair componentes somente quando reduzir duplicação ou facilitar testes. |

## Fontes da auditoria

- [src/data.py](./src/data.py), [src/features.py](./src/features.py),
  [src/model.py](./src/model.py), [src/predict.py](./src/predict.py)
- [app/app.py](./app/app.py), [tests/](./tests/),
  [notebooks/experiments.ipynb](./notebooks/experiments.ipynb)
- [reports/metrics.json](./reports/metrics.json),
  [reports/experiments.md](./reports/experiments.md),
  [data/README.md](./data/README.md), [pyproject.toml](./pyproject.toml)

## V2.1 — validação com peças reais (parcial)

Foi estruturado um CSV de validação e um carregador com validação de schema e
proveniência. A coleta local contém 16 medidas publicadas de uma peça e quatro
tamanhos, vindas de uma página de produto da Diamond Supply Co Brasil. As
medidas são aproximadas; a fonte não especifica o método de posicionamento e a
equipe não realizou medições físicas.

O peito está registrado como largura plana, não como circunferência. Teste com
os dados reais confirma que o motor recusa compará-la a uma circunferência
corporal: nenhuma folga ou recomendação é calculada. Existem zero comparações
reais válidas. A amostra está abaixo das 15–20 peças pretendidas, cobre somente
uma categoria e não representa o varejo brasileiro. A interface e o baseline
ModCloth permanecem inalterados. Termos para reutilização comercial não foram
confirmados.

Detalhes, contagens e critérios pendentes em
[reports/v2_1_validation.md](./reports/v2_1_validation.md). A V2.1 não está
concluída; não iniciar V3 ou V4 com esta evidência.
