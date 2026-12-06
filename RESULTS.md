# Resultados experimentais — DDoSLab

**Projeto final · Segurança da Computação · UFPB**

**Equipe**

- Ivaldo Pureza Freire Júnior
- Diogo Soares Alves Barreto de Carvalho

Este documento registra duas campanhas reais do DDoSLab: a comparação de carga
de 30/11/2026 e os ataques de recurso de 06/12/2026. Os números foram medidos no
ambiente local de loopback descrito na seção 2. Eles não são valores esperados,
constantes do sistema ou simulações matemáticas. Os dados individuais completos
estão em [resultados_comparacao.json](resultados_comparacao.json) e
[resultados_ataques.json](resultados_ataques.json).

> **Nota de revisão:** a política atual exige múltiplos de 4. A comparação
> permite 4 ou 8 repetições por condição (4 é o padrão), e o protocolo de
> ataques usa 4 repetições. O processamento também passou a ser aleatório:
> 120–240 ms no perfil normal (média 180) e 900–1.500 ms no perfil caro
> (média 1.200). As tabelas abaixo preservam a campanha anterior, com 3
> repetições na carga, 2 nos ataques e pausas fixas; elas não foram medidas
> novamente depois dessas mudanças.

---

## 1. Resumo executivo

Foram comparadas quatro condições sob o mesmo cenário de carga:

1. **Sem proteção** — linha de base.
2. **Balde de fichas** — 2 req/s por cliente, capacidade 2.
3. **Janela fixa** — 2 requisições por janela fixa de 1 s.
4. **Janela deslizante** — no máximo 2 requisições em qualquer janela móvel de 1 s.

O protocolo executou **3 repetições por condição**, totalizando **12 execuções**.
A ordem das condições foi balanceada por rotação entre as repetições.

Principais observações *desta execução*:

- A linha de base teve **13,2% de sucesso legítimo em média**, com **249 falhas
  HTTP 503 por execução em média**.
- O balde de fichas teve **100,0% de sucesso legítimo nas três repetições** e
  **2,33 falhas 503 por execução em média**.
- A janela fixa teve média de **70,8%**, mas com **amplitude de 87,5 p.p.**
  (12,5% a 100,0%) e desvio padrão de **50,52 p.p.**
- A janela deslizante teve média de **95,8%**, com faixa de **87,5% a 100,0%**.
- As latências p50/p95 das requisições bem-sucedidas ficaram próximas de
  **180 ms em todas as condições**, sem diferença prática relevante.

Esses resultados são **locais, dependentes da máquina e de apenas três
repetições**. Não demonstram superioridade universal de nenhum algoritmo. Eles
são consistentes com as propriedades teóricas de suavização do balde de fichas
e com a possibilidade de rajadas na fronteira da janela fixa, mas não provam
causalidade universal.

Além da comparação de carga, a seção 9 registra os ataques de conexões lentas e
requisições caras. Neles, a conclusão central é que os três algoritmos de taxa,
isoladamente, não protegem contra conexões incompletas nem contra trabalho caro
em baixa taxa.

---

## 2. Ambiente e escopo

| Item | Valor |
| --- | --- |
| Sistema | Windows 11 Home Single Language, versão 10.0.26200, 64 bits |
| Processador | AMD Ryzen 5 5600H, 6 núcleos físicos / 12 threads |
| Python | 3.13.2 |
| Flask | 3.1.3 |
| Werkzeug | 3.1.8 |
| Servidor | servidor de desenvolvimento Flask, loopback `127.0.0.1:5000` |
| Data da coleta | 30/11/2026, início 12:27:36 e fim 12:30:43 (America/Fortaleza) |
| Persistência | em memória; nenhum banco de dados |

A comparação de carga foi coletada em 30/11/2026. Os ataques de recurso foram
coletados em 06/12/2026 no mesmo ambiente local.

