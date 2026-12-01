# Clothing Fit Advisor

Assistente de apoio à compra de roupas. A V2 compara matematicamente as
circunferências corporais informadas com as medidas correspondentes de cada
tamanho, sem inferir conforto ou adequação quando faltam regras validadas. O
classificador histórico ModCloth é preservado como baseline experimental
separado.

> Uma diferença de medidas não garante caimento. Consulte a tabela da fabricante;
> o motor não interpreta elasticidade ou modelagem e não converte medidas planas
> em circunferências.

## Experiência atual e arquitetura

```text
perfil corporal + preferência ─┐
dados manuais do produto ──────┼→ app/app.py → src/fit_engine.py
                               │                 └→ comparação peça − corpo
data/raw/ → src/data.py → src/features.py → src/model.py
                                              ├→ reports/metrics.json
                                              ├→ models/model.joblib
                                              └→ notebooks/experiments.ipynb
tests/ → motor, pipeline histórico e fluxo Streamlit
```

O formulário recebe categoria, preferência e medidas corporais em cm, além de
medidas por tamanho, rótulos livres de tamanho, unidade/metodologia e origem. O
motor compara busto para partes de cima, cintura/quadril para partes de baixo,
busto/cintura/quadril para vestidos e busto para agasalhos. Altura e peso não
participam do cálculo.

O resultado mostra medidas originais, valores normalizados, diferença
`peça − corpo`, ausências e regiões não comparadas. Não existem regras de
conforto fundamentadas configuradas: a preferência não é avaliada
quantitativamente e nenhum tamanho é recomendado na configuração atual. O
contrato `FitRule` aceita regras futuras com limites, critério, fonte e estado de
validação; somente regras validadas podem produzir candidatos, sem ordenação
arbitrária entre tamanhos.

Medidas planas são preservadas, mas não convertidas em circunferências. Links são
mantidos como referência e não são acessados. Imagens não passam por OCR ou visão
computacional; avaliações, composição e elasticidade não são analisadas pelo
motor. O baseline histórico não participa da comparação V2.

## Dados e metodologia

O treinamento usa o arquivo ModCloth disponibilizado pela UCSD: 82.790 avaliações
de 47.958 usuários, com rótulos `fit`, `large` e `small`. O schema, a conversão de
altura para centímetros, as medidas em polegadas e as instruções de download estão
em [`data/README.md`](data/README.md). O arquivo bruto não é versionado e sua
licença não está explicitamente especificada pela fonte.

O holdout é particionado com `GroupShuffleSplit` pelo identificador `user_id`.
Uma asserção no código garante que a interseção de usuários seja vazia; os folds
de validação cruzada usam `StratifiedGroupKFold`. `user_id`, `item_id`, texto de
avaliação e informação posterior ao ajuste não entram como features. Mediana,
escala e one-hot encoding são aprendidos dentro de `sklearn.Pipeline` para evitar
vazamento do pré-processamento.

O baseline é `LogisticRegression(class_weight="balanced")`. O modelo comparativo
é um `RandomForestClassifier` também balanceado, com hiperparâmetros selecionados
por validação cruzada agrupada. A métrica principal é F1-macro; também são
registrados precisão/recall por classe, matriz de confusão e Brier multiclasses.
Calibração sigmoid via `CalibratedClassifierCV` só é mantida se melhorar o Brier
sem reduzir a F1-macro numa validação separada por usuário.

### Resultados medidos

Resultados calculados no holdout real e salvos em
[`reports/metrics.json`](reports/metrics.json):

| Modelo | F1-macro | Brier multiclasses |
|---|---:|---:|
| LogisticRegression (baseline) | 0.3502 | 0.6557 |
| RandomForestClassifier (ajustado) | 0.3584 | 0.6488 |

Métricas obtidas no holdout real (`random_state=42`), com 0 usuários compartilhados
entre treino e teste. A calibração foi avaliada mas rejeitada: embora reduzisse o
Brier de validação, diminuía o F1-macro e colapsava a predição para a classe `fit`.
O pipeline serializado fica em `models/model.joblib`; os dados por classe e a
matriz de confusão estão em `reports/metrics.json`.

