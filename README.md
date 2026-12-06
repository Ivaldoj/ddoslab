# DDoSLab

**Laboratório educacional de indisponibilidade HTTP, limitação de taxa e defesa de conexão**

Projeto final da disciplina **Segurança da Computação** da
**Universidade Federal da Paraíba (UFPB)**.

**Equipe**

- Ivaldo Pureza Freire Júnior
- Diogo Soares Alves Barreto de Carvalho

## Prévia do painel

![Painel do DDoSLab com resultados do ataque de requisição cara](captura-painel.png)

*Captura da campanha histórica, com 2 repetições no ataque. A política atual usa
4 repetições.*

---

## 1. Objetivo e escopo

O DDoSLab é um laboratório local para observar, medir e comparar a
disponibilidade de um serviço HTTP sob carga controlada. A versão final inclui:

- servidor HTTP funcional com capacidade de processamento intencionalmente
  limitada;
- interface de usuário legítimo com medição real pelo navegador;
- clientes virtuais que enviam requisições HTTP reais em loopback;
- três algoritmos reais de limitação de taxa por cliente;
- execução manual e protocolo comparativo automatizado com repetições;
- ataques locais de conexões lentas e requisições caras;
- defesa de conexão com tempo limite de cabeçalhos e limite de conexões por cliente;
- métricas medidas de sucesso, rejeição, falha de disponibilidade e latência;
- agregação por condição, dispersão entre repetições e dados individuais;
- documentação metodológica e resultados experimentais.

O foco é **demonstrar e medir**, não simular resultados. As configurações do
gerador de carga — quantidade de clientes, taxa, duração, volume planejado e
processamento sintético — são exibidas separadamente das métricas coletadas.

> **Escopo ético e de segurança:** o laboratório escuta apenas em
> `127.0.0.1` e sempre envia tráfego para o próprio servidor local. Não existe
> campo de alvo, host, IP ou URL externa. Os cenários têm limites rígidos de
> concorrência, volume e duração definidos no servidor. O projeto não deve ser
> adaptado para atingir sistemas de terceiros.

---

## 2. O que foi entregue

- Servidor Flask local com quatro vagas de processamento e pausa sintética
  aleatória de 120–240 ms (média de 180 ms).
- Três cenários fixos de carga: moderada, elevada e pico controlado.
- Limitador real por cliente com três algoritmos:
  - balde de fichas;
  - janela fixa;
  - janela deslizante por registro de instantes.
- Seleção do algoritmo antes da execução manual.
- Protocolo comparativo automatizado com linha de base, três mitigações e
  repetições balanceadas por rotação.
- Comparação de sucesso legítimo, sucessos totais, 429, 503, p50, p95,
  variabilidade e medições individuais.
- Gráficos em canvas, tabela agregada e tabela de execuções individuais.
- Controles de iniciar, parar e reiniciar, tanto para execução manual quanto
  para o protocolo automatizado e para os ataques de recurso.
- Servidor HTTP instrumentado com detecção de conexões lentas e tempo limite.
- Ataque lento com conexões parciais reais e defesa configurável por cliente.
- Ataque de requisição cara com processamento aleatório entre 900 e 1.500 ms
  (média de 1.200 ms).
- Testes automatizados, incluindo integração com servidor HTTP real.
- Resultados experimentais reais em [RESULTS.md](RESULTS.md), dados brutos de
  carga em [resultados_comparacao.json](resultados_comparacao.json) e dados
  brutos de ataques em [resultados_ataques.json](resultados_ataques.json).

A execução de referência foi feita em 30/11/2026 e está documentada em
`RESULTS.md`. Os ataques de recurso foram medidos em 06/12/2026. Os números
variam entre máquinas e execuções.

---

## 3. Como executar

### Requisitos

- Python 3.11 ou superior (validado com Python 3.13).
- Flask 3.x.
- pytest para os testes.
- Nenhum banco de dados, autenticação, serviço externo ou dependência de
  front-end.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

### Linux ou macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Abra o painel em:

```text
http://127.0.0.1:5000
```

Mantenha o terminal aberto durante a apresentação. Para encerrar o servidor,
use `Ctrl+C`.

### Testes

```bash
python -m pytest
```

A suíte tem 58 testes e cobre os três algoritmos, a agregação estatística, a
ordem balanceada, as rotas, a capacidade, a defesa de conexões e três fluxos de
integração com servidor HTTP real em porta livre do loopback.

---

## 4. Roteiro de demonstração

### 4.1 Execução manual

1. Abra o painel em `http://127.0.0.1:5000`.
2. Selecione o cenário **Carga elevada**.
3. Deixe **Proteção por cliente** desligada e clique em
   **Iniciar experimento**.
