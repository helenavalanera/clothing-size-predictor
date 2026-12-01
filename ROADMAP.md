# Roadmap — Clothing Fit Advisor

## Princípios de entrega

- Manter V1 como baseline histórico, sem sobrescrever dados ou resultados.
- Entregar primeiro comparação determinística rastreável; adicionar ML apenas
  quando a ligação entre atributos e rótulos for adequada.
- Cada etapa inclui testes, documentação de fontes e uma demonstração verificável.
- Estimativas são esforço de engenharia para uma pessoa experiente, em
  pessoa-dias (pd), e não incluem espera por autorização, aquisição de dados ou
  revisão jurídica.

## Visão geral e dependências

```text
V1 Baseline histórico (existente)
  └── V2 Motor de compatibilidade (implementado)
        └── V2.1 Base real para validação (bloqueada por evidência)
              └── V3 Inteligência de produto e avaliações (condicional)
                    └── V4 Modelo integrado e validação (condicional)
```

V3 só começa após a base e os testes V2.1 atenderem aos critérios de aceite.
V4 depende de dados vinculados e avaliação de representatividade; não é uma
promessa automática após V3. Cada etapa permanece condicional à evidência
produzida pela anterior.

## V1 — Baseline histórico

**Estado:** implementado no repositório como experimento e inferência histórica.

**Preservar**

- Dataset ModCloth da UCSD e documentação dos termos.
- Random Forest selecionada e baseline de regressão logística.
- Split e CV agrupados por usuário.
- Artefato `models/model.joblib`, `reports/metrics.json`, notebook e resultados
  publicados.
- Interface rotulada para esclarecer a origem ModCloth e o uso limitado das
  probabilidades.

**Critérios de conclusão / manutenção**

- Reexecutar os testes existentes sem mudar os números históricos por simples
  edição documental.
- Reproduzir métricas a partir da versão e configuração documentadas, quando
  houver reexecução intencional.
- Confirmar zero sobreposição de `user_id` entre treino e teste e nos folds.
- Preservar o artefato e resultados atuais como baseline imutável/versionado.

**Esforço incremental estimado:** 1–3 pd para manifesto/rastreabilidade e
versionamento inicial, além de eventual esforço de revisão dos dados/licença.

## V2 — Motor de compatibilidade

**Estado:** motor determinístico e integração básica com a interface
implementados. Política de conforto e recomendação permanecem bloqueadas até
existir evidência validada.

**Entregas**

1. Definir perfil por categoria e medidas corporais necessárias.
2. Definir schema de produto/variante com unidades, medidas completas e
   proveniência da tabela da fabricante.
3. Implementar cálculo puro e testável das diferenças entre medidas do corpo e
   da peça, com tratamento explícito de ausências.
4. Definir regras por categoria e preferência somente quando apoiadas por
   documentação da peça, especificação da fabricante ou validação empírica.
5. Se não existir evidência para interpretar a folga, mostrar diferenças sem
   classificar como “serve”, “apertada” ou “folgada”.
6. Separar visualmente o resultado determinístico do score do baseline V1.
7. Testar entradas incompletas, conversões de unidade, limites, categorias e
   variantes.

**Dependências:** decisões de domínio sobre categoria, regiões relevantes,
convenção para medidas da peça (circunferência vs. peça plana) e fontes aceitas
para tolerâncias. Preferências não devem ser traduzidas em centímetros arbitrários.

**Critérios objetivos de conclusão**

- Unidades e semântica de cada campo constam do schema e da UI.
- Testes cobrem cada cálculo/regra por categoria e casos ausentes/limite.
- Toda linha comparada identifica variante e origem das medidas.
- Resultado não chama diferença bruta de previsão; regras não suportadas retornam
  “sem avaliação” em vez de um rótulo fabricado.
- Nenhum campo ignorado é apresentado como fator de recomendação.
- Pipeline histórico e métricas V1 permanecem inalterados.

**Estimativa:** 8–15 pd (aprox. 2–3 semanas de uma pessoa), excluída pesquisa
externa para definir regras e coleta de dados de fabricante.

**Entrega realizada nesta implementação:** cálculo e normalização, validação de
circunferências, ausência explícita, comparação por tamanho, regras
configuráveis com proveniência/estado, interface e testes. Não foram adicionadas
regras de ajuste nem se declarou que a preferência foi avaliada. Para fechar a
parte de recomendação da V2 ainda faltam fontes de domínio e validação
específicas para categoria/produto; não há estimativa confiável antes dessa
pesquisa.

### V2.1 — base real de validação

**Estado:** parcial/bloqueada por insuficiência de fontes verificáveis.

