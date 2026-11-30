# DDoSLab

**Laboratório educacional de indisponibilidade HTTP e mitigação por limite de taxa**

Projeto final da disciplina **Segurança da Computação** da
**Universidade Federal da Paraíba (UFPB)**.

**Equipe**

- Ivaldo Pureza Freire Júnior
- Diogo Soares Alves Barreto de Carvalho

## Prévia do painel

![Painel do DDoSLab com a identidade visual final](captura-painel.png)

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

- Servidor Flask local com quatro vagas de processamento e pausa sintética de
  180 ms.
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
  para o protocolo automatizado.
- Testes automatizados, incluindo integração com servidor HTTP real.
- Resultados experimentais reais em [RESULTS.md](RESULTS.md) e dados brutos em
  [resultados_comparacao.json](resultados_comparacao.json).

A execução de referência foi feita em 30/11/2026 e está documentada em
`RESULTS.md`. Os números variam entre máquinas e execuções.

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

A suíte tem 43 testes e cobre os três algoritmos, a agregação estatística, a
ordem balanceada, as rotas, a capacidade e dois fluxos de integração com
servidor HTTP real em porta livre do loopback.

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
2. No cartão **Comparação automatizada entre mitigações**, escolha **2** ou
   **3 repetições por condição**.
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

3 repetições produzem 12 execuções. No cenário **Carga elevada**, a estimativa
é de cerca de 3 minutos e 4 segundos, incluindo os intervalos entre execuções.

> Iniciar uma nova comparação reinicia as métricas correntes e a comparação
> manual anterior. Os resultados automatizados da execução anterior também são
> substituídos. O botão **Reiniciar laboratório** apaga as métricas, a
> comparação manual e a comparação automatizada. Para manter os resultados, não
> o utilize durante a apresentação.

---

## 5. Arquitetura

```text
┌──────────────────────────── Navegador ────────────────────────────┐
│  painel HTML/CSS/JS          botão de usuário legítimo            │
└───────────────┬──────────────────────────────┬────────────────────┘
                │ /api/estado (polling 1 s)    │ /api/servico
                ▼                              ▼
┌──────────────────────────── Flask local 127.0.0.1:5000 ───────────┐
│  /api/experimento/iniciar | parar                                 │
│  /api/comparacao/iniciar | parar                                  │
│  /api/laboratorio/reiniciar                                       │
│  /api/servico ──► RateLimiterRegistry ──► ServiceCapacity (4)     │
│                       │                         │                 │
│                       └──────────► MetricsStore ◄──┘             │
│  ComparisonRunner ──► ExperimentManager ──► clientes e sonda     │
└────────────────────────────────────────────────────────────────────┘
          ▲                                      ▲
          │ HTTP real em loopback                │ HTTP real em loopback
          │                                      │
   clientes virtuais (threads)            sonda legítima automática
```

### Módulos

| Arquivo | Responsabilidade |
| --- | --- |
| `app.py` | Ponto de entrada e execução do servidor. |
| `ddoslab/__init__.py` | Fábrica Flask, injeção de dependências e cabeçalhos de segurança. |
| `ddoslab/config.py` | Cenários, algoritmos, condições e limites fixos. |
| `ddoslab/capacity.py` | Semáforo de capacidade e processamento sintético. |
| `ddoslab/rate_limit.py` | Balde de fichas, janela fixa, janela deslizante e registro por cliente. |
| `ddoslab/metrics.py` | Agregação thread-safe, percentis e série temporal. |
| `ddoslab/experiment.py` | Execução individual, clientes virtuais, sonda e resumo. |
| `ddoslab/comparison.py` | Ordem balanceada, repetições, agregação e variabilidade. |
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
- **mesmo processamento sintético:** 180 ms;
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

## 7. Protocolo experimental

O protocolo é executado pelo `ComparisonRunner`, no próprio servidor, sem
dependências externas.

### Condições

1. **Sem proteção** — referência.
2. **Balde de fichas**.
3. **Janela fixa**.
4. **Janela deslizante**.

### Repetições e ordem

- 2 ou 3 repetições por condição (3 é o padrão).
- Total de 8 ou 12 execuções.
- A ordem das condições rotaciona a cada repetição:
  - repetição 1: sem proteção, balde, fixa, deslizante;
  - repetição 2: balde, fixa, deslizante, sem proteção;
  - repetição 3: fixa, deslizante, sem proteção, balde.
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
| Pausa de 180 ms | Processamento sintético configurado |
| Requisições HTTP, latências e status | Medidos |
| Taxa de sucesso da sonda | Medida |
| 429, 503 e falhas de transporte | Medidos |
| Repetições e dispersão | Calculados a partir das medições |

Os resultados completos da execução de referência estão em
[RESULTS.md](RESULTS.md).

---

## 8. Resultados medidos

Resumo da execução de referência: cenário **Carga elevada**, 3 repetições por
condição, 12 execuções, 30/11/2026.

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
janelas. A latência p95 ficou próxima de 180 ms em todas as condições porque o
processamento sintético domina as respostas bem-sucedidas.

Consulte [RESULTS.md](RESULTS.md) para as tabelas individuais, a análise
completa e as limitações.

---

## 9. Painel e métricas

### Métricas exibidas