4. Durante os 15 segundos, clique em **Acessar o serviço agora** e observe as
   respostas 200/429/503 e a latência medida pelo navegador.
5. Ao terminar, ligue a proteção, escolha um algoritmo no seletor e clique em
   **Iniciar experimento** novamente.
6. A seção **Comparação manual: com e sem proteção** usa a execução manual mais
   recente de cada configuração. Ela não é preenchida por execuções
   automatizadas.
7. Use **Parar** para encerrar uma execução preservando os dados. Use
   **Reiniciar laboratório** apenas quando quiser apagar tudo.

O algoritmo só fica selecionável quando a proteção está ligada. A escolha é
feita antes da execução e fica bloqueada durante a carga para preservar a
comparação.

### 4.2 Comparação automatizada

1. Selecione o cenário desejado na seção de configuração.
2. No cartão **Comparação automatizada entre mitigações**, escolha **4** ou
   **8 repetições por condição** (4 é o padrão).
3. Clique em **Iniciar comparação**.
4. O protocolo executa, em sequência:
   - sem proteção;
   - balde de fichas;
   - janela fixa;
   - janela deslizante.

   A ordem é rotacionada entre repetições.
5. Acompanhe a condição atual, a repetição e o progresso. O botão
   **Parar comparação** interrompe o lote e preserva resultados parciais.
6. Ao final, leia:
   - cartões agregados por condição;
   - gráfico de taxa de sucesso legítimo com faixa mínima/máxima;
   - tabela agregada com variabilidade;
   - tabela de execuções individuais.

4 repetições produzem 16 execuções. No cenário **Carga elevada**, a estimativa
é de cerca de 4 minutos e 6 segundos, incluindo os intervalos entre execuções.
8 repetições produzem 32 execuções e cerca de 8 minutos e 12 segundos.

> Iniciar uma nova comparação reinicia as métricas correntes e a comparação
> manual anterior. Os resultados automatizados da execução anterior também são
> substituídos. O botão **Reiniciar laboratório** apaga as métricas, a
> comparação manual e a comparação automatizada. Para manter os resultados, não
> o utilize durante a apresentação.

### 4.3 Ataques de recurso

1. No cartão **Conexões lentas e requisições caras**, escolha o tipo de ataque.
2. Para o **ataque lento**, o protocolo executa automaticamente as quatro
   condições com a defesa de conexão desligada e ligada, em quatro repetições:
   são 32 execuções, com estimativa de cerca de 5 minutos e 36 segundos.
3. Para a **requisição cara**, são quatro condições em quatro repetições:
   16 execuções, com estimativa de cerca de 2 minutos e 48 segundos.
4. Clique em **Iniciar ataques**. O botão **Parar ataques** interrompe o lote e
   mantém dados parciais.
5. Ao final, leia a síntese, a tabela agregada por condição e a tabela de
   execuções individuais.

O ataque lento permite comparar o problema e a solução no mesmo protocolo:
sem a defesa, as conexões parciais ocupam as vagas de conexão e o serviço
responde 503; com tempo limite e limite por cliente, as conexões são encerradas e a
sonda legítima volta a ser atendida. A requisição cara mostra o limite dos
algoritmos de taxa: mesmo sem 429, cada requisição mantém uma vaga de
processamento por 900–1.500 ms, degradando a experiência legítima.

> Iniciar um protocolo de ataque reinicia as métricas correntes e a comparação
> manual anterior.

---

## 5. Arquitetura

```text
┌──────────────────────────── Navegador ────────────────────────────┐
│  painel HTML/CSS/JS          botão de usuário legítimo            │
└───────────────┬──────────────────────────────┬────────────────────┘
                │ /api/estado (polling 1 s)    │ /api/servico
                ▼                              ▼
┌──────────────── Servidor HTTP instrumentado 127.0.0.1:5000 ───────┐
│  ConnectionGuard: conexões lentas, tempo limite e limite por cliente   │
│  /api/experimento/iniciar | parar                                 │
│  /api/comparacao/iniciar | parar                                  │
│  /api/ataques/iniciar | parar                                     │
│  /api/servico ──► RateLimiterRegistry ──► ServiceCapacity (4)     │
│                       │                         │                 │
│                       └──────────► MetricsStore ◄──┘             │
│  ComparisonRunner / AttackRunner ──► ExperimentManager            │
│  ExperimentManager ──► clientes, sonda, slowloris e requisição cara│
└────────────────────────────────────────────────────────────────────┘
          ▲                                      ▲
          │ HTTP real em loopback                │ HTTP real em loopback
          │                                      │
   clientes virtuais e slowloris          sonda legítima automática
```