Há um CSV com 16 medidas de uma camiseta em quatro tamanhos, além de validador,
testes e relatório. A página informa medidas aproximadas da peça, mas não
especifica suficientemente o protocolo; o peito é largura plana e não pode ser
comparado à circunferência corporal pelo motor. Resultado: zero comparações
reais válidas e apenas uma categoria. A amostra não é representativa.

**Critérios ainda pendentes:** obter aproximadamente 15–20 peças em múltiplas
categorias; confirmar medidas da peça, regiões, unidades e metodologia; obter
base/termos de uso adequados; validar pelo menos alguns casos com
circunferências compatíveis; registrar limitações e manter dados estimados
separados. Não adicionar peças ou valores não verificados para atingir a meta.

Relatório atual: [`reports/v2_1_validation.md`](./reports/v2_1_validation.md).
Não iniciar V3 antes de satisfazer esses critérios; V4 segue condicionado à
viabilidade de dados e rótulos.

## V3 — Inteligência de produto e avaliações

**Entregas**

1. Definir esquema para produto, variante, tamanho comprado, avaliação, origem,
   data, país/idioma e permissão/termos de uso.
2. Criar uma ingestão pequena e auditável, começando por dados fornecidos
   manualmente ou por fonte com permissão clara.
3. Extrair evidências sobre ajuste, elasticidade percebida, regiões e comprimento,
   mantendo texto original conforme permitido e proveniência.
4. Avaliar baseline transparente (regras/termos/TF-IDF) contra anotações humanas
   representativas; não assumir que notas são sentimentos anotados.
5. Agregar opiniões por produto/variante/tamanho com volume, divergência,
   recência e risco de viés.
6. Integrar sinais ao motor apenas após avaliação e explicar sua contribuição.

**Dependências:** V2, autorização/termos de dados, identidade estável de produto
e variante, e anotação ou estratégia validada de rótulos.

**Critérios objetivos de conclusão**

- Cada evidência é ligada ao produto correto e, quando conhecido, ao tamanho
  comprado; vínculos desconhecidos continuam marcados como desconhecidos.
- Relatório mede precisão/recall por tipo de evidência em amostra anotada,
  divergência e cobertura por produto.
- Notas ou heurísticas são identificadas como proxies, não como rótulos humanos.
- Dados sem direitos de uso ou sem associação confiável não entram na recomendação.
- UX distingue extração incerta de informação confirmada e preserva entrada manual.

**Estimativa:** 10–20 pd para um protótipo com fonte autorizada e escopo único;
licenciamento, negociação de dados e anotação podem ampliar significativamente
prazo e custo.

## V4 — Modelo integrado e validação

**Condição de início:** existência de dados suficientes, representativos e
relacionados entre pessoa, produto/variante, tamanho comprado e resultado de
ajuste, com proveniência e direitos de uso confirmados.

**Entregas**

- Comparar baseline V1, motor V2 e modelo novo em protocolo idêntico quando
  aplicável.
- Validar por consumidoras não vistas e conduzir análise separada por
  produto/marca/categoria/tamanho; incluir teste de marca ou produto não visto
  para medir generalização.
- Manter pré-processamento dentro do pipeline e evitar leakage temporal, de
  usuário, item, review ou variante.
- Reportar F1-macro, precisão/recall por classe, matriz de confusão, cobertura,
  calibração quando a saída probabilística for necessária, e intervalos/
  variação por grupos relevantes.
- Investigar falhas e comparar desempenho com motor determinístico.
- Validar com dados representativos do mercado brasileiro antes de qualquer
  alegação de eficácia nesse mercado.

**Critérios objetivos de conclusão**

1. Definição de rótulo e associação pessoa–produto–variante documentada e
   auditável.
2. Holdouts de usuário sem sobreposição; teste adicional de produto/marca não
   vistos, com regras de exclusão documentadas.
3. Métricas por grupo e por classe, análise de erro, baseline e incerteza
   publicados.
4. Calibração só declarada se testada fora do treino e útil para a métrica de
   probabilidade definida.
5. Critérios de desempenho acordados antes do treino e atendidos nos segmentos
   de lançamento; se não atendidos, manter o sistema em demonstração.
6. Revisão de privacidade, direitos, monitoramento e processo de atualização
   aprovados para a implantação pretendida.

**Estimativa:** 15–30 pd para protótipo de modelagem e avaliação após dados
prontos. Aquisição, anotação, validação de campo e governança são dependências
externas e podem dominar o cronograma.

## Fora do roadmap imediato

Scraping universal, aplicação móvel, serviços distribuídos, LLMs, visão
computacional para inferir composição/medidas, banco de dados ou coleta massiva
não são necessários para completar V2 e não devem ser adicionados sem problema
medido e autorização adequada.
