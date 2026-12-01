# Estratégia de dados — Clothing Fit Advisor

## Situação da fonte atual

O baseline usa o **ModCloth clothing fit feedback** disponibilizado pelo
laboratório de Julian McAuley na UC San Diego. As instruções de download,
esquema, citação e ressalva de licença estão em [data/README.md](./data/README.md).
Esse arquivo informa que o conjunto é disponibilizado para pesquisa, mas não
declara licença aberta explícita; o projeto não redistribui o dataset e a licença
MIT do código não se estende aos dados.

No workspace carregado: 82.790 registros, 47.958 usuários; 56.757 registros
rotulados `fit`, 13.059 `large` e 12.974 `small`. O alvo é feedback histórico de
ajuste, não uma medição objetiva de folga nem avaliação de satisfação calibrada.

## Uso atual no pipeline

| Campo | Papel no baseline | Tratamento / limite |
|---|---|---|
| `fit` | Alvo (`small`, `fit`, `large`) | Rótulo textual normalizado; outros rótulos são rejeitados. |
| `user_id` | Grupo de split | Nunca feature; grupos de treino/teste sem interseção. |
| `category` | Feature categórica | Valores históricos ModCloth incluem `bottoms`, `dresses`, `new`, `outerwear`, `sale`, `tops`, `wedding`; não equivalem a taxonomia brasileira universal. |
| `size` | Feature numérica | Escala original ModCloth; não é numeração BR. Labels diferentes podem colapsar no mesmo valor. |
| `height` | Feature | Pés/polegadas convertidos para cm; valores fora da faixa válida ficam ausentes. |
| `bust`, `hips`, `waist` | Features opcionais | Valores em polegadas; medidas ausentes permanecem NaN e são imputadas no pipeline de treino. |
| `weight`, `age`, tamanho habitual | Não usados | O README de dados registra que não existem como variáveis utilizáveis no conjunto. |
| medidas da peça, marca/modelagem/tecido, preferência | Não usados | Não fazem parte das features do modelo histórico. |
| texto da avaliação e identificadores de item | Não usados | Não são features do baseline atual. |

Fração de ausências observada ao carregar o arquivo local: altura 4,87%; busto
85,68%; quadril 32,28%; cintura 96,52%. Imputação dentro do pipeline evita
aprender estatísticas do holdout, mas não elimina a limitação de baixa cobertura.

## Validação já implementada

- Holdout `GroupShuffleSplit` por `user_id`: 66.114 linhas/38.366 usuários no
  treino e 16.676 linhas/9.592 usuários no teste; sobreposição registrada: zero.
- Validação para seleção de modelos: três folds `StratifiedGroupKFold`.
- F1-macro do holdout: regressão logística 0,3502; Random Forest 0,3584.
- Métricas completas, Brier, por-classe e matriz de confusão em
  [reports/metrics.json](./reports/metrics.json).
- Protocolo e limitações em [reports/experiments.md](./reports/experiments.md) e
  [notebooks/experiments.ipynb](./notebooks/experiments.ipynb).

Este protocolo mede generalização a usuários não vistos dentro da distribuição
ModCloth. Não mede generalização a novas marcas, produtos, países ou ao mercado
brasileiro.

## Dados necessários para V2

### Estado implementado do motor V2

- Não há novo dataset nem treino nesta etapa. As medidas da pessoa e da peça são
  informadas manualmente a cada comparação.
- O motor normaliza `cm`, `mm` e `in` para centímetros e preserva valor/unidade
  originais e normalizados, além da origem declarada.
- Escopo de regiões configurado: `top` compara busto; `bottom`, cintura e
  quadril; `dress`, busto, cintura e quadril; `outerwear`, busto. Categoria fora
  deste mapeamento não recebe comparação.
- A interpretação de diferenças por preferência requer regras `FitRule` com
  categoria, região, preferência, critério, fonte, limites de ease e estado
  `validated`. Não existem regras validadas configuradas; os limites não são
  deduzidos do ModCloth nem inventados pelo motor.
- Medidas planas são marcadas como método incompatível; sem metodologia de
  medição específica e válida, não se convertem em circunferência.

### Entidade perfil

- Identificador pseudônimo, apenas se necessário para avaliação agrupada.
- Medidas corporais com região, valor, unidade, método/data de medição e
  indicação de ausência.
- Preferência de caimento declarada.
- Consentimento/base e finalidade documentados quando houver dado pessoal.
- Tamanho habitual pode ser coletado como contexto, nunca como substituto de
  medidas nem como preditor principal sem validação.

### Entidade produto e variante

- Marca, loja, categoria normalizada e origem.
- Identificador do produto e variante/SKU; tamanho vendido na escala nativa da
  marca.
- Medidas da peça por região, com definição clara de peça plana/circunferência,
  unidade, método e origem (tabela oficial ou medição manual).