### Módulos

| Arquivo | Responsabilidade |
| --- | --- |
| `app.py` | Ponto de entrada e execução do servidor. |
| `ddoslab/__init__.py` | Fábrica Flask, injeção de dependências e cabeçalhos de segurança. |
| `ddoslab/config.py` | Cenários, algoritmos, condições, ataques e limites fixos. |
| `ddoslab/capacity.py` | Semáforo de capacidade e processamento sintético aleatório. |
| `ddoslab/connection_guard.py` | Defesa de conexões lentas, tempo limite e limite por cliente. |
| `ddoslab/server.py` | Servidor HTTP instrumentado e leitura de cabeçalhos parciais. |
| `ddoslab/rate_limit.py` | Balde de fichas, janela fixa, janela deslizante e registro por cliente. |
| `ddoslab/metrics.py` | Agregação thread-safe, percentis e série temporal. |
| `ddoslab/experiment.py` | Execução individual, clientes virtuais, slowloris, requisição cara, sonda e resumo. |
| `ddoslab/comparison.py` | Ordem balanceada, repetições, agregação e variabilidade. |
| `ddoslab/attack.py` | Protocolo dos ataques nas quatro condições e defesa de conexão. |
| `ddoslab/web.py` | Rotas HTML e API. |
| `ddoslab/templates/index.html` | Painel em pt-BR. |
| `ddoslab/static/css/estilo.css` | Estilo responsivo. |
| `ddoslab/static/js/painel.js` | Polling, controles, gráficos e tabelas. |
| `tests/` | Testes unitários e de integração. |

---

## 6. Algoritmos de mitigação

### 6.1 Parâmetros equivalentes

Para tornar a comparação justa, os três algoritmos usam:

- **taxa nominal:** 2 requisições por segundo por cliente;
- **capacidade imediata:** 2 requisições;
- **janela de referência:** 1 segundo;
- **limite por janela:** 2 requisições;
- **mesma concorrência do serviço:** 4 vagas;
- **mesmo processamento sintético:** 120–240 ms, com média de 180 ms;
- **mesma sonda legítima:** 1 requisição por segundo;
- **mesmo cenário, duração e volume máximo**.

A forma de distribuir as permissões no tempo é intencionalmente diferente,
porque é justamente o comportamento que está sendo avaliado.

### 6.2 Balde de fichas

**Funcionamento:** cada cliente possui um saldo de fichas. A taxa nominal
adiciona fichas continuamente e a capacidade limita o saldo máximo. Uma
requisição só é aceita se houver uma ficha.

**Vantagens:**

- suaviza a taxa ao longo do tempo;
- permite uma rajada curta controlada;
- usa memória O(1) por cliente;
- costuma preservar melhor a capacidade em cargas com chegadas irregulares.

**Desvantagens:**

- exige um relógio monotônico para repor fichas;
- a rajada inicial pode afetar a concorrência;
- não impõe uma cota rígida por janela de calendário.

**Aplicabilidade:** APIs com limite contínuo e necessidade de absorver rajadas
curtas sem degradar o serviço.

### 6.3 Janela fixa

**Funcionamento:** o tempo é dividido em janelas fixas de 1 segundo alinhadas ao
relógio. Cada cliente pode realizar até duas requisições por janela; o contador
é reiniciado na janela seguinte.

**Vantagens:**

- implementação simples e previsível;
- estado O(1) por cliente;
- fácil de comunicar e operar;
- adequada a cotas administrativas por período.

**Desvantagens:**

- sofre rajadas na fronteira entre janelas;
- no laboratório, o alinhamento global das janelas sincroniza os clientes;
- pode gerar mais 503 quando a rajada coincide com a capacidade limitada.

**Aplicabilidade:** proteções simples, cotas de baixo custo e cenários em que a
simplicidade importa mais que a precisão na fronteira.

### 6.4 Janela deslizante por registro

**Funcionamento:** cada cliente mantém os instantes das requisições aceitas. Uma
nova requisição só entra se houver menos de duas dentro da janela móvel de 1 s.
Os instantes antigos são descartados.

**Vantagens:**

- elimina a rajada de fronteira da janela fixa;
- limita com precisão qualquer janela móvel de 1 s;
- mantém a taxa observada próxima do limite em qualquer instante.

**Desvantagens:**

- usa memória proporcional ao limite da janela por cliente;
- inserções e remoções têm custo adicional;
- ainda permite duas permissões próximas quando instantes antigos expiram.

**Aplicabilidade:** APIs sensíveis a rajadas e contextos em que a precisão
temporal compensa o custo de memória.

---

## 7. Ataques de recurso