## Ambiente e execução

Requer `uv` e Python 3.12. Instale as dependências e obtenha o arquivo local de
dados antes de treinar:

```bash
uv sync
mkdir -p data/raw
curl -L 'https://mcauleylab.ucsd.edu/public_datasets/data/modcloth/modcloth_final_data.json.gz' \
  -o data/raw/modcloth_final_data.json.gz
gzip -t data/raw/modcloth_final_data.json.gz
uv run python -m src.model
```

Após o treino:

```bash
uv run pytest
uv run streamlit run app/app.py
```

No Windows, depois de instalar Python 3.12 e as dependências, a aplicação também pode
ser iniciada com [`run_app.bat`](run_app.bat). O arquivo usa `.venv` quando existir;
caso contrário, executa `py -3.12 -m streamlit`.

Para repetir EDA, comparar modelos e revisar erros, abra e execute
[`notebooks/experiments.ipynb`](notebooks/experiments.ipynb) na ordem.
`src.predict.predict({...})` carrega o pipeline treinado e devolve a classe em
formato de apresentação e as probabilidades das três classes. Não existe fallback
de inferência com dados ou regras simuladas: sem o artefato treinado, a aplicação
reporta um erro explícito.

## Limitações e próximos passos

- Medidas corporais são esparsas; a fonte não oferece peso, idade nem tamanho
  habitual utilizável. O IMC não pode ser calculado honestamente neste dataset.
- Feedback de ajuste é subjetivo, enviesado para quem avaliou e não equivale a
  medidas padronizadas de uma peça ou fabricante.
- O modelo não considera composição/elasticidade, preferências pessoais,
  diferenças de grade entre marcas nem evolução temporal do corpo.
- Próximos passos: avaliar por categoria e subgrupo com amostras suficientes,
  obter consentimento/termos claros para fontes adicionais e validar
  prospectivamente antes de qualquer uso comercial.

### V2.1 — validação exploratória com peça real

Existe uma base exploratória em
[`data/validation/garment_measurements.csv`](data/validation/garment_measurements.csv),
com 16 medidas da tabela de uma camiseta em quatro tamanhos. Os valores são
aproximados e vêm de uma página de produto; o método de medição não está
completamente descrito. A largura plana do peito não foi convertida em
circunferência: o motor a rejeita para comparação com medidas corporais
circunferenciais. Portanto, ainda não há comparações reais válidas, a amostra
não chega às 15–20 peças exploratórias pretendidas e não representa o mercado
brasileiro. Veja o [relatório V2.1](reports/v2_1_validation.md).

V2.1 permanece parcial até haver mais peças com medidas comparáveis,
metodologia verificável e termos de uso confirmados. V3 e V4 continuam
condicionais; nenhuma avaliação de conforto ou regra nova foi criada.

O motor V2 converte cm, mm e polegadas para cm antes da comparação. A tabela de
equivalências BR continua sendo apenas indicativa e não interfere no cálculo.
Métricas históricas e matriz de confusão são exibidas separadamente do resultado
determinístico.

## Próximas etapas

1. Obter exemplos com pessoa, peça, tamanho comprado, medidas do produto e ajuste
   observado para avaliar um modelo de compatibilidade produto-corpo.
2. Coletar avaliações com consentimento e rótulos adequados antes de desenvolver
   análise NLP; implementar OCR somente com fontes de tabela identificadas e
   revisão manual dos dados extraídos.
3. Validar o motor com produtos e consumidoras brasileiras. O ModCloth é uma
   referência histórica, não uma validação de tamanhos ou marcas do Brasil.

## Licença

O código do projeto usa licença MIT. A licença do dataset de terceiros não está
especificada pela fonte e deve ser verificada separadamente; consulte
[`data/README.md`](data/README.md).
