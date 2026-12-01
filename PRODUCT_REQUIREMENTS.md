# Requisitos de produto — Clothing Fit Advisor

## Visão

Ajudar consumidoras no Brasil a avaliar a compatibilidade entre seu perfil corporal
e uma variante concreta de roupa, usando medidas e preferências declaradas,
informações verificáveis da peça e evidências associadas às avaliações. A
numeração habitual não será o principal indicador, pois varia entre marcas.

O sistema deve explicar o que foi observado, o que foi inferido e o que falta. Não
deve afirmar que um dado influencia a recomendação quando o motor não o utiliza.

## Usuárias e contexto

- Consumidoras de roupas online em diferentes marcas e lojas.
- Entrada inicial manual; não se presume que páginas de produto sejam acessíveis
  ou que tenham tabelas padronizadas.
- O baseline ModCloth serve como referência de pesquisa, não como evidência
  validada para o mercado brasileiro.

## Requisitos funcionais

### Perfil corporal

- **FR-PER-01:** permitir cadastrar altura e medidas corporais em centímetros,
  com campos específicos à categoria da roupa.
- **FR-PER-02:** permitir informar preferência de caimento (justo, regular ou
  solto) separada de tamanho habitual.
- **FR-PER-03:** permitir peso apenas se houver finalidade explícita e informar
  quando o dado não for usado.
- **FR-PER-04:** registrar quais regiões foram medidas e quando; ausências devem
  permanecer ausências, sem se passar por medidas observadas.

### Dados da peça

- **FR-PEC-01:** permitir entrada manual da categoria, marca, modelagem,
  composição, elasticidade, origem e tabela de medidas por tamanho/variante.
- **FR-PEC-02:** registrar unidades, fonte, data e variante associada a cada
  medida ou afirmação.
- **FR-PEC-03:** manter a entrada manual disponível mesmo se for adicionada
  extração de URLs.
- **FR-PEC-04:** tratar fotografia apenas como evidência visual complementar; não
  inferir composição, elasticidade ou medidas físicas sem fonte verificável.

### Motor e resultado

- **FR-REC-01:** na V2, calcular e exibir diferenças corpo−peça por região e
  variante, com unidade, direção e cobertura explícitas.
- **FR-REC-02:** interpretar essas diferenças somente com regras específicas
  por categoria e preferência, transparentes, testadas e apoiadas por fonte ou
  validação. Não usar tolerância universal presumida.
- **FR-REC-03:** distinguir compatibilidade determinística de previsão estatística.
- **FR-REC-04:** mostrar tamanhos comparáveis, dados ausentes, evidências
  utilizadas/não utilizadas e limitações da origem.
- **FR-REC-05:** não recomendar compatibilidade quando as medidas necessárias
  não cobrem a categoria; mostrar “dados insuficientes” e quais campos faltam.
- **FR-REC-06:** manter o baseline histórico disponível separadamente, rotulado
  como resultado ModCloth; não misturá-lo silenciosamente ao motor V2.
- **FR-REC-07:** apresentar confiança compatível com cobertura e validação. Não
  exibir probabilidades como chances reais sem calibração demonstrada em dados
  representativos.

### Avaliações e integração com lojas

- **FR-AV-01:** quando avaliações forem processadas, associá-las a produto e, se
  possível, variante/tamanho comprado, com origem e data.
- **FR-AV-02:** distinguir rótulos humanos de proxies derivados de nota ou
  expressões textuais; explicitar incerteza e divergência entre opiniões.
- **FR-LOJA-01:** extração automatizada de URL é opcional e específica a fontes
  permitidas; não prometer suporte universal.
- **FR-LOJA-02:** antes de buscar dados, considerar termos da loja, direitos sobre
  avaliações/imagens, bloqueios, redirecionamentos e obrigações legais.

## Requisitos não funcionais

- **NFR-01 — Transparência:** exibir fonte, unidade, cobertura, versão do modelo
  e distinção entre dado informado, derivado e previsto.
- **NFR-02 — Privacidade:** coletar apenas dados necessários; documentar
  finalidade, consentimento quando aplicável, retenção e exclusão. Medidas
  corporais vinculadas a uma pessoa devem ser tratadas como dados pessoais.
- **NFR-03 — Reprodutibilidade:** registrar versão dos dados, código,
  dependências, configuração, split e artefato.
- **NFR-04 — Segurança de dados:** não registrar medidas ou avaliações pessoais
  em logs sem necessidade; proteger arquivos e acessos conforme o ambiente.
- **NFR-05 — Qualidade:** testar unidades, entradas ausentes/limites, cálculos,
  regras, pipeline e invariantes de split.
- **NFR-06 — Acessibilidade e UX:** interface em PT-BR, unidades métricas,
  explicações legíveis e opção manual consistente.
- **NFR-07 — Simplicidade:** manter aplicação local Streamlit e módulos Python;
  não adicionar serviços, banco ou LLM sem requisito demonstrável.

## Requisitos não objetivos

Não são requisitos atuais: prever tamanho a partir de foto, extrair qualquer
catálogo automaticamente, garantir que a peça servirá, substituir a tabela da
fabricante, treinar ML sem rótulos confiáveis ou usar numeração habitual como
medida corporal.

## Critérios mínimos de aceitação do produto

1. Para cada resultado, identificar quais variáveis realmente afetaram o motor.
2. Não gerar uma recomendação de compatibilidade sem dados mínimos definidos para
   aquela categoria.
3. Permitir comparar variantes com medidas e fonte rastreáveis.
4. Mostrar incerteza, dados ausentes e limitações sem converter score em promessa.
5. Preservar opção de entrada manual e o baseline histórico, identificados como
   componentes diferentes.

## Estado da V2 implementada

- Implementados cálculo de diferença `peça − corpo`, normalização de cm/mm/in,
  estados de ausência e incompatibilidade de método, mapeamento de regiões por
  categoria e exibição do resultado pela interface Streamlit.
- A preferência justo/regular/solto é capturada e registrada, mas **não há regra
  de conforto validada configurada**. O motor não recomenda tamanho com base
  apenas em diferenças numéricas.
- `FitRule` permite fornecer intervalos por categoria/região/preferência com
  critério, fonte e estado de validação. Somente regras marcadas `validated`
  podem gerar uma lista de candidatos; regras sem fonte/critério são rejeitadas.
- Medidas planas são identificadas, preservadas e não comparadas a
  circunferências. Não há conversão implícita de largura plana para circunferência.
- Os tamanhos disponíveis aceitam rótulos livres por marca; equivalências BR
  indicativas não são usadas no cálculo.
- Composição, elasticidade, modelagem, avaliações, altura, peso e link do produto
  não são usados pelo cálculo V2. O baseline histórico fica separado.