Esta extensão cobre duas falhas que não são resolvidas apenas por limite de
taxa: conexões lentas e requisições caras. Os ataques são geradores locais,
executados somente contra `127.0.0.1`, com volumes fixos e finalidade
educacional.

### 7.1 Ataque lento com cabeçalhos parciais

**Gerador:** 4 clientes, 2 conexões simultâneas por cliente, cabeçalhos parciais
enviados a cada 0,5 s, retenção de 3 s e duração de 10 s. São até 24 tentativas
de conexão por execução. Os clientes usam endereços de origem distintos do
loopback para representar clientes diferentes.

**Como funciona:** cada conexão envia a linha de requisição e parte dos
cabeçalhos, mas não termina o bloco de cabeçalhos. Essas conexões não chegam ao
manipulador do Flask; elas ocupam a capacidade de conexões do laboratório.

**Defesa:** o `ConnectionGuard` classifica uma conexão como lenta após 150 ms
sem cabeçalhos completos. Com a defesa ativa:

- tempo limite de cabeçalhos de **1,5 s**;
- no máximo **1 conexão lenta por cliente**;
- limite de segurança de **24 conexões lentas** no total;
- **6 conexões lentas** já bloqueiam novas requisições ao serviço;
- o painel e as rotas de monitoramento continuam acessíveis.

**Protocolo:** as quatro condições são executadas com a defesa desligada e
ligada, em 4 repetições. Isso produz 32 execuções e mostra o problema e a
solução na mesma tabela.

Resultado da campanha histórica (2 repetições por estado): o sucesso legítimo
ficou entre **15,0% e 31,9%** sem defesa e entre **81,8% e 90,9%** com defesa.
Sem defesa, as conexões lentas bloquearam de 7,5 a 8,5 requisições de serviço
por execução; com defesa, os bloqueios caíram para 1 a 2 e ocorreram 12
expirações e 16 rejeições por execução. A política atual usa 4 repetições por
estado; a análise completa está em [RESULTS.md](RESULTS.md).

![Resultados do ataque lento com e sem defesa](captura-ataque-lento.png)

*Captura da campanha histórica, com 2 repetições por estado.*

Na campanha histórica, a latência p95 legítima permaneceu próxima de 180 ms
quando a sonda conseguiu ser atendida. O ataque não é detectado pelos três
algoritmos de taxa porque as requisições não chegam a ser processadas como
requisições HTTP completas.

### 7.2 Requisição cara

**Gerador:** 6 clientes, 1 requisição por segundo por cliente, duração de 10 s.
Cada requisição usa o perfil `caro` e ocupa uma vaga por um tempo aleatório entre
**900 e 1.500 ms**, com média de **1.200 ms**, contra 120–240 ms do perfil
normal.

**Protocolo:** as quatro condições são executadas em 4 repetições, totalizando
16 execuções.

**Resultado da campanha histórica (2 repetições por condição):** as quatro
condições ficaram entre **9,1% e 10,0%** de sucesso legítimo. O p95 das
requisições caras ficou em **1.200,6–1.200,8 ms** porque o processamento ainda
era fixo; com a distribuição atual de 900–1.500 ms, o p95 deve ficar próximo do
limite superior. Houve **29,0–30,0 falhas 503 por execução** e **zero rejeições
429**. O limite de taxa de 2 req/s não é acionado porque o ataque usa taxa
baixa; o custo está na duração de cada requisição. A política atual usa 4
repetições.

Esse experimento evidencia que limitar a taxa não protege automaticamente
contra perda de processamento. Seriam necessários mecanismos adicionais, como
tempo limite de processamento, cotas de trabalho, isolamento de conjuntos de processamento, priorização
ou limites de concorrência por perfil. Esses mecanismos não foram implementados
nesta versão para manter o escopo controlado e não mascarar o ataque.

### 7.3 O que esta extensão demonstra

- A limitação de taxa de aplicação não vê conexões que nunca completam cabeçalhos.
- Tempo limite de conexão e limite de conexões por cliente resolvem o slowloris
  dentro do modelo local.
- Requisições caras em baixa taxa podem esgotar processamento sem gerar 429.
- Métricas de conexão e métricas HTTP precisam ser observadas em conjunto.
- A defesa de conexão é independente do algoritmo de taxa; ela deve ser
  combinada com limites de aplicação, não substituí-los.

> **Limite de escopo:** o gerador usa soquetes locais e endereços de loopback.
> Não é uma ferramenta de ataque e não deve ser adaptado para alvos externos.

Os dados completos dos dois protocolos estão em
[resultados_ataques.json](resultados_ataques.json).

---

## 8. Protocolo experimental

