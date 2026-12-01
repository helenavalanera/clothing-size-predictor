# Relatório de experimentos

## Dados e protocolo

Experimento executado no ModCloth clothing fit feedback da UCSD. O split de teste
é `GroupShuffleSplit` (80/20) por `user_id`; a asserção do pipeline exige que
nenhum usuário apareça nos dois lados. A validação cruzada usa
`StratifiedGroupKFold` com três folds para manter os usuários isolados também
durante seleção de hiperparâmetros.

Features numéricas ausentes são imputadas pela mediana e escaladas dentro do
pipeline. Categorias são imputadas e one-hot encoded no mesmo pipeline. As
proporções corporais são calculadas por um transformer do pipeline. A frequência
maior da classe `fit` é mitigada com `class_weight="balanced"` nos dois
classificadores.

## Comparação no conjunto de teste

Os números abaixo são gerados por `uv run python -m src.model` e salvos em
[`metrics.json`](./metrics.json). O split por usuário e os valores detalhados por
classe também estão nesse arquivo.

| Modelo | F1-macro | Brier multiclasses |
|---|---:|---:|
| LogisticRegression (baseline) | 0.3502 | 0.6557 |
| RandomForestClassifier (GridSearchCV) | 0.3584 | 0.6488 |

O pipeline publicado é escolhido pela F1-macro média de validação cruzada agrupada.
A calibração sigmoid só é ativada quando reduz o Brier score **sem reduzir a
F1-macro** num conjunto de validação separado por usuário; a avaliação final é
feita no conjunto de teste.

Neste experimento, a calibração reduziu o Brier de validação de 0.6460 para
0.4752, mas reduziu o F1-macro de 0.3689 para 0.2709. Para preservar a métrica
principal e evitar um classificador degenerado que prevê somente `fit`, o modelo
salvo não é calibrado. A F1-macro final do Random Forest é 0.3584.

## Erros e limitações

Para inspecionar erros qualitativamente, execute todas as células de
[`experiments.ipynb`](../notebooks/experiments.ipynb). O notebook lista exemplos
de classe verdadeira e prevista com atributos de peça e medidas, sem exibir
identificadores de usuário ou texto de avaliação.

O feedback representa apenas uma marca de ajuste histórica e não mede a tabela de
medidas de cada fabricante, composição/elasticidade do tecido, preferência
pessoal ou mudança corporal. Medidas são incompletas e podem ter viés de seleção;
`weight`, `age` e tamanho habitual não existem no arquivo usado. Resultados não
devem ser interpretados como garantia de tamanho.