O laboratório permaneceu restrito a `127.0.0.1`. Não houve tráfego para
terceiros, configuração de alvo externo ou aumento dos limites de segurança.

### Parâmetros simulados do gerador

Os parâmetros abaixo são **configuração do experimento**, não resultados
medidos:

| Parâmetro | Valor |
| --- | ---: |
| Cenário | Carga elevada |
| Clientes virtuais | 6 |
| Taxa alvo por cliente | 8 req/s |
| Duração nominal | 15 s |
| Volume máximo planejado | 720 requisições |
| Sonda legítima | 1 requisição/s |
| Concorrência do serviço | 4 |
| Processamento sintético | 180 ms |
| Taxa nominal de mitigação | 2 req/s por cliente |
| Capacidade imediata | 2 requisições |
| Janela de referência | 1 s |
| Limite por janela | 2 requisições |
| Intervalo entre execuções | 0,4 s |

O volume realmente enviado pode ser menor que o planejado porque cada cliente
virtual envia requisições sequencialmente e não compensa atrasos com rajadas.

---

## 3. Protocolo

- **Delineamento:** 4 condições × 3 repetições = 12 execuções.
- **Ordem balanceada:** a ordem das condições foi rotacionada a cada repetição
  para reduzir efeitos de aquecimento e de posição. A ordem observada foi:
  1. Sem proteção, balde, fixa, deslizante;
  2. Balde, fixa, deslizante, sem proteção;
  3. Fixa, deslizante, sem proteção, balde.
- **Mesmo cenário:** todas as execuções usaram 6 clientes virtuais, 8 req/s por
  cliente e 15 s de carga.
- **Mesma capacidade:** 4 vagas de processamento e pausa sintética de 180 ms.
- **Mesma sonda:** uma requisição legítima real por segundo, sob as mesmas
  condições de concorrência.
- **Mesma janela de medição:** cada execução tem 15 s nominais; as métricas são
  agregadas por execução e depois por condição.
- **Métrica principal:** taxa de sucesso da sonda legítima.
- **Métricas secundárias:** sucessos totais, HTTP 429, HTTP 503, p50, p95,
  amplitude e desvio padrão entre repetições.

A taxa nominal e a capacidade foram mantidas iguais entre os algoritmos. As
formas como cada algoritmo distribui as permissões no tempo **não** são iguais,
pois essa diferença faz parte do objeto de estudo.

---

## 4. Resultados agregados

As médias, faixas e desvios abaixo são calculados sobre **3 execuções por
condição**. `DP` é o desvio padrão amostral da taxa de sucesso legítimo entre
repetições.