O protocolo é executado pelo `ComparisonRunner`, no próprio servidor, sem
dependências externas.

### Condições

1. **Sem proteção** — referência.
2. **Balde de fichas**.
3. **Janela fixa**.
4. **Janela deslizante**.

### Repetições e ordem

- 4 ou 8 repetições por condição (4 é o padrão).
- Total de 16 ou 32 execuções.
- A ordem das condições rotaciona a cada repetição:
  - repetição 1: sem proteção, balde, fixa, deslizante;
  - repetição 2: balde, fixa, deslizante, sem proteção;
  - repetição 3: fixa, deslizante, sem proteção, balde;
  - repetição 4: deslizante, sem proteção, balde, fixa;
  - as repetições 5 a 8 repetem o ciclo.
- Intervalo de 0,4 s entre execuções.
- Cada execução reinicia métricas e estado dos limitadores.
- O protocolo rejeita iniciar durante uma execução manual ou outra comparação.

### Critérios de medição

- uma sonda legítima real faz uma requisição por segundo;
- clientes virtuais enviam requisições reais em loopback;
- latência é medida no servidor para respostas 200;
- 429 e 503 são contados por execução;
- a agregação usa média, mínimo, máximo, amplitude e desvio padrão amostral
  entre repetições;
- as execuções individuais permanecem visíveis e auditáveis.

### O que é simulado e o que é medido

| Elemento | Natureza |
| --- | --- |
| Quantidade de clientes virtuais | Configuração simulada |
| Taxa alvo por cliente | Configuração simulada |
| Duração e volume planejado | Configuração simulada |
| Pausa de 120–240 ms | Processamento sintético aleatório configurado |
| Requisições HTTP, latências e status | Medidos |
| Taxa de sucesso da sonda | Medida |
| 429, 503 e falhas de transporte | Medidos |
| Repetições e dispersão | Calculados a partir das medições |

Os resultados completos da execução de referência estão em
[RESULTS.md](RESULTS.md).

---

## 9. Resultados medidos

Resumo da campanha histórica: cenário **Carga elevada**, 3 repetições por
condição, 12 execuções, 30/11/2026. A política atual do protocolo usa
múltiplos de 4 (4 por padrão e 8 como opção) e processamento aleatório de
120–240 ms; as tabelas abaixo foram preservadas como registro da coleta
anterior, que usava pausa fixa de 180 ms.

| Condição | Sucesso legítimo (média) | Faixa | DP (p.p.) | 503 (média) |
| --- | ---: | ---: | ---: | ---: |
| Sem proteção | 13,17% | 6,20–20,00% | 6,90 | 249,00 |
| Balde de fichas | 100,00% | 100,00–100,00% | 0,00 | 2,33 |
| Janela fixa | 70,83% | 12,50–100,00% | 50,52 | 65,33 |
| Janela deslizante | 95,83% | 87,50–100,00% | 7,22 | 12,00 |

**Leitura responsável:** esses valores são locais e descritivos. O balde de
fichas teve o melhor resultado nesta amostra, mas **não há garantia de
superioridade universal**. A janela fixa apresentou alta variabilidade e um
outlier de 12,5%, consistente com rajadas sincronizadas na fronteira das
janelas. Na campanha histórica, a latência p95 ficou próxima de 180 ms em todas
as condições porque a pausa ainda era fixa; com a distribuição atual de
120–240 ms, o p95 passa a refletir o limite superior da faixa.

Consulte [RESULTS.md](RESULTS.md) para as tabelas individuais, a análise
completa e as limitações.

---

## 10. Painel e métricas

### Métricas exibidas

| Métrica | Definição |
| --- | --- |
| Sucesso | HTTP 200 após ocupar uma vaga de processamento. |
| Rejeitado | HTTP 429 emitido pelo limitador do cliente. |
| Falha de capacidade | HTTP 503 por ausência de vaga. |
| Falha de transporte | Erro de conexão/tempo limite sem resposta HTTP. |
| Falha de disponibilidade | Soma de 503 e falhas de transporte. |
| Latência | Tempo do manipulador para respostas 200. |
| p50 / p95 | Percentis das latências bem-sucedidas. |
| Sucesso legítimo | Proporção de 200 entre as tentativas da sonda. |
| Conexões lentas detectadas | Conexões que passaram do limiar sem cabeçalhos completos. |
| Conexões expiradas | Conexões encerradas pelo tempo limite de cabeçalhos. |
| Conexões rejeitadas | Excesso de conexões lentas do mesmo cliente. |
| Bloqueios de serviço | Requisições `/api/servico` recusadas por falta de vagas de conexão. |
| p95 cara | Percentil 95 das requisições com perfil de 900–1.500 ms. |
| Faixa | Mínimo e máximo observados entre repetições. |
| Desvio padrão | Dispersão amostral entre repetições. |
| Série temporal | Contagens e latências por segundo, janela de 60 s. |

