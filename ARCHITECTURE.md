# Arquitetura — atual e alvo

## Regras arquiteturais

- Streamlit é camada de interação; regras de compatibilidade e inferência não
  devem ficar acopladas a widgets.
- Dado informado, dado derivado e saída de modelo são conceitos distintos.
- Cada origem, unidade e variante deve acompanhar os valores do produto.
- O baseline histórico permanece executável e identificável sem ser confundido
  com compatibilidade específica da peça.
- A evolução é modular em Python; não requer microsserviços ou banco externo.

## Arquitetura atual verificada

```text
data/raw/modcloth_final_data.json.gz
                │
                ▼
          src/data.py ── valida schema, normaliza unidades,
                │         divide por user_id
                ▼
          src/model.py ◄── src/features.py
       CV agrupada, busca, avaliação, pipeline,
       persistência de modelo e métricas
          │                         │
          ▼                         ▼
 models/model.joblib       reports/metrics.json
          │                         │
          ▼                         ▼
    src/predict.py             app/app.py
     baseline V1              Streamlit + formulário
                                  │
                                  ▼
                              src/fit_engine.py
                              comparação determinística
          notebook executa EDA/treino/análise do baseline
```

### Componentes existentes

- **`src/data.py`:** lê JSON Lines comprimido; valida colunas e rótulos,
  normaliza altura e medidas; separa features, alvo e grupo; aplica
  `GroupShuffleSplit` com asserção de usuários disjuntos.
- **`src/features.py`:** deriva razões corporais e cria transformações
  numéricas/categóricas para uso dentro do pipeline.
- **`src/model.py`:** constrói pipelines, compara regressão logística e Random
  Forest com pesos de classe, seleciona por CV agrupada, avalia holdout, avalia
  calibração sigmoid em validação separada e salva artefatos.
- **`src/predict.py`:** valida contrato de inferência e carrega o joblib para
  previsão individual ou em lote.
- **`src/fit_engine.py`:** valida perfil e medidas por tamanho, normaliza
  unidades, compara regiões compatíveis, calcula `peça − corpo`, explicita
  ausências e rejeita a conversão de medidas planas. Aceita regras de domínio
  validadas e com fonte; não configura limites por padrão.
- **`app/app.py`:** coleta perfil e dados manuais do produto, chama o motor V2,
  exibe diferenças, metodologia, limitações e ausências. Métricas do baseline
  permanecem separadas e não escolhem tamanho.
- **Notebook:** reutiliza o pipeline e permite repetir EDA, treino e análise de
  erro; executar a célula de treinamento grava artefatos.

### Limite de fluxo atual

O motor V2 recebe categoria, medidas corporais e por tamanho, unidades,
metodologias e origem. Compara apenas regiões configuradas para a categoria:
top/busto, bottom/cintura e quadril, dress/busto-cintura-quadril e
outerwear/busto. Essas regiões delimitam quais campos são confrontados; não
representam tolerâncias de conforto. Unidades são normalizadas para cm e o sinal
é `peça − corpo`. Medidas planas não são tratadas como circunferências.

Nenhuma regra está ativa no app. A preferência, portanto, não é interpretada
quantitativamente e não há recomendação. Um chamador pode fornecer `FitRule`
com critério, fonte, estado `validated` e limites em centímetros; apenas
candidatos que satisfaçam todas as regras/regiões aplicáveis são retornados. A
V2 não depende de `src.predict` ou `models/model.joblib`.

## Arquitetura-alvo incremental

```text
                 ┌─────────────────────────────────────┐
                 │ Streamlit (app/app.py)              │
                 │ formulário manual; fonte e avisos   │
                 └──────────────────┬──────────────────┘
                                    │ schemas tipados
                 ┌──────────────────▼──────────────────┐
                 │ Camada de domínio (Python)           │
                 │ perfil + produto/variante            │
                 │ unidades + validação + proveniência  │
                 └──────────┬─────────────────┬─────────┘
                            │                 │
             ┌──────────────▼─────┐   ┌───────▼────────────┐
             │ Motor V2           │   │ Baseline V1        │
             │ diferenças por     │   │ predição histórica │
             │ região e regras    │   │ separado/rotulado  │
             │ por categoria      │   └────────────────────┘
             └──────────────┬─────┘
                            │
             ┌──────────────▼───────────────────────────┐
             │ Resultado explicável                      │
             │ cobertura, evidências, limites e variantes│
             └──────────────────────────────────────────┘

 V3 (opcional, após direitos e validação):
 fonte permitida → ingestão rastreável → evidências NLP
                                    └──► motor, quando justificadas

 V4 (condicional):
 dados vinculados e rotulados → pipeline ML separado → comparação/validação
```

## Módulos possíveis para etapas futuras

Os nomes abaixo são sugestões para necessidades ainda não atendidas:

- `src/schemas.py`: tipos e validação de perfil, categoria, produto, variante,
  medida, unidade e origem.
- `src/product.py`: normalização/ingestão manual de produto e variantes.
- `src/reviews.py`: extração e agregação de evidências quando dados e rótulos
  forem adequados.
- `src/integrated_model.py` (ou pipeline claramente separado): somente em V4,
  mantendo V1 isolado.

Criar apenas o módulo necessário à próxima entrega; não gerar abstrações sem
consumidor.

## Fluxos e limites de confiança

1. **Entrada:** unidade e fonte acompanhadas do valor; erros explícitos para
   unidade incompatível ou variante sem identidade.
2. **Compatibilidade:** comparar medidas equivalentes, sem converter uma
   circunferência de peça plana incorretamente; declarar campos ausentes.
3. **Regra:** aplicar somente regras comprovadas para categoria/preferência;
   fora da cobertura, devolver informação insuficiente, não extrapolação.
4. **Baseline:** invocar separadamente e exibir que se trata de padrão histórico
   ModCloth. Não usar esse score como validação do motor V2.
5. **Avaliações:** atribuir cada trecho à fonte/produto/variante; mostrar volume e
   divergência; não tratar score derivado como opinião anotada.
6. **Resultado:** identificar quais dados influenciaram cada componente e quais
   foram apenas coletados/apresentados.

## Operação e reprodutibilidade

- `uv.lock` fixa o ambiente resolvido; `pyproject.toml` define dependências e
  faixa de Python.
- `data/raw/` é ignorado pelo Git; a fonte, aquisição e termos estão em
  `data/README.md`.
- O modelo é `joblib` e métricas são JSON. A arquitetura atual não inclui
  manifesto autocontido de versão, checksum do dataset/schema ou metadados do
  ambiente junto do modelo; adicionar rastreabilidade antes de novos modelos.
- Interface atual é local e não possui persistência de perfil ou conta de
  consumidora. Não assumir armazenamento de histórico.
- A fonte Inter é carregada externamente pela interface; sua disponibilidade e
  implicações de privacidade/rede devem ser consideradas se o app for hospedado.
