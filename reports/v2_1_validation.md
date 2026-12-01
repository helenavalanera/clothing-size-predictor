# Relatório de validação V2.1 — base exploratória de medidas

## Status

**Parcial; critérios de aceite não concluídos.** A base e o validador estão
estruturados, e o motor trata com segurança as medidas planas disponíveis. A
fonte consultada nesta coleta não permite comparar as medidas do produto com
circunferências corporais. Não foram criadas medidas, conversões ou regras de
conforto para completar a amostra.

## Escopo e método

- Coleta manual de página pública de produto; sem scraping automatizado.
- Data registrada: 2026-11-30.
- Fonte: [Camiseta Diamond Supply Co Fashion Basics Masculina Algodão](https://www.diamondsupplyco.com.br/products/camiseta-diamond-fashion-basics-tee).
- A página identifica a tabela como “medidas da peça”, lista quatro tamanhos
  comerciais e qualifica as medidas como aproximadas. Para o peito, a página
  recomenda comparar a largura com outra camiseta.
- O local exato, a tensão do tecido e o protocolo de medição não são
  especificados. Não se converteu largura plana em circunferência.
- A URL foi consultada como página do produto; os valores foram transcritos
  manualmente. Não houve medição física independente.

## Inventário observado

| Indicador | Resultado |
|---|---:|
| Produtos distintos | 1 |
| Marcas | 1 (Diamond Supply Co) |
| Categorias | 1 (`top`) |
| Tamanhos comerciais | 4 (P, M, G, GG) |
| Registros de medidas | 16 |
| Regiões/dimensões registradas | peito (largura), comprimento, ombros (largura), manga (comprimento) |
| Valores com origem em página identificada | 16 |
| Medidas fisicamente verificadas pela equipe | 0 |
| Circunferências de peça publicadas nesta fonte | 0 |
| Comparações reais compatíveis com o motor | 0 |

As medidas por tamanho transcritas (cm) são:

| Tamanho | Largura do peito | Comprimento | Largura dos ombros | Comprimento da manga |
|---|---:|---:|---:|---:|
| P | 53 | 74 | 53 | 21 |
| M | 55 | 76 | 54,5 | 22 |
| G | 57 | 78 | 56 | 23 |
| GG | 59 | 80 | 57,5 | 24 |

Todos os valores acima são da tabela da página e mantêm a ressalva de
aproximação da fonte. “Comprimento” e “ombros” foram registrados separadamente
das regiões circunferenciais suportadas pelo motor.

## Validação do motor e testes

- As larguras planas de peito foram passadas ao motor com o tipo de medição
  `flat`; o motor devolveu `incompatible_measurements`, não calculou `ease_cm` e
  não recomendou tamanho. Esse resultado é o comportamento esperado.
- As dimensões lineares não foram reinterpretadas como circunferências nem
  submetidas à comparação.
- O motor mantém seus testes matemáticos existentes para circunferências,
  unidades, ausências e categorias; esta fonte não oferece uma observação real
  com método compatível para validar esses cálculos em produto.
- `uv run pytest -q`: 38 testes passaram.
- Não se avaliaram conforto, satisfação ou acurácia de recomendação.

## Proveniência, termos e limitações

O CSV [garment_measurements.csv](../data/validation/garment_measurements.csv)
repete origem, data, unidade, tipo, método informado e situação de verificação
em cada medida. `source_values_confirmed_method_unspecified` significa que o
valor foi encontrado na página de produto, não que foi medido novamente ou que
seu método foi validado independentemente.

A licença/termos não foram confirmados para reutilização ou redistribuição
comercial desses dados. A página pública não é autorização comercial; a base
serve apenas à validação exploratória e sua inclusão não concede direitos sobre
marca ou conteúdo. O dataset ModCloth, o modelo e as métricas históricas não
foram alterados.

Uma única camiseta não representa categorias, marcas, regiões do corpo,
variação de fabricação ou o mercado brasileiro. As demais limitações são método
de medida incompleto, valores aproximados e ausência de observações de ajuste.

## Erros e próximos passos

O bloqueio encontrado é de evidência, não uma falha matemática: os dados
disponíveis são larguras planas e comprimentos, enquanto o motor exige
circunferências correspondentes para comparar corpo e peça. Não se adicionou a
peça à interface, pois isso sugeriria uma comparação que os dados não sustentam.

Para fechar V2.1, obter permissão/termos aplicáveis e pelo menos 15–20 peças com
tabelas que identifiquem claramente medidas da própria peça e seu método, ou
realizar medições físicas documentadas. A amostra deve cobrir mais categorias e
incluir circunferências comparáveis. Até lá, V3 e V4 permanecem condicionais.