O painel separa:

- **métricas correntes:** execução em andamento ou última execução individual;
- **comparação manual:** última execução manual sem proteção e última manual
  com proteção;
- **comparação automatizada:** agregado e execuções individuais do protocolo;
- **ataques de recurso:** conexões lentas, defesa de conexão e requisições caras;
- **distribuição simulada:** configuração do gerador, nunca resultado.

---

## 11. Limites fixos

| Recurso | Limite |
| --- | ---: |
| Endereço de escuta | `127.0.0.1:5000` |
| Concorrência de processamento | 4 requisições |
| Processamento sintético | 120–240 ms (média 180) |
| Variação do processamento | ±60 ms |
| Taxa por cliente | 2 req/s |
| Capacidade imediata | 2 requisições |
| Janela de referência | 1 s |
| Limite por janela | 2 requisições |
| Clientes virtuais por cenário | até 8 |
| Taxa máxima por cliente virtual | 10 req/s |
| Duração máxima | 20 s |
| Volume planejado máximo | 1600 requisições |
| Repetições do protocolo | 4 ou 8 |
| Execuções máximas do protocolo | 32 |
| Ataque lento: clientes | 4 |
| Ataque lento: conexões por cliente | 2 |
| Ataque lento: retenção por conexão | 3 s |
| Ataque lento: duração | 10 s |
| Ataque lento: tentativas planejadas | até 24 |
| Defesa: tempo limite de cabeçalhos | 1,5 s |
| Defesa: tempo limite de segurança sem defesa | 12 s |
| Defesa: conexões lentas por cliente | 1 |
| Defesa: conexões lentas que bloqueiam o serviço | 6 |
| Defesa: limite total de conexões lentas | 24 |
| Requisição cara: clientes | 6 |
| Requisição cara: taxa | 1 req/s por cliente |
| Requisição cara: processamento | 900–1.500 ms (média 1.200) |
| Requisição cara: variação | ±300 ms |
| Repetições de ataque | 4 |
| Execuções por protocolo de ataque | 32 (lento) ou 16 (caro) |

### Cenários

| Cenário | Clientes | Taxa por cliente | Duração | Volume planejado |
| --- | ---: | ---: | ---: | ---: |
| Carga moderada | 4 | 4 req/s | 10 s | 160 |
| Carga elevada | 6 | 8 req/s | 15 s | 720 |
| Pico controlado | 8 | 10 req/s | 20 s | 1600 |

O volume planejado é uma configuração do gerador. O volume realizado pode ser
menor porque cada cliente envia requisições sequencialmente e não compensa
atrasos com rajadas. O painel mostra as respostas efetivamente contabilizadas.

---

## 12. Segurança e privacidade

- Bind exclusivo em `127.0.0.1`.
- Nenhum campo de alvo, host ou URL externa.
- Cenários e algoritmos são allowlists no servidor.
- Limites de clientes, taxa, duração e volume validados no servidor.
- Identidade de cliente de laboratório aceita somente de conexão local.
- Papel (`virtual` ou `legitimo`) resolvido pelo cadastro interno do
  experimento, não por um campo de resultado do painel.
- Servidor HTTP instrumentado com tempo limite e limite de conexões lentas.
- Ataques usam apenas soquetes de loopback, sem ferramenta externa de ataque.
- Ações de estado exigem `Content-Type: application/json`.
- Corpo de requisição limitado a 16 KiB.
- CSP restritiva, sem HTML/JS inline, além de `nosniff`, `DENY` e
  `no-referrer`.
- Sem autenticação, cookies, banco de dados ou persistência de dados pessoais.

### Limite de confiança

O cabeçalho `X-DDoSLab-Client` identifica clientes virtuais neste laboratório
local. Ele **não é autenticação** e pode ser falsificado por qualquer processo
local. O experimento é uma demonstração educacional, não um controle de
segurança de produção.

O ataque lento usa endereços de origem do loopback para representar clientes
distintos. A defesa por cliente é aplicada com base no endereço observado no
soquete, e o tempo limite é imposto no servidor. Ainda assim, a identidade de rede não
é uma autenticação forte, e o laboratório não substitui uma proteção de borda.

---

## 13. Limitações e relação com DDoS

### Limitações do experimento

1. **Distribuição lógica, não real.** Todos os clientes são threads no mesmo
   host; não há botnet, rede distribuída, NAT ou perda de pacotes.