| Métrica | Definição |
| --- | --- |
| Sucesso | HTTP 200 após ocupar uma vaga de processamento. |
| Rejeitado | HTTP 429 emitido pelo limitador do cliente. |
| Falha de capacidade | HTTP 503 por ausência de vaga. |
| Falha de transporte | Erro de conexão/timeout sem resposta HTTP. |
| Falha de disponibilidade | Soma de 503 e falhas de transporte. |
| Latência | Tempo real do handler para respostas 200. |
| p50 / p95 | Percentis das latências bem-sucedidas. |
| Sucesso legítimo | Proporção de 200 entre as tentativas da sonda. |
| Faixa | Mínimo e máximo observados entre repetições. |
| Desvio padrão | Dispersão amostral entre repetições. |
| Série temporal | Contagens e latências por segundo, janela de 60 s. |

O painel separa:

- **métricas correntes:** execução em andamento ou última execução individual;
- **comparação manual:** última execução manual sem proteção e última manual
  com proteção;
- **comparação automatizada:** agregado e execuções individuais do protocolo;
- **distribuição simulada:** configuração do gerador, nunca resultado.

---

## 10. Limites fixos

| Recurso | Limite |
| --- | ---: |
| Endereço de escuta | `127.0.0.1:5000` |
| Concorrência de processamento | 4 requisições |
| Processamento sintético | 180 ms |
| Taxa por cliente | 2 req/s |
| Capacidade imediata | 2 requisições |
| Janela de referência | 1 s |
| Limite por janela | 2 requisições |
| Clientes virtuais por cenário | até 8 |
| Taxa máxima por cliente virtual | 10 req/s |
| Duração máxima | 20 s |
| Volume planejado máximo | 1600 requisições |
| Repetições do protocolo | 2 ou 3 |
| Execuções máximas do protocolo | 12 |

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

## 11. Segurança e privacidade

- Bind exclusivo em `127.0.0.1`.
- Nenhum campo de alvo, host ou URL externa.
- Cenários e algoritmos são allowlists no servidor.
- Limites de clientes, taxa, duração e volume validados no servidor.
- Identidade de cliente de laboratório aceita somente de conexão local.
- Papel (`virtual` ou `legitimo`) resolvido pelo cadastro interno do
  experimento, não por um campo de resultado do painel.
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

---

## 12. Limitações e relação com DDoS

### Limitações do experimento

1. **Distribuição lógica, não real.** Todos os clientes são threads no mesmo
   host; não há botnet, rede distribuída, NAT ou perda de pacotes.
2. **Loopback.** Não há latência WAN nem tráfego atravessando uma rede real.
3. **Processamento sintético.** A pausa de 180 ms representa trabalho, mas não
   esgota CPU, memória ou disco de verdade.
4. **Amostra pequena.** Três repetições e cerca de 15 amostras da sonda por
   execução; a taxa é quantizada por uma ou duas respostas.
5. **Um cenário de referência.** A coleta principal usou apenas “Carga elevada”.
6. **Servidor de desenvolvimento.** Flask/Werkzeug e o agendamento do sistema
   operacional influenciam os resultados.
7. **Sem persistência.** Métricas e comparações ficam em memória e são perdidas
   ao encerrar o processo.
8. **Sem inferência estatística formal.** Não há intervalos de confiança ou
   testes de hipótese.
9. **Latência pouco discriminante.** As respostas bem-sucedidas ficam próximas
   do piso sintético de 180 ms.
10. **Ações de controle não autenticadas.** Qualquer processo local pode iniciar,
    parar ou reiniciar o laboratório, desde que use JSON.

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

---

## 13. Trabalhos futuros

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
- Persistir histórico em JSON ou SQLite apenas se necessário.
- Usar SSE ou WebSocket para atualização instantânea, mantendo o polling como
  alternativa.
- Adicionar exportação auditável dos resultados e testes de acessibilidade.

---

## 14. Estrutura do repositório

```text
.
├── app.py
├── requirements.txt
├── pytest.ini
├── README.md
├── RESULTS.md
├── resultados_comparacao.json
├── captura-painel.png
├── ddoslab/
│   ├── __init__.py
│   ├── capacity.py
│   ├── comparison.py
│   ├── config.py
│   ├── experiment.py
│   ├── metrics.py
│   ├── rate_limit.py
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
    ├── test_capacity.py
    ├── test_comparison.py
    ├── test_integration.py
    ├── test_metrics.py
    └── test_rate_limit.py
```

---

## 15. Testes automatizados

- `test_rate_limit.py`: balde, janela fixa, fronteira de janela, janela
  deslizante, independência por cliente e seleção de algoritmo.
- `test_capacity.py`: concorrência e processamento.
- `test_metrics.py`: agregação, percentis, janela temporal e reinicialização.
- `test_comparison.py`: ordem balanceada, agregação e registros individuais.
- `test_api.py`: painel, limites, validação, JSON e respostas do serviço.
- `test_integration.py`: fluxo manual real e protocolo automatizado com 8
  execuções em servidor HTTP real.

Execute com:

```bash
python -m pytest
```

---

## 16. Solução de problemas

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

---

## 17. Considerações finais

O DDoSLab prioriza simplicidade, observabilidade e reprodutibilidade. A
separação entre **configuração simulada** e **resultado medido** é explícita na
interface, nos dados e na documentação. A comparação automatizada permite
discutir compromissos entre algoritmos de limitação de taxa, mas não substitui
uma avaliação de produção nem demonstra uma defesa completa contra DDoS.

Os resultados da coleta de referência estão em [RESULTS.md](RESULTS.md). Eles
são descritivos, locais e não devem ser interpretados como uma garantia de que
um algoritmo é universalmente superior.
