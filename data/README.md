# Dados

## Fonte e obtenção

Este projeto usa o dataset **ModCloth clothing fit feedback** disponibilizado pelo
laboratório de Julian McAuley na UC San Diego:

- Página do dataset: <https://cseweb.ucsd.edu/~jmcauley/datasets.html#clothing_fit>
- Arquivo JSON comprimido: <https://mcauleylab.ucsd.edu/public_datasets/data/modcloth/modcloth_final_data.json.gz>
- Cópia alternativa e informações do projeto original: <https://github.com/rishabhmisra/Product-Catalog-Size-Recommendation-Framework>

Baixe o arquivo localmente; ele não é incluído neste repositório:

```bash
mkdir -p data/raw
curl -L 'https://mcauleylab.ucsd.edu/public_datasets/data/modcloth/modcloth_final_data.json.gz' \
  -o data/raw/modcloth_final_data.json.gz
gzip -t data/raw/modcloth_final_data.json.gz
```

O pipeline espera JSON Lines comprimido neste caminho. Também é possível informar
outro caminho local para `load_dataset(path)` ou para `train_and_evaluate(data_path=...)`.

## Esquema utilizado

O arquivo contém 82.790 avaliações e 47.958 usuários. O modelo usa estas colunas:

| Coluna de origem | Uso | Normalização |
|---|---|---|
| `fit` | Alvo: `small`, `fit`, `large` | Texto em minúsculas; outros rótulos são rejeitados |
| `user_id` | Apenas agrupamento do split | Texto; nunca entra como feature |
| `category` | Categoria da peça | Texto em minúsculas |
| `size` | Tamanho selecionado da peça | Numérico na escala de tamanhos original |
| `height` | Altura | Pés/polegadas convertidos para centímetros |
| `bust`, `hips`, `waist` | Medidas disponíveis | Numérico em polegadas (`bust_in`, `hips_in`, `waist_in`) |

O dataset não fornece peso, idade nem um tamanho habitual utilizável. Estes campos
não são inventados, imputados como se fossem observados ou usados pelo modelo.
Valores ausentes em features permanecem ausentes até o `SimpleImputer`, que é
ajustado dentro do pipeline e somente nos dados de treino de cada fold.
Identificadores de usuário, item, texto da avaliação e atributos registrados após
o ajuste não são features.

Na aplicação, as medidas são inseridas em centímetros, padrão métrico brasileiro;
busto, quadril e cintura são convertidos para polegadas antes de chegar ao modelo,
pois essa é a unidade do arquivo de origem. A numeração da peça continua na escala
numérica original ModCloth. A interface também mostra uma tabela de equivalência
indicativa para o Brasil fornecida pelo usuário, não pelo dataset nem pela UCSD.
O modelo recebe apenas o valor numérico; portanto, rótulos como `00`/`0` e
`16`/`16W` compartilham a mesma entrada de inferência e diferem apenas na
equivalência apresentada.

## Termos, licença e citação

A página da UCSD disponibiliza o conjunto para pesquisa, mas não declara uma
licença aberta explícita para o arquivo. Catálogos externos também listam a licença
como não especificada. Portanto, este repositório **não redistribui o dataset**:
obtenha-o da fonte e confirme os termos aplicáveis antes de reutilizá-lo ou
redistribuí-lo. A licença MIT deste código não cobre dados de terceiros.

Se utilizar o conjunto, cite:

> Rishabh Misra, Mengting Wan, Julian McAuley. “Decomposing Fit Semantics for
> Product Size Recommendation in Metric Spaces.” Proceedings of the 2018 ACM
> Conference on Recommender Systems (RecSys 2018).
> <https://cseweb.ucsd.edu/~jmcauley/pdfs/recsys18e.pdf>

## Base exploratória de medidas de peças — V2.1

Uma base separada está em
[`validation/garment_measurements.csv`](validation/garment_measurements.csv).
Ela contém 16 observações de medida de **um** produto, em quatro tamanhos
comerciais. Não são 16 peças nem uma amostra representativa.

Os registros vêm da página do produto
[Camiseta Diamond Supply Co Fashion Basics](https://www.diamondsupplyco.com.br/products/camiseta-diamond-fashion-basics-tee),
consultada em 2026-11-30. A página publica largura do peito, comprimento,
largura dos ombros e comprimento da manga, em centímetros, como medidas
aproximadas da peça. Para o peito, orienta comparar a largura com outra camiseta,
mas não documenta os pontos ou a tensão usados na medição. O arquivo preserva
essas dimensões como planas/lineares e marca a metodologia como não especificada.

Não duplicar medidas planas para fabricar circunferências. O motor V2 exige
circunferências corporais e da peça; portanto, estes registros não geram uma
comparação de caimento. As medidas da fonte não foram verificadas fisicamente
pela equipe.

Os termos e direitos de reutilização/redistribuição comercial não foram
confirmados. A disponibilidade pública não é autorização de uso comercial, e a
licença MIT do código não cobre dados de terceiros. O dataset é exploratório;
consulte [`../reports/v2_1_validation.md`](../reports/v2_1_validation.md) para
contagens, testes e limitações.