- Modelagem, composição, percentuais e elasticidade somente quando informados
  por fonte verificável.
- Data de coleta, URL, versão da tabela e permissões/termos.

### Entidade resultado

- Relação pessoa–produto–variante–tamanho comprado.
- Resultado após uso: percepção por região e ajuste geral, com momento e método
  de coleta; distinguir resposta direta de dedução automática.
- Evitar usar tamanho comprado como rótulo de “serviu”; compra não comprova
  caimento.
- Tratar devolução como sinal ambíguo: pode decorrer de preço, preferência,
  defeito, logística ou outros fatores, não apenas ajuste.

## Dados necessários para V3: avaliações

Cada avaliação deve preservar, se permitido, texto, idioma, data, produto,
variante/tamanho comprado, fonte e identificadores minimizados. Se a variante
estiver ausente, não atribuir o comentário a um tamanho específico.

Rótulos possíveis para anotação: ajuste pequeno/adequado/grande; região
(cintura/quadril/comprimento etc.); elasticidade percebida; recomendação de
tamanho. Definir instruções, múltiplos anotadores em amostra e acordo entre
anotações. Classificação derivada de estrelas ou palavras-chave é proxy e deve
ser avaliada contra anotação humana; não é ground truth.

## Estratégia de aquisição e governança

1. Começar com uma fonte delimitada e autorizada, ou entradas manuais da usuária.
2. Verificar licença, termos de uso e direitos sobre texto/imagem antes de copiar
   ou redistribuir; não inferir permissão a partir de uma URL pública.
3. Evitar scraping genérico: lojas variam, usam JavaScript, bloqueiam automação e
   podem restringir reutilização de avaliações.
4. Para LGPD e privacidade, documentar finalidade, minimização, retenção,
   exclusão, segurança e bases aplicáveis. Não guardar medidas identificáveis se
   não forem necessárias.
5. Manter catálogo de fontes e proveniência para cada campo; separar dado
   observado, transcrito, extraído e inferido.
6. Congelar snapshots/versionar esquema e metadados; não distribuir dados de
   terceiros sem permissão.

## Protocolo futuro de avaliação

- Split primário por pessoa para estimar generalização a consumidoras não vistas.
- Avaliação complementar por produto/variante não vista e por marca não vista;
  explicitar se o teste mede itens conhecidos ou generalização cross-brand.
- Verificar leakage por review duplicada, variante, produto, usuário e tempo.
- Reportar cobertura dos atributos, classes, categorias, marcas e tamanhos antes
  das métricas.
- Métricas: F1-macro, precisão/recall por classe, matriz de confusão, calibração
  somente se probabilidades forem requisito, cobertura/abstenção e análise por
  grupo. Definir limiares de lançamento antes de observar o resultado.
- Validar no Brasil com amostragem representativa e consentida antes de alegar
  validade para consumidoras brasileiras.

## Critério de bloqueio

Sem ligação confiável entre perfil, produto/variante, tamanho e resultado de
ajuste, não treinar um recomendador integrado. Permanecer no motor determinístico
com evidências disponíveis e/ou no baseline histórico claramente identificado.

## V2.1 — base exploratória de peças reais

O arquivo [`data/validation/garment_measurements.csv`](./data/validation/garment_measurements.csv)
registra 16 medidas transcritas de uma única camiseta, em quatro tamanhos. A
origem é a página de produto da Diamond Supply Co Brasil, consultada em
2026-11-30. A página apresenta os valores como medidas aproximadas da peça;
largura do peito é indicada para comparação com outra camiseta, mas o método
exato não é especificado.

O validador [`src/garment_data.py`](./src/garment_data.py) exige campos de
proveniência, URL HTTPS, data, unidade, tipo, método e estado de verificação.
O motor recebe a largura do peito como medida plana e corretamente retorna
incompatibilidade com circunferências corporais, sem calcular folga. Não foram
produzidas medidas corporais, conversões de largura para circunferência ou
regras de conforto.

Resumo atual: uma peça, uma marca, uma categoria (`top`), quatro tamanhos, 16
medidas publicadas e nenhuma medida fisicamente confirmada pela equipe; zero
circunferências de peça comparáveis e zero comparações reais válidas. A base
não atende ainda ao volume exploratório desejado de 15–20 peças. Termos e
direitos de reutilização comercial permanecem não confirmados; não presumir
permissão por a página ser pública. O relatório está em
[`reports/v2_1_validation.md`](./reports/v2_1_validation.md).

**Decisão:** V2.1 permanece parcial/bloqueada por evidência. Não integrar este
produto à interface nem avançar para V3/V4 até obter uma base com medidas
metodologicamente compatíveis, fontes autorizadas e cobertura de múltiplas
peças/categorias.