2. **Loopback.** Não há latência WAN nem tráfego atravessando uma rede real.
3. **Processamento sintético.** A pausa aleatória de 120–240 ms representa
   trabalho, mas não esgota CPU, memória ou disco de verdade.
4. **Amostra pequena.** Quatro repetições por padrão (ou oito) e cerca de 15
   amostras da sonda por execução; a taxa é quantizada por uma ou duas respostas.
5. **Um cenário de referência.** A coleta principal usou apenas “Carga elevada”.
6. **Servidor de desenvolvimento.** Flask/Werkzeug e o agendamento do sistema
   operacional influenciam os resultados.
7. **Sem persistência.** Métricas e comparações ficam em memória e são perdidas
   ao encerrar o processo.
8. **Sem inferência estatística formal.** Não há intervalos de confiança ou
   testes de hipótese.
9. **Latência concentrada na faixa sintética.** As respostas bem-sucedidas ficam
   entre 120 e 240 ms no perfil normal, com p95 próximo do limite superior.
10. **Ações de controle não autenticadas.** Qualquer processo local pode iniciar,
    parar ou reiniciar o laboratório, desde que use JSON.
11. **Ataque lento é local e identificado por IP de origem.** Os clientes usam
    endereços distintos do loopback; não há botnet ou rede externa. A defesa por
    cliente depende dessa identidade de rede.
12. **A requisição cara usa uma pausa aleatória de 900–1.500 ms.** Ela
    representa custo de processamento, mas não consome CPU, memória ou disco
    reais de forma proporcional.
13. **A defesa de conexão não resolve requisições caras.** O trabalho lento
    continua ocupando a vaga de processamento; não foi implementado tempo limite de
    processamento nesta versão.
14. **O protocolo de ataques tem dois estados de defesa e quatro repetições.** A
    amostra é descritiva e não permite inferência estatística forte.
15. **O painel é separado do alvo lógico do ataque.** As rotas de monitoramento
    continuam disponíveis para que o experimento possa ser observado; apenas
    `/api/servico` é bloqueado quando as vagas de conexão estão ocupadas.

### Limitações da limitação de taxa de aplicação contra DDoS

O experimento demonstra mitigação de **pressão de requisições HTTP**, não uma
solução completa contra DDoS:

- Um atacante distribuído pode usar muitos identificadores de cliente, botnets
  ou IPs distintos; limitar um cliente não limita o agregado.
- O identificador usado no laboratório é local e não é uma fronteira de
  confiança forte em produção.
- A limitação de taxa não impede saturação de banda, esgotamento de conexões,
  SYN flood, amplificação ou ataques de camada 3/4.
- A aplicação ainda precisa receber e analisar a requisição para decidir
  rejeitá-la; o custo de borda não é modelado.
- Ataques adaptativos podem variar a taxa por cliente para contornar limites
  fixos.
- Um limitador em memória pode consumir recursos com muitos identificadores.
- A eficácia depende de posicionamento na arquitetura, observabilidade,
  limites globais e defesa em profundidade (proxy, firewall, scrubbing, CDN,
  balanceamento e resposta a incidentes).
- O laboratório mede uma sonda local específica; não representa todos os
  usuários, redes ou padrões de ataque.
- **Conexões lentas:** a limitação de taxa de aplicação não vê cabeçalhos
  incompletos. É necessário impor tempo limite e limite de conexões no servidor
  ou em um proxy de borda, antes de consumir recursos da aplicação.
- **Requisições caras:** um atacante pode respeitar a taxa e ainda esgotar o
  processamento mantendo cada requisição aberta. Limitar a taxa não limita o
  custo por requisição; são necessários tempo limite de processamento, cotas de
  trabalho, isolamento de conjuntos de processamento e limites de concorrência por perfil.
- Em produção, a defesa de conexão precisa considerar proxies, balanceadores,
  NAT, IPv6, múltiplos endereços e identidades de borda; o laboratório usa
  endereços de loopback e um único processo.

---

## 14. Trabalhos futuros

- Repetir o protocolo em vários cenários e com mais repetições para análises
  estatísticas mais robustas.
- Calcular intervalos de confiança e tamanhos de efeito, em vez de apenas
  médias e desvios descritivos.
- Executar clientes em processos ou namespaces separados, ainda em loopback,
  para reduzir o efeito do GIL.
- Substituir a pausa sintética por trabalho limitado de CPU em processo
  isolado.
- Comparar variantes de janela deslizante por contador ponderado e de balde
  com diferentes capacidades.
- Avaliar priorização e equidade para tráfego legítimo.
- Implementar tempo limite de processamento e cotas de trabalho para requisições
  caras, comparando com e sem a defesa.