| Condição | n | Sucesso legítimo (média) | Faixa | DP (p.p.) | Sucessos totais (média) | 429 (média) | 503 (média) | p50 leg. (ms) | p95 leg. (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sem proteção | 3 | 13,17% | 6,20–20,00% | 6,90 | 325,33 | 0,00 | 249,00 | 180,33 | 180,43 |
| Balde de fichas | 3 | 100,00% | 100,00–100,00% | 0,00 | 199,00 | 430,00 | 2,33 | 180,30 | 180,60 |
| Janela fixa | 3 | 70,83% | 12,50–100,00% | 50,52 | 138,00 | 461,67 | 65,33 | 180,30 | 180,53 |
| Janela deslizante | 3 | 95,83% | 87,50–100,00% | 7,22 | 178,67 | 455,00 | 12,00 | 180,30 | 180,70 |

### Leitura das métricas

- **Sucesso legítimo** é a proporção de respostas HTTP 200 da sonda entre as
  tentativas da sonda.
- **Sucessos totais** incluem clientes virtuais e sonda.
- **429** é a contagem de requisições recusadas pelo limitador por cliente.
- **503** é a contagem de requisições que encontraram a capacidade esgotada.
- **p50/p95** usam apenas respostas HTTP 200, medidas no servidor.
- As médias de contagem podem ser fracionárias porque agregam execuções.

> **Atenção:** a linha de base pode apresentar mais sucessos totais porque aceita
> mais carga, inclusive a carga que degrada o usuário legítimo. Uma mitigação
> pode reduzir o total de sucessos ao rejeitar tráfego com 429, mas preservar a
> sonda legítima. Por isso, a métrica principal desta avaliação é a taxa de
> sucesso legítimo, acompanhada das falhas 503 e da variabilidade.

---

## 5. Medições individuais

| # | Rep. | Condição | Sucesso legítimo | Sucessos | 429 | 503 | p50 (ms) | p95 (ms) | Duração (s) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | Sem proteção | 13,3% (2/15) | 322 | 0 | 248 | 180,2 | 180,5 | 15,0 |
| 2 | 1 | Balde de fichas | 100,0% (15/15) | 199 | 432 | 2 | 180,2 | 180,6 | 15,0 |
| 3 | 1 | Janela fixa | 100,0% (16/16) | 142 | 464 | 60 | 180,3 | 180,5 | 15,0 |
| 4 | 1 | Janela deslizante | 87,5% (14/16) | 175 | 458 | 13 | 180,4 | 180,6 | 15,0 |
| 5 | 2 | Balde de fichas | 100,0% (16/16) | 199 | 430 | 2 | 180,4 | 180,6 | 15,0 |
| 6 | 2 | Janela fixa | 100,0% (15/15) | 145 | 455 | 61 | 180,4 | 180,8 | 15,0 |
| 7 | 2 | Janela deslizante | 100,0% (16/16) | 184 | 450 | 9 | 180,3 | 180,5 | 15,0 |
| 8 | 2 | Sem proteção | 20,0% (3/15) | 327 | 0 | 249 | 180,6 | 180,6 | 15,0 |
| 9 | 3 | Janela fixa | 12,5% (2/16) | 127 | 466 | 75 | 180,2 | 180,3 | 15,0 |
| 10 | 3 | Janela deslizante | 100,0% (16/16) | 177 | 457 | 14 | 180,2 | 181,0 | 15,0 |
| 11 | 3 | Sem proteção | 6,2% (1/16) | 327 | 0 | 250 | 180,2 | 180,2 | 15,0 |
| 12 | 3 | Balde de fichas | 100,0% (16/16) | 199 | 428 | 3 | 180,3 | 180,6 | 15,0 |

A execução #9 é um outlier importante da janela fixa: apenas 2 das 16 sondas
legítimas foram atendidas e ocorreram 75 respostas 503. Esse valor não foi
removido. A alta dispersão da janela fixa é parte do resultado.

---

## 6. Discussão

### 6.1 Linha de base

Sem limitador, a carga dos clientes virtuais disputou as quatro vagas de
processamento com a sonda. O resultado médio foi de 13,17% de sucesso legítimo e
249 respostas 503 por execução. A pequena variação da taxa (6,2% a 20,0%) é
esperada porque cada execução tem apenas 15 ou 16 amostras da sonda: uma única
resposta muda a taxa em cerca de 6,7 p.p.

### 6.2 Balde de fichas

O balde manteve **100,0% de sucesso legítimo nas três repetições**. Ele também
apresentou a menor média de respostas 503 (2,33) e o maior número de sucessos
totais **entre as mitigações** (199,0), com cerca de 430 rejeições 429 por
execução.

O comportamento é consistente com a suavização esperada: cada cliente recebe
duas permissões iniciais e depois repõe fichas continuamente. Isso reduziu a
sincronização de rajadas entre clientes.

Isso **não significa** que o balde seja sempre superior. Ele foi favorecido
neste cenário local por sua suavização, mas pode ser menos adequado quando a
política precisa impor cotas rígidas por janela ou quando o custo de rejeições
precisas por período é mais importante.

### 6.3 Janela fixa

A janela fixa teve média de 70,83%, mas com **alta variabilidade**: 100% nas
duas primeiras repetições e 12,5% na terceira. O total de sucessos ficou entre
127 e 145, abaixo das demais mitigações, e as respostas 503 variaram de 60 a 75.

Uma explicação consistente com o desenho: as janelas são alinhadas ao relógio
global (`floor(now / 1 s)`), então todos os clientes renovam suas cotas no mesmo
instante. Isso pode sincronizar rajadas de até duas requisições por cliente
contra apenas quatro vagas de serviço. O balde e a janela deslizante mantêm
fases por cliente, menos sincronizadas.

O outlier não foi removido. Com apenas três repetições, não é possível
distinguir com segurança o efeito da fronteira de janela de outros efeitos de
agendamento.

### 6.4 Janela deslizante

A janela deslizante teve média de 95,83%, faixa de 87,5% a 100,0% e desvio de
7,22 p.p. Ela evitou a fronteira rígida da janela fixa, mas manteve um pouco mais
de rajada que o balde: a cada expiração dos instantes antigos, um cliente pode
receber duas permissões próximas. O resultado foi intermediário em sucessos
totais (178,67) e em respostas 503 (12,0).

### 6.5 Latência

As latências p50 e p95 ficaram em torno de 180 ms em todas as condições. Isso
não deve ser interpretado como equivalência geral de desempenho: as latências
são calculadas apenas para respostas 200 e o processamento sintético de 180 ms
domina o tempo medido. O indicador mais sensível à indisponibilidade neste
experimento foi a taxa de sucesso legítimo e a contagem de respostas 503.

### 6.6 Variabilidade

| Condição | Amplitude da taxa legítima | DP amostral |
| --- | ---: | ---: |
| Sem proteção | 13,8 p.p. | 6,90 p.p. |
| Balde de fichas | 0,0 p.p. | 0,00 p.p. |
| Janela fixa | 87,5 p.p. | 50,52 p.p. |
| Janela deslizante | 12,5 p.p. | 7,22 p.p. |

A janela fixa apresentou a maior instabilidade. O balde foi o mais estável nesta
amostra, mas três repetições são insuficientes para uma conclusão estatística
forte.

---

## 7. Limitações da interpretação

1. **Amostra pequena:** três repetições por condição e 15–16 amostras da sonda
   por execução. A taxa legítima é quantizada em incrementos de
   aproximadamente 6,25–6,67 p.p.
2. **Uma única máquina:** resultados dependem de CPU, agendamento, sistema
   operacional e processos em segundo plano.
3. **Loopback:** não há latência WAN, perda de pacotes, NAT, firewall ou
   clientes realmente distribuídos.
4. **Processamento sintético:** os 180 ms são uma pausa, não uma medida de
   consumo real de CPU, memória ou disco.
5. **Servidor de desenvolvimento:** o Flask/Werkzeug não é um servidor de
   produção; a concorrência e o agendamento influenciam os resultados.
6. **Uma carga específica:** apenas o cenário “Carga elevada” foi usado nesta
   coleta. Outros volumes, taxas e padrões de chegada podem produzir resultados
   diferentes.
7. **Sem inferência estatística formal:** não foram calculados intervalos de
   confiança, testes de hipótese ou tamanho de efeito. A análise é descritiva.
8. **Ordem balanceada não elimina todos os vieses:** aquecimento, deriva do
   sistema e correlação temporal podem permanecer.

---

## 8. Conclusões

Para o cenário local e a amostra observada:

- Todas as três mitigações melhoraram a disponibilidade percebida pela sonda
  legítima em relação à linha de base.
- O balde de fichas apresentou o melhor resultado **nesta execução**, com 100%
  de sucesso legítimo e baixa variabilidade; isso é uma observação local, não
  uma garantia de superioridade.
- A janela fixa, com fronteiras globais, mostrou maior risco de rajadas
  sincronizadas e alta variabilidade, inclusive um outlier de 12,5%.
- A janela deslizante evitou a fronteira rígida e ficou próxima do balde, mas
  manteve maior variabilidade que ele nesta amostra.
- A latência p95 não diferenciou bem as condições porque o processamento
  sintético de 180 ms domina as respostas bem-sucedidas.

A conclusão academicamente defensável é que **a escolha do algoritmo depende do
padrão de tráfego, do custo de rejeição, da necessidade de precisão temporal e
das características do servidor**. Nenhum dos três algoritmos deve ser
apresentado como solução universal contra DDoS.

---

## 9. Ataques de recurso (campanha histórica)

Esta seção registra a campanha de ataques de recurso executada em 06/12/2026,
com 2 repetições por condição/estado. A política atual usa 4 repetições; as
tabelas foram preservadas como registro da coleta original. Os dados brutos
estão em [resultados_ataques.json](resultados_ataques.json). Os ataques usam
somente soquetes e endereços de loopback do laboratório.

### 9.1 Método

**Ataque lento:**

- 4 clientes, 2 conexões simultâneas por cliente;
- cabeçalhos parciais enviados a cada 0,5 s;
- retenção de 3 s por conexão;
- duração de 10 s, até 24 tentativas planejadas;
- 4 condições de limitação × 2 estados de defesa × 2 repetições = 16 execuções;
- defesa desligada: sem tempo limite de 1,5 s e sem limite por cliente; permanece
  apenas o tempo limite de segurança de 12 s;
- defesa ligada: tempo limite de 1,5 s, 1 conexão lenta por cliente e bloqueio do
  serviço quando 6 conexões lentas estão ativas.

**Requisição cara:**

- 6 clientes, 1 requisição por segundo por cliente;
- na campanha histórica, cada requisição usava o perfil `caro` com pausa fixa
  de 1.200 ms; a versão atual usa 900–1.500 ms, com média de 1.200 ms;
- duração de 10 s;
- 4 condições × 2 repetições = 8 execuções;
- os algoritmos de taxa continuam configurados em 2 req/s.

Esses parâmetros são **configuração do gerador**, não resultados.

### 9.2 Ataque lento — agregado

| Condição | Defesa | n | Sucesso legítimo | Falhas legítimas | Conexões lentas | Expiradas | Rejeitadas | Bloqueios | p95 legítimo |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sem proteção | Sem | 2 | 15,00% | 8,50 | 24,00 | 0,00 | 0,00 | 8,50 | 180,6 ms |
| Sem proteção | Com | 2 | 81,80% | 2,00 | 32,00 | 12,00 | 16,00 | 2,00 | 180,6 ms |
| Balde de fichas | Sem | 2 | 31,85% | 7,50 | 24,00 | 0,00 | 0,00 | 7,50 | 180,7 ms |
| Balde de fichas | Com | 2 | 81,80% | 2,00 | 32,00 | 12,00 | 16,00 | 2,00 | 180,6 ms |
| Janela fixa | Sem | 2 | 27,30% | 8,00 | 24,00 | 0,00 | 0,00 | 8,00 | 180,4 ms |
| Janela fixa | Com | 2 | 90,90% | 1,00 | 32,00 | 12,00 | 16,00 | 1,00 | 180,8 ms |
| Janela deslizante | Sem | 2 | 23,65% | 8,00 | 24,00 | 0,00 | 0,00 | 8,00 | 180,5 ms |
| Janela deslizante | Com | 2 | 81,80% | 2,00 | 32,00 | 12,00 | 16,00 | 2,00 | 180,6 ms |

Sem a defesa, a média de sucesso legítimo ficou entre **15,0% e 31,9%**. Com a
defesa, ficou entre **81,8% e 90,9%**. O número de bloqueios de serviço caiu de
**7,5–8,5** para **1–2** por execução. As conexões expiradas (12) e rejeitadas
por cliente (16) aparecem somente com a defesa ativa; o gerador tenta reconectar
quando o servidor encerra a conexão, por isso o total detectado aumenta de 24
para 32.

Os três algoritmos de taxa não foram acionados para as conexões lentas, porque
essas conexões nunca completam os cabeçalhos HTTP. As diferenças entre as
condições são variação experimental, não uma vantagem de algoritmo.

![Ataque lento: comparação com e sem defesa de conexão](captura-ataque-lento.png)

*Captura da campanha histórica, com 2 repetições por estado.*

### 9.3 Ataque lento — execuções individuais

| # | Rep. | Condição | Defesa | Sucesso legítimo | Falhas legítimas | 503 | Conexões lentas | Expiradas | Rejeitadas | Bloqueios |
| ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | Sem proteção | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 2 | 1 | Sem proteção | Sem | 20,0% (2/10) | 8 | 8 | 24 | 0 | 0 | 8 |
| 3 | 1 | Balde de fichas | Sem | 36,4% (4/11) | 7 | 7 | 24 | 0 | 0 | 7 |
| 4 | 1 | Balde de fichas | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 5 | 1 | Janela fixa | Com | 100,0% (11/11) | 0 | 0 | 32 | 12 | 16 | 0 |
| 6 | 1 | Janela fixa | Sem | 27,3% (3/11) | 8 | 8 | 24 | 0 | 0 | 8 |
| 7 | 1 | Janela deslizante | Sem | 27,3% (3/11) | 8 | 8 | 24 | 0 | 0 | 8 |
| 8 | 1 | Janela deslizante | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 9 | 2 | Balde de fichas | Sem | 27,3% (3/11) | 8 | 8 | 24 | 0 | 0 | 8 |
| 10 | 2 | Balde de fichas | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 11 | 2 | Janela fixa | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 12 | 2 | Janela fixa | Sem | 27,3% (3/11) | 8 | 8 | 24 | 0 | 0 | 8 |
| 13 | 2 | Janela deslizante | Sem | 20,0% (2/10) | 8 | 8 | 24 | 0 | 0 | 8 |
| 14 | 2 | Janela deslizante | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 15 | 2 | Sem proteção | Com | 81,8% (9/11) | 2 | 2 | 32 | 12 | 16 | 2 |
| 16 | 2 | Sem proteção | Sem | 10,0% (1/10) | 9 | 9 | 24 | 0 | 0 | 9 |

### 9.4 Requisição cara — agregado

| Condição | n | Sucesso legítimo | Falhas legítimas | Sucessos caros | 429 | 503 | p95 caro | p95 legítimo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sem proteção | 2 | 9,55% | 9,50 | 36,00 | 0,00 | 29,50 | 1200,6 ms | 180,2 ms |
| Balde de fichas | 2 | 10,00% | 9,00 | 36,00 | 0,00 | 29,00 | 1200,8 ms | 180,3 ms |
| Janela fixa | 2 | 9,10% | 10,00 | 36,00 | 0,00 | 30,00 | 1200,6 ms | 180,1 ms |
| Janela deslizante | 2 | 9,55% | 9,50 | 36,00 | 0,00 | 29,50 | 1200,6 ms | 180,3 ms |

Todas as condições ficaram em **9,1%–10,0%** de sucesso legítimo. O p95 das
requisições caras ficou em **1.200,6–1.200,8 ms**, contra o piso de 180 ms do
perfil normal. Houve **29–30 falhas 503** por execução e **zero rejeições 429**.
O ataque não ultrapassou 2 req/s por cliente; portanto, o limitador de taxa não
tinha motivo para rejeitar as requisições caras.

### 9.5 Requisição cara — execuções individuais

| # | Rep. | Condição | Sucesso legítimo | Sucessos caros | 429 | 503 | p95 caro | p95 legítimo |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | Sem proteção | 10,0% (1/10) | 36 | 0 | 29 | 1200,6 ms | 180,2 ms |
| 2 | 1 | Balde de fichas | 10,0% (1/10) | 36 | 0 | 29 | 1200,9 ms | 180,2 ms |
| 3 | 1 | Janela fixa | 9,1% (1/11) | 36 | 0 | 30 | 1200,6 ms | 180,1 ms |
| 4 | 1 | Janela deslizante | 9,1% (1/11) | 36 | 0 | 30 | 1200,6 ms | 180,6 ms |
| 5 | 2 | Balde de fichas | 10,0% (1/10) | 36 | 0 | 29 | 1200,6 ms | 180,5 ms |
| 6 | 2 | Janela fixa | 9,1% (1/11) | 36 | 0 | 30 | 1200,6 ms | 180,1 ms |
| 7 | 2 | Janela deslizante | 10,0% (1/10) | 36 | 0 | 29 | 1200,6 ms | 180,1 ms |
| 8 | 2 | Sem proteção | 9,1% (1/11) | 36 | 0 | 30 | 1200,6 ms | 180,2 ms |

### 9.6 Conclusões dos ataques

- O ataque lento **não é visto** pelos limitadores HTTP porque as requisições
  nunca ficam completas. Os três algoritmos apresentaram resultados semelhantes,
  como esperado.
- A defesa de tempo limite + limite de conexões por cliente elevou o sucesso
  legítimo para cerca de **82%–91%** e reduziu os bloqueios de serviço. Ela não
  eliminou todas as falhas observadas.
- O ataque de requisição cara **não gerou 429** e degradou a sonda para
  **9%–10%**, com p95 de 1,2 s. Limitar a taxa não é suficiente quando o custo
  por requisição é alto.
- Para esse segundo caso, seriam necessários tempo limite de processamento, cotas de
  trabalho, isolamento de conjuntos de processamento ou priorização. Esses mecanismos são trabalhos
  futuros e não foram implementados para não descaracterizar o ataque.
- A conclusão não é que um algoritmo de taxa seja inútil: ele resolve o
  problema para o qual foi projetado. A conclusão é que ele não cobre todas as
  formas de indisponibilidade.

### 9.7 Limitações dos ataques

- Nesta campanha, cada protocolo tem 2 repetições e 10 s por execução; a amostra
  é descritiva.
- O ataque lento usa endereços de loopback distintos; não há botnet real.
- A defesa por cliente depende do IP de origem observado no soquete.
- O custo de 1,2 s é uma pausa sintética, não consumo real de CPU ou memória.
- O painel de monitoramento não é incluído nas vagas de conexão lentas; isso
  preserva a observabilidade, mas não representa todos os caminhos de produção.
- A interface é local, sem autenticação e sem persistência.

---

## 10. Como reproduzir

1. Inicie o servidor:

   ```bash
   python app.py
   ```

2. Abra `http://127.0.0.1:5000`.
3. Selecione o cenário **Carga elevada**.
4. No cartão **Comparação automatizada entre mitigações**, selecione
   **4 repetições** e clique em **Iniciar comparação**.
5. Aguarde as 16 execuções (cerca de 4 minutos).
6. Consulte o agregado, o gráfico, as execuções individuais e o painel.
7. Para os ataques, escolha **Ataque lento** ou **Requisição cara** no cartão
   **Conexões lentas e requisições caras** e clique em **Iniciar ataques**. O
   protocolo usa 4 repetições, com 32 execuções no ataque lento e 16 na
   requisição cara. O processamento atual é aleatório: 120–240 ms no perfil
   normal e 900–1.500 ms no perfil caro.
8. Para conferir os testes:

   ```bash
   python -m pytest
   ```

Os dados brutos da comparação de carga estão em
[resultados_comparacao.json](resultados_comparacao.json), e os dos ataques em
[resultados_ataques.json](resultados_ataques.json). A interpretação pode variar
em outra máquina ou em outra janela de execução; os resultados não devem ser
transplantados como constantes.
