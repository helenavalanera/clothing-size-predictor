# Registro de evolução — Clothing Fit Advisor

## Propósito

Registrar a mudança de um experimento de classificação de feedback histórico para
um assistente de compatibilidade de roupas. Este documento descreve o escopo
observado no repositório e as decisões já tomadas; não afirma que as etapas futuras
estejam implementadas.

## Histórico e decisões

### Etapa inicial — Baseline histórico ModCloth

- **Problema:** classificar feedback de ajuste em `small`, `fit` e `large`.
- **Dados:** feedback ModCloth publicado pela UCSD, sem peso, idade, preferência
  pessoal ou medidas da peça no conjunto de atributos usado.
- **Protocolo:** holdout `GroupShuffleSplit` por `user_id` e validação cruzada
  `StratifiedGroupKFold` para manter usuários separados durante seleção.
- **Modelos:** regressão logística balanceada como baseline e Random Forest
  balanceada com busca de hiperparâmetros.
- **Resultado registrado:** F1-macro de 0,3502 para regressão logística e 0,3584
  para Random Forest no holdout por usuário.
- **Decisão:** preservar o modelo e as métricas como referência histórica; não
  substituir esse baseline por um modelo treinado com dados sem rótulos confiáveis.

### Evolução da interface — medidas brasileiras e fluxo local

- A aplicação passou a apresentar a interface em português, receber medidas
  corporais em centímetros e exibir uma tabela indicativa de equivalências
  brasileiras.
- Altura é enviada ao modelo em centímetros; busto, cintura e quadril são
  convertidos para polegadas, unidade usada no dataset. O tamanho continua na
  escala numérica ModCloth/EUA.
- **Decisão:** tratar a equivalência brasileira como referência visual fornecida
  pelo projeto, não como conversão universal entre marcas.

### Proposta de produto — Clothing Fit Advisor

- A proposta passou a considerar o perfil corporal, a variante da peça, a tabela
  de medidas da fabricante e evidências de avaliações.
- A implementação atual aceita esses campos manualmente como contexto. Apenas as
  variáveis históricas do modelo alimentam a previsão; não há extração do link nem
  processamento automático do texto de avaliações.
- **Decisão:** manter uma entrada manual no MVP; não presumir acesso automatizado
  a qualquer loja.
- **Decisão:** construir primeiro um motor determinístico e explicável de
  compatibilidade; usar ML integrado somente quando houver dados vinculados a
  pessoas, produtos, tamanhos e resultados de ajuste.
- **Decisão:** não chamar probabilidades não calibradas de chances reais de bom
  caimento nem ocultar informações ignoradas pelo motor.

### V2 — Motor determinístico de compatibilidade (2026-11-29)

- Implementado `src/fit_engine.py`, independente de Streamlit e do modelo
  ModCloth. Compara somente regiões correspondentes, converte `cm`, `mm` e
  polegadas para centímetros e calcula `peça − corpo`.
- A interface agora compara as medidas informadas por tamanho; não escolhe o
  maior `P(Fit)` nem chama isso de recomendação.
- Os rótulos dos tamanhos são livres (por exemplo, letras ou numeração da marca);
  a equivalência ModCloth/Brasil é somente uma referência não usada no motor.
- Medidas planas são preservadas como entrada, mas não convertidas para
  circunferências nem usadas para calcular folga.
- Categorias com regiões mapeadas são `top` (busto), `bottom` (cintura e
  quadril), `dress` (busto, cintura e quadril) e `outerwear` (busto). Outras
  categorias retornam dados insuficientes para o motor atual.
- Foi implementado o contrato de regras `FitRule`, com categoria, região,
  preferência, intervalo de folga, critério, fonte e estado de validação.
  Somente regras `validated` completas podem produzir candidatos recomendados.
- **Decisão:** nenhuma regra de conforto foi ativada nesta entrega; não foi
  encontrada evidência de domínio no repositório que justifique limites. Assim,
  a preferência aparece no resultado, mas permanece não avaliada e nenhuma
  recomendação é fabricada.
- O baseline, o modelo serializado e `reports/metrics.json` foram preservados.
  As métricas históricas aparecem em seção separada e não participam da
  comparação determinística.

## Decisões que orientam as próximas versões

1. Preservar o modelo ModCloth como baseline, mesmo quando o motor de compatibilidade
   for criado.
2. Não transformar as medidas fornecidas à UI em features do modelo sem evidência,
   definição consistente e validação.
3. Não criar tolerâncias universais de conforto. Diferenças em centímetros são
   medidas observáveis; a interpretação deve depender de categoria, construção da
   peça, tecido e evidência validada.
4. Manter a origem e a cobertura dos dados visíveis na recomendação.
5. Priorizar validade no mercado brasileiro antes de alegar desempenho para
   consumidoras ou marcas brasileiras.

## Estado da documentação

O diagnóstico técnico detalhado está em [CURRENT_STATE.md](./CURRENT_STATE.md);
requisitos em [PRODUCT_REQUIREMENTS.md](./PRODUCT_REQUIREMENTS.md); versões e
dependências em [ROADMAP.md](./ROADMAP.md); arquitetura em
[ARCHITECTURE.md](./ARCHITECTURE.md); e fontes e lacunas de dados em
[DATA_STRATEGY.md](./DATA_STRATEGY.md).

### V2.1 — base exploratória de validação (parcial; 2026-11-30)

- Criados `data/validation/garment_measurements.csv`,
  `src/garment_data.py`, `tests/test_garment_data.py` e
  `reports/v2_1_validation.md`.
- A fonte consultada informa medidas aproximadas da própria peça para uma
  camiseta e quatro tamanhos. O peito é largura plana e a página não especifica
  completamente o protocolo de medição.
- O motor foi exercitado com essas larguras e corretamente recusou comparação
  com circunferência corporal; não foi criada folga nem recomendação.
- A base atual tem 1 peça, 1 categoria e 16 valores publicados; zero medidas
  foram verificadas fisicamente pela equipe e zero comparações reais são
  metodologicamente compatíveis.
- Termos para reutilização comercial não foram confirmados. V2.1 permanece
  incompleta; V3 e V4 continuam condicionais. Nenhum modelo ou métrica histórica
  foi alterado.