- Testar a defesa de conexão com mais clientes, fontes de loopback e padrões de
  envio de cabeçalhos.
- Persistir histórico em JSON ou SQLite apenas se necessário.
- Usar SSE ou WebSocket para atualização instantânea, mantendo o polling como
  alternativa.
- Adicionar exportação auditável dos resultados e testes de acessibilidade.

---

## 15. Estrutura do repositório

```text
.
├── app.py
├── requirements.txt
├── pytest.ini
├── README.md
├── RESULTS.md
├── resultados_comparacao.json
├── resultados_ataques.json
├── captura-painel.png
├── captura-ataque-lento.png
├── ddoslab/
│   ├── __init__.py
│   ├── attack.py
│   ├── capacity.py
│   ├── comparison.py
│   ├── config.py
│   ├── connection_guard.py
│   ├── experiment.py
│   ├── metrics.py
│   ├── rate_limit.py
│   ├── server.py
│   ├── web.py
│   ├── static/
│   │   ├── favicon.svg
│   │   ├── css/estilo.css
│   │   └── js/painel.js
│   └── templates/
│       ├── index.html
│       └── erro.html
└── tests/
    ├── conftest.py
    ├── test_api.py
    ├── test_attack.py
    ├── test_capacity.py
    ├── test_comparison.py
    ├── test_connection_guard.py
    ├── test_integration.py
    ├── test_metrics.py
    └── test_rate_limit.py
```

---

## 16. Testes automatizados

- `test_rate_limit.py`: balde, janela fixa, fronteira de janela, janela
  deslizante, independência por cliente e seleção de algoritmo.
- `test_capacity.py`: concorrência e processamento.
- `test_metrics.py`: agregação, percentis, janela temporal e reinicialização.
- `test_comparison.py`: ordem balanceada, agregação e registros individuais.
- `test_connection_guard.py`: limite por cliente, tempo limite, liberação de vaga e
  bloqueio do serviço.
- `test_attack.py`: planos de quatro condições, variantes de defesa e agregação.
- `test_api.py`: painel, limites, validação, JSON e respostas do serviço.
- `test_integration.py`: fluxo manual real, protocolo automatizado com 8
  execuções e ataques reais de slowloris e requisição cara.

Execute com:

```bash
python -m pytest
```

---

## 17. Solução de problemas

**A porta 5000 já está em uso.**
Encerre o processo anterior. O laboratório usa essa porta fixa para manter o
escopo local previsível.

**O painel mostra “Reconectando ao painel”.**
Verifique se `python app.py` continua em execução e abra novamente
`http://127.0.0.1:5000`.

**O seletor de algoritmo está desabilitado.**
Ligue **Proteção por cliente**. A escolha do algoritmo só se aplica quando há
mitigação ativa.

**A comparação automatizada não inicia.**
Pare uma execução manual ou outra comparação em andamento. O laboratório só
permite um experimento por vez.

**Os números variam entre execuções.**
Isso é esperado. A análise deve considerar repetições, variabilidade e
limitações, não um único valor.

**A comparação foi interrompida.**
Os resultados parciais são mantidos e identificados. Eles não devem ser tratados
como um protocolo completo. Use **Reiniciar laboratório** para limpar e repetir.

**Não consigo comparar manualmente.**
É necessário concluir uma execução manual sem proteção e uma execução manual com
proteção. A comparação automatizada não preenche os cartões manuais.

**O ataque lento não parece afetar o painel.**
O painel usa rotas rápidas de monitoramento e permanece acessível. O ataque
ocupa as vagas de conexão do serviço; acompanhe a sonda legítima, os 503 e os
contadores de conexões lentas na seção de resultados.

**A defesa de conexão não foi aplicada.**
No ataque lento, a defesa é aplicada automaticamente em uma metade das
execuções. Compare as linhas “Sem defesa” e “Com defesa” da tabela agregada.

**O ataque de requisição cara não gera 429.**
Esse é o comportamento esperado: a taxa por cliente fica abaixo do limite. O
custo está na duração aleatória de 900–1.500 ms por requisição e aparece no p95
das requisições caras e nas falhas 503.

---

## 18. Considerações finais

O DDoSLab prioriza simplicidade, observabilidade e reprodutibilidade. A
separação entre **configuração simulada** e **resultado medido** é explícita na
interface, nos dados e na documentação. A comparação automatizada permite
discutir compromissos entre algoritmos de limitação de taxa, mas não substitui
uma avaliação de produção nem demonstra uma defesa completa contra DDoS.

Os resultados da coleta de referência estão em [RESULTS.md](RESULTS.md). Eles
são descritivos, locais e não devem ser interpretados como uma garantia de que
um algoritmo é universalmente superior.
