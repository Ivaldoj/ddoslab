"use strict";

const $ = (id) => document.getElementById(id);

const fmtInteiro = new Intl.NumberFormat("pt-BR");
const fmtDecimal = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const fmtDataHora = new Intl.DateTimeFormat("pt-BR", {
  day: "2-digit",
  month: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});
const fmtHora = new Intl.DateTimeFormat("pt-BR", {
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});

const appState = {
  dados: null,
  ultimoEstadoExperimento: null,
  ocupado: false,
  atualizando: false,
  falhasSeguidas: 0,
  redimensionamento: null,
  agregadosAuto: [],
};

const elementos = {};

document.addEventListener("DOMContentLoaded", iniciarPainel);

function iniciarPainel() {
  elementos.form = $("form-experimento");
  elementos.btnIniciar = $("btn-iniciar");
  elementos.btnParar = $("btn-parar");
  elementos.btnReiniciar = $("btn-reiniciar");
  elementos.btnLegitimo = $("btn-legitimo");
  elementos.protecao = $("protecao");
  elementos.algoritmo = $("algoritmo");
  elementos.descricaoAlgoritmo = $("descricao-algoritmo");
  elementos.resumoProtecao = $("resumo-protecao");
  elementos.repeticoes = $("repeticoes");
  elementos.estimativaAuto = $("estimativa-auto");
  elementos.btnComparar = $("btn-comparar");
  elementos.btnPararComparacao = $("btn-parar-comparacao");
  elementos.autoBadge = $("auto-badge");
  elementos.textoComparacao = $("texto-comparacao");
  elementos.tempoComparacao = $("tempo-comparacao");
  elementos.barraComparacao = $("barra-comparacao");
  elementos.mensagemComparacao = $("mensagem-comparacao");
  elementos.autoResultadosVazio = $("auto-resultados-vazio");
  elementos.autoResultados = $("auto-resultados");
  elementos.autoResumoProtocolo = $("auto-resumo-protocolo");
  elementos.autoAlerta = $("auto-alerta");
  elementos.cardsAgregados = $("cards-agregados");
  elementos.tabelaAgregados = $("tabela-agregados-corpo");
  elementos.tabelaIndividuais = $("tabela-individuais-corpo");
  elementos.canvasComparacao = $("grafico-comparacao");
  elementos.estadoBadge = $("estado-badge");
  elementos.conexao = $("conexao");
  elementos.textoConexao = $("texto-conexao");
  elementos.textoProgresso = $("texto-progresso");
  elementos.tempoProgresso = $("tempo-progresso");
  elementos.barraProgresso = $("barra-progresso");
  elementos.mensagemControle = $("mensagem-controle");
  elementos.resultadoLegitimo = $("resultado-legitimo");
  elementos.tabelaClientes = $("tabela-clientes");
  elementos.comparacaoVazia = $("comparacao-vazia");
  elementos.comparacaoCartoes = $("comparacao-cartoes");
  elementos.comparacaoDelta = $("comparacao-delta");
  elementos.canvasLatencia = $("grafico-latencia");
  elementos.canvasResultados = $("grafico-resultados");
  elementos.seloLatencia = $("selo-latencia-texto");
  elementos.seloResultados = $("selo-resultados-texto");

  elementos.form.addEventListener("submit", iniciarExperimento);
  elementos.btnParar.addEventListener("click", pararExperimento);
  elementos.btnReiniciar.addEventListener("click", reiniciarLaboratorio);
  elementos.btnLegitimo.addEventListener("click", acessarServico);
  elementos.btnComparar.addEventListener("click", iniciarComparacao);
  elementos.btnPararComparacao.addEventListener("click", pararComparacao);
  elementos.protecao.addEventListener("change", atualizarConfiguracaoManual);
  elementos.algoritmo.addEventListener("change", atualizarConfiguracaoManual);
  elementos.repeticoes.addEventListener("change", atualizarEstimativaComparacao);

  document.querySelectorAll('input[name="cenario"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      atualizarDetalhesCenario(null);
      atualizarEstimativaComparacao();
    });
  });

  window.addEventListener("resize", () => {
    window.clearTimeout(appState.redimensionamento);
    appState.redimensionamento = window.setTimeout(() => {
      if (appState.dados) {
        desenharGraficos(appState.dados.metricas.serie_temporal);
        desenharGraficoComparacao(appState.agregadosAuto);
      }
    }, 140);
  });

  buscarEstado();
  window.setInterval(buscarEstado, 1000);
}

async function buscarEstado() {
  if (appState.atualizando) {
    return;
  }
  appState.atualizando = true;
  const controlador = new AbortController();
  const limite = window.setTimeout(() => controlador.abort(), 4500);
  try {
    const resposta = await fetch("/api/estado", {
      cache: "no-store",
      headers: { Accept: "application/json" },
      signal: controlador.signal,
    });
    if (!resposta.ok) {
      throw new Error(`Falha de comunicação (${resposta.status}).`);
    }
    const dados = await resposta.json();
    appState.dados = dados;
    appState.falhasSeguidas = 0;
    definirConexao(true);
    renderizar(dados);
  } catch (erro) {
    appState.falhasSeguidas += 1;
    if (appState.falhasSeguidas >= 2) {
      definirConexao(false);
    }
  } finally {
    window.clearTimeout(limite);
    appState.atualizando = false;
  }
}

function definirConexao(ok) {
  if (!elementos.conexao) {
    return;
  }
  elementos.conexao.className = ok ? "selo selo-ok" : "selo selo-executando";
  elementos.textoConexao.textContent = ok
    ? "Painel atualizado a cada 1 s"
    : "Reconectando ao painel";
}

function renderizar(dados) {
  const experimento = dados.experimento;
  const estadoAnterior = appState.ultimoEstadoExperimento;

  renderizarEstado(experimento);
  sincronizarControles(experimento, estadoAnterior);
  renderizarProgresso(experimento);
  atualizarDetalhesCenario(experimento);
  renderizarKpis(dados.metricas);
  renderizarTabela(dados.metricas.por_cliente);
  renderizarComparacao(dados.comparacao);
  renderizarComparacaoAutomatica(
    dados.comparacao_automatica,
    experimento,
    dados
  );
  renderizarIndicadoresGraficos(experimento, dados.metricas.serie_temporal);
  desenharGraficos(dados.metricas.serie_temporal);

  appState.ultimoEstadoExperimento = experimento.estado;
}

function renderizarIndicadoresGraficos(experimento, serie) {
  const temAmostras = serie.some((ponto) => ponto.total > 0);
  const texto =
    experimento.estado === "executando"
      ? "Ao vivo"
      : temAmostras
      ? "Última janela"
      : "Aguardando";
  elementos.seloLatencia.textContent = texto;
  elementos.seloResultados.textContent = texto;
}

function renderizarEstado(experimento) {
  if (comparacaoEmExecucao()) {
    elementos.estadoBadge.textContent = "Automação ativa";
    elementos.estadoBadge.className = "selo selo-executando";
    return;
  }
  if (
    experimento.modo === "comparativo" &&
    experimento.estado === "finalizado"
  ) {
    const comparacao = appState.dados?.comparacao_automatica;
    if (comparacao?.estado === "interrompido") {
      elementos.estadoBadge.textContent = "Automação interrompida";
      elementos.estadoBadge.className = "selo selo-executando";
    } else {
      elementos.estadoBadge.textContent = "Automação concluída";
      elementos.estadoBadge.className = "selo selo-verde";
    }
    return;
  }
  const rotulos = {
    ocioso: "Ocioso",
    executando: "Em execução",
    finalizado: "Finalizado",
  };
  elementos.estadoBadge.textContent =
    rotulos[experimento.estado] || experimento.estado;
  elementos.estadoBadge.className = "selo";
  if (experimento.estado === "executando") {
    elementos.estadoBadge.classList.add("selo-executando");
  } else if (experimento.estado === "finalizado") {
    elementos.estadoBadge.classList.add("selo-verde");
  } else {
    elementos.estadoBadge.classList.add("selo-neutro");
  }
}

function sincronizarControles(experimento, estadoAnterior) {
  const comparacao = appState.dados?.comparacao_automatica;
  const comparando = comparacao?.estado === "executando";
  const emExecucao = experimento.estado === "executando";
  const bloqueado = emExecucao || comparando || appState.ocupado;

  if (!comparando) {
    if (emExecucao) {
      elementos.protecao.checked = Boolean(experimento.protecao_ativa);
      selecionarCenario(experimento.cenario);
      selecionarAlgoritmo(experimento.algoritmo);
    } else if (estadoAnterior !== experimento.estado) {
      selecionarCenario(experimento.cenario);
      if (experimento.estado === "ocioso") {
        elementos.protecao.checked = false;
      } else if (experimento.estado === "finalizado") {
        elementos.protecao.checked = Boolean(experimento.protecao_ativa);
        selecionarAlgoritmo(experimento.algoritmo);
      }
    }
  } else {
    selecionarCenario(comparacao.cenario);
  }

  document.querySelectorAll('input[name="cenario"]').forEach((radio) => {
    radio.disabled = bloqueado;
  });
  elementos.protecao.disabled = bloqueado;
  elementos.repeticoes.disabled = comparando || appState.ocupado;

  elementos.btnIniciar.disabled = bloqueado;
  elementos.btnParar.disabled = !emExecucao || comparando || appState.ocupado;
  elementos.btnReiniciar.disabled = appState.ocupado;
  elementos.btnComparar.disabled = bloqueado;
  elementos.btnPararComparacao.disabled = !comparando || appState.ocupado;

  atualizarSelecaoAlgoritmo();
}

function selecionarCenario(cenario) {
  if (!cenario) {
    return;
  }
  const radio = document.querySelector(
    `input[name="cenario"][value="${cenario.chave}"]`
  );
  if (radio) {
    radio.checked = true;
  }
}

function selecionarAlgoritmo(algoritmo) {
  if (!algoritmo || !elementos.algoritmo) {
    return;
  }
  const opcao = Array.from(elementos.algoritmo.options).find(
    (item) => item.value === algoritmo.chave
  );
  if (opcao) {
    elementos.algoritmo.value = algoritmo.chave;
  }
}

function algoritmoPorChave(chave) {
  if (!appState.dados || !chave) {
    return null;
  }
  return appState.dados.algoritmos.find((item) => item.chave === chave) || null;
}

function algoritmoSelecionado() {
  return algoritmoPorChave(elementos.algoritmo?.value);
}

function comparacaoEmExecucao() {
  return appState.dados?.comparacao_automatica?.estado === "executando";
}

function atualizarConfiguracaoManual() {
  atualizarSelecaoAlgoritmo();
  atualizarDetalhesCenario(null);
}

function atualizarSelecaoAlgoritmo() {
  if (!appState.dados || !elementos.algoritmo) {
    return;
  }
  const algoritmo = algoritmoSelecionado();
  const limites = appState.dados.limites;
  const ativa = elementos.protecao.checked;
  const emExecucao = appState.dados.experimento.estado === "executando";
  const bloqueado =
    !ativa ||
    emExecucao ||
    comparacaoEmExecucao() ||
    appState.ocupado;

  elementos.algoritmo.disabled = bloqueado;
  if (!algoritmo) {
    elementos.descricaoAlgoritmo.textContent =
      "Selecione um algoritmo de mitigação permitido.";
    return;
  }

  elementos.descricaoAlgoritmo.textContent = ativa
    ? algoritmo.descricao
    : "A proteção está desativada. O algoritmo só será aplicado se a proteção for ligada.";

  if (ativa) {
    elementos.resumoProtecao.textContent = `Ativa: ${algoritmo.rotulo} · ${fmtDecimal.format(
      Number(limites.limite_por_cliente_s)
    )} req/s por cliente · janela de ${fmtDecimal.format(
      Number(limites.janela_s)
    )} s / limite ${limites.limite_por_janela}.`;
  } else {
    elementos.resumoProtecao.textContent =
      "Desativada nesta execução. O serviço fica sujeito apenas à capacidade limitada.";
  }
}

function renderizarProgresso(experimento) {
  if (comparacaoEmExecucao()) {
    elementos.barraProgresso.value = 0;
    elementos.textoProgresso.textContent =
      "Execução manual indisponível durante a comparação automatizada.";
    elementos.tempoProgresso.textContent = "—";
    return;
  }

  if (
    experimento.modo === "comparativo" &&
    experimento.estado === "finalizado"
  ) {
    elementos.barraProgresso.value = 100;
    const comparacao = appState.dados?.comparacao_automatica;
    elementos.textoProgresso.textContent =
      comparacao?.estado === "interrompido"
        ? "Protocolo comparativo interrompido; consulte os resultados parciais."
        : "Última execução individual do protocolo comparativo finalizada.";
    const medido = experimento.duracao_medida_s;
    elementos.tempoProgresso.textContent =
      medido === null || medido === undefined
        ? "—"
        : `${fmtDecimal.format(Number(medido))} s medidos`;
    return;
  }

  if (experimento.estado === "executando" && experimento.cenario) {
    const duracao = Number(experimento.cenario.duracao_s) || 1;
    const decorrido = Number(experimento.decorrido_s) || 0;
    const restante = Number(experimento.restante_s) || 0;
    const percentual = Math.min(100, Math.max(0, (decorrido / duracao) * 100));
    elementos.barraProgresso.value = percentual;
    elementos.textoProgresso.textContent = `Carga em andamento · ${experimento.cenario.rotulo} · proteção ${
      experimento.protecao_ativa ? "ativa" : "inativa"
    }`;
    elementos.tempoProgresso.textContent = `${fmtDecimal.format(restante)} s restantes`;
    return;
  }

  if (experimento.estado === "finalizado") {
    const motivo =
      experimento.motivo_encerramento === "manual"
        ? "interrompido manualmente"
        : "concluído pelo tempo";
    elementos.barraProgresso.value = 100;
    elementos.textoProgresso.textContent = `Execução finalizada · ${motivo}`;
    const medido = experimento.duracao_medida_s;
    elementos.tempoProgresso.textContent =
      medido === null || medido === undefined
        ? "—"
        : `${fmtDecimal.format(Number(medido))} s medidos`;
    return;
  }

  elementos.barraProgresso.value = 0;
  elementos.textoProgresso.textContent = "Pronto para iniciar.";
  elementos.tempoProgresso.textContent = "0,0 s";
}

function cenarioSelecionado(experimento) {
  if (experimento && experimento.cenario) {
    return experimento.cenario;
  }
  if (!appState.dados) {
    return null;
  }
  const selecionado = document.querySelector(
    'input[name="cenario"]:checked'
  );
  const chave = selecionado ? selecionado.value : null;
  return appState.dados.cenarios.find((item) => item.chave === chave) || null;
}

function atualizarDetalhesCenario(experimento) {
  if (!appState.dados) {
    return;
  }
  const cenario = cenarioSelecionado(experimento);
  if (!cenario) {
    return;
  }
  const servidor = appState.dados.servidor;
  const limites = appState.dados.limites;

  $("detalhe-clientes").textContent = `${cenario.clientes_virtuais} virtuais + 1 sonda`;
  $("detalhe-taxa").textContent = `${cenario.taxa_por_cliente} req/s por cliente`;
  $("detalhe-duracao").textContent = `${cenario.duracao_s} segundos`;
  $("detalhe-volume").textContent = `${fmtInteiro.format(
    cenario.total_planejado
  )} requisições`;
  $("detalhe-capacidade").textContent = `${servidor.capacidade.ocupadas}/${
    servidor.capacidade.maximo
  } ocupadas · ${fmtDecimal.format(
    Number(servidor.capacidade_teorica_por_s)
  )} req/s teóricos`;

  const comparacao = appState.dados.comparacao_automatica;
  if (
    comparacao.estado === "executando" &&
    comparacao.execucao_atual?.condicao
  ) {
    $("detalhe-protecao").textContent =
      `Comparação · ${comparacao.execucao_atual.condicao.rotulo}`;
  } else if (elementos.protecao.checked) {
    const algoritmo = algoritmoSelecionado();
    $("detalhe-protecao").textContent = `Ativa · ${
      algoritmo?.rotulo || "algoritmo"
    } · ${fmtDecimal.format(
      Number(limites.limite_por_cliente_s)
    )} req/s`;
  } else {
    $("detalhe-protecao").textContent = "Inativa";
  }

  const chips = $("chips-clientes");
  chips.replaceChildren();
  for (let indice = 1; indice <= cenario.clientes_virtuais; indice += 1) {
    const chip = document.createElement("span");
    chip.className = "chip-cliente";
    chip.textContent = `virtual-${String(indice).padStart(2, "0")}`;
    chips.appendChild(chip);
  }
  const sonda = document.createElement("span");
  sonda.className = "chip-cliente legitimo";
  sonda.textContent = "sonda-legitima";
  chips.appendChild(sonda);
}

function renderizarKpis(metricas) {
  const total = metricas.total;
  const legitimo = metricas.por_papel.legitimo;

  $("kpi-sucesso").textContent = fmtInteiro.format(total.sucesso);
  $("kpi-sucesso-taxa").textContent = `${fmtDecimal.format(
    Number(total.taxa_sucesso)
  )}% do total contabilizado`;

  $("kpi-rejeitado").textContent = fmtInteiro.format(total.rejeitado);

  $("kpi-falhas").textContent = fmtInteiro.format(
    total.falhas_disponibilidade
  );
  $("kpi-falhas-detalhe").textContent = `${fmtInteiro.format(
    total.falha_capacidade
  )} HTTP 503 · ${fmtInteiro.format(
    total.falha_transporte
  )} falhas de transporte`;

  $("kpi-p95").textContent = formatarMs(total.latencia_p95_ms);

  $("kpi-legitimo").textContent =
    legitimo.total > 0 ? `${fmtDecimal.format(Number(legitimo.taxa_sucesso))}%` : "—";
  $("kpi-legitimo-detalhe").textContent =
    legitimo.total > 0
      ? `${fmtInteiro.format(legitimo.sucesso)} de ${fmtInteiro.format(
          legitimo.total
        )} amostras com sucesso`
      : "sem amostras";

  $("kpi-total").textContent = fmtInteiro.format(total.total);
  $("kpi-total-detalhe").textContent =
    total.total > 0
      ? `${fmtInteiro.format(total.total)} respostas e falhas`
      : "aguardando requisições";
}

function renderizarTabela(clientes) {
  const corpo = elementos.tabelaClientes;
  corpo.replaceChildren();

  if (!clientes.length) {
    const linha = document.createElement("tr");
    const celula = document.createElement("td");
    celula.colSpan = 7;
    celula.className = "vazio-tabela";
    celula.textContent = "Aguardando requisições medidas.";
    linha.appendChild(celula);
    corpo.appendChild(linha);
    return;
  }

  clientes.forEach((cliente) => {
    const linha = document.createElement("tr");

    const id = document.createElement("td");
    const idTexto = document.createElement("span");
    idTexto.className = "cliente-id";
    idTexto.textContent = cliente.cliente;
    id.appendChild(idTexto);

    const papel = document.createElement("td");
    const etiqueta = document.createElement("span");
    etiqueta.className = `papel papel-${cliente.papel}`;
    etiqueta.textContent = cliente.papel_rotulo;
    papel.appendChild(etiqueta);

    linha.appendChild(id);
    linha.appendChild(papel);
    linha.appendChild(celulaNumero(cliente.total));
    linha.appendChild(celulaNumero(cliente.sucesso));
    linha.appendChild(celulaNumero(cliente.rejeitado));
    linha.appendChild(
      celulaNumero(cliente.falha_capacidade + cliente.falha_transporte)
    );
    linha.appendChild(celulaNumero(formatarMs(cliente.latencia_p95_ms)));
    corpo.appendChild(linha);
  });
}

function celulaNumero(valor) {
  const celula = document.createElement("td");
  celula.className = "numero";
  celula.textContent =
    typeof valor === "number" ? fmtInteiro.format(valor) : String(valor);
  return celula;
}

function formatarMs(valor) {
  if (valor === null || valor === undefined || Number.isNaN(Number(valor))) {
    return "—";
  }
  return `${fmtDecimal.format(Number(valor))} ms`;
}

function renderizarComparacao(comparacao) {
  const com = comparacao.com_protecao;
  const sem = comparacao.sem_protecao;

  if (!com && !sem) {
    elementos.comparacaoVazia.hidden = false;
    elementos.comparacaoCartoes.hidden = true;
    elementos.comparacaoDelta.hidden = true;
    return;
  }

  elementos.comparacaoVazia.hidden = true;
  elementos.comparacaoCartoes.hidden = false;
  preencherResumoComparacao("sem", sem);
  preencherResumoComparacao("com", com);

  if (!com || !sem) {
    elementos.comparacaoDelta.hidden = true;
    return;
  }

  const legitimoCom = com.legitimo || {};
  const legitimoSem = sem.legitimo || {};
  if (!(legitimoCom.total > 0) || !(legitimoSem.total > 0)) {
    elementos.comparacaoDelta.hidden = true;
    return;
  }

  const diferenca =
    Number(legitimoCom.taxa_sucesso) - Number(legitimoSem.taxa_sucesso);
  const sentido =
    Math.abs(diferenca) < 0.05
      ? "ficou praticamente igual"
      : diferenca > 0
      ? `foi ${fmtDecimal.format(Math.abs(diferenca))} p.p. maior`
      : `foi ${fmtDecimal.format(Math.abs(diferenca))} p.p. menor`;
  const nomeMitigacao = com.algoritmo?.rotulo || "a mitigação";

  const cenariosDiferentes =
    com.cenario && sem.cenario && com.cenario.chave !== sem.cenario.chave;
  const partes = [
    `Com base nas execuções manuais medidas, a taxa de sucesso da sonda legítima ${sentido} com ${nomeMitigacao}.`,
    `Latência p95 da sonda: ${formatarMs(
      legitimoCom.latencia_p95_ms
    )} com proteção e ${formatarMs(legitimoSem.latencia_p95_ms)} sem proteção.`,
  ];
  if (cenariosDiferentes) {
    partes.unshift(
      "Atenção: as duas execuções usaram cenários diferentes, então a comparação é apenas indicativa."
    );
  }

  elementos.comparacaoDelta.textContent = partes.join(" ");
  elementos.comparacaoDelta.classList.toggle("alerta", cenariosDiferentes);
  elementos.comparacaoDelta.hidden = false;
}

function preencherResumoComparacao(prefixo, resumo) {
  const legitimo = resumo ? resumo.legitimo || {} : null;
  const taxa = legitimo && legitimo.total > 0 ? legitimo.taxa_sucesso : null;
  const p95 = legitimo ? legitimo.latencia_p95_ms : null;
  const falhas = legitimo ? legitimo.falhas_disponibilidade : null;
  const rejeicoes = legitimo ? legitimo.rejeitado : null;

  $(`comp-${prefixo}-taxa`).textContent =
    taxa === null ? "—" : `${fmtDecimal.format(Number(taxa))}%`;
  $(`comp-${prefixo}-p95`).textContent = formatarMs(p95);
  $(`comp-${prefixo}-falhas`).textContent =
    falhas === null ? "—" : fmtInteiro.format(falhas);
  $(`comp-${prefixo}-rejeicoes`).textContent =
    rejeicoes === null ? "—" : fmtInteiro.format(rejeicoes);
  $(`comp-${prefixo}-cenario`).textContent = resumo
    ? resumo.cenario.rotulo
    : "—";
  $(`comp-${prefixo}-algoritmo`).textContent = resumo
    ? resumo.algoritmo?.rotulo || "Sem proteção"
    : "—";

  const quando = $(`comp-${prefixo}-quando`);
  if (!resumo) {
    quando.textContent = "Ainda não executado";
    return;
  }
  const data = formatarDataHora(resumo.finalizado_em);
  const amostras =
    legitimo && legitimo.total > 0
      ? `${fmtInteiro.format(legitimo.total)} amostras da sonda`
      : "sem amostras da sonda";
  quando.textContent = `${data} · ${amostras}`;
}

function formatarDataHora(valor) {
  if (!valor) {
    return "—";
  }
  const data = new Date(valor);
  if (Number.isNaN(data.getTime())) {
    return "—";
  }
  return fmtDataHora.format(data);
}

const CORES_CONDICAO = {
  sem_protecao: "#8a8f96",
  token_bucket: "#4f9d69",
  fixed_window: "#d39b2d",
  sliding_window: "#5b8fd6",
};

const NOMES_CURTOS_CONDICAO = {
  sem_protecao: "Sem prot.",
  token_bucket: "Balde",
  fixed_window: "Fixa",
  sliding_window: "Desliz.",
};

function renderizarComparacaoAutomatica(comparacao, experimento, dados) {
  if (!comparacao) {
    return;
  }
  const estado = comparacao.estado;
  const rotulos = {
    ocioso: "Ocioso",
    executando: "Comparando",
    finalizado: "Finalizado",
    interrompido: "Interrompido",
  };
  elementos.autoBadge.textContent = rotulos[estado] || estado;
  elementos.autoBadge.className = "selo";
  if (estado === "executando" || estado === "interrompido") {
    elementos.autoBadge.classList.add("selo-executando");
  } else if (estado === "finalizado") {
    elementos.autoBadge.classList.add("selo-verde");
  } else {
    elementos.autoBadge.classList.add("selo-neutro");
  }

  const total = Number(comparacao.total_execucoes) || 0;
  const concluidas = Number(comparacao.concluidas) || 0;
  elementos.barraComparacao.value = Number(comparacao.progresso) || 0;
  elementos.tempoComparacao.textContent = `${concluidas} de ${total} execuções`;

  if (estado === "executando" && comparacao.execucao_atual) {
    const atual = comparacao.execucao_atual;
    elementos.textoComparacao.textContent = `Execução ${atual.sequencia} de ${total} · ${
      atual.condicao.rotulo
    } · repetição ${atual.repeticao}`;
  } else if (estado === "interrompido") {
    elementos.textoComparacao.textContent = `Comparação interrompida · ${concluidas} de ${total} execuções concluídas`;
  } else if (estado === "finalizado") {
    elementos.textoComparacao.textContent = "Protocolo comparativo concluído.";
  } else {
    elementos.textoComparacao.textContent = "Aguardando início.";
  }

  if (comparacao.erro) {
    mostrarMensagemComparacao(
      `A comparação foi encerrada com erro: ${comparacao.erro}`,
      "erro"
    );
  }

  atualizarEstimativaComparacao(comparacao);
  renderizarResultadosAutomaticos(comparacao, dados);
}

function renderizarResultadosAutomaticos(comparacao, dados) {
  const execucoes = comparacao.resultados_individuais || [];
  const agregados = comparacao.agregados || [];
  appState.agregadosAuto = agregados;

  if (!execucoes.length) {
    elementos.autoResultadosVazio.hidden = false;
    elementos.autoResultados.hidden = true;
    elementos.autoAlerta.hidden = true;
    elementos.autoResumoProtocolo.textContent =
      comparacao.estado === "executando"
        ? "Preparando a primeira execução do protocolo."
        : comparacao.estado === "interrompido"
        ? "Comparação interrompida antes da conclusão da primeira execução."
        : "Nenhuma comparação automatizada concluída.";
    desenharGraficoComparacao([]);
    return;
  }

  elementos.autoResultadosVazio.hidden = true;
  elementos.autoResultados.hidden = false;

  const protocolo = comparacao.protocolo || {};
  const cenario = comparacao.cenario;
  const taxa = fmtDecimal.format(Number(protocolo.taxa_nominal_req_s || 0));
  const janela = fmtDecimal.format(Number(protocolo.janela_s || 0));
  elementos.autoResumoProtocolo.textContent = `${cenario?.rotulo || "—"} · ${
    comparacao.repeticoes
  } repetições × ${protocolo.condicoes?.length || 0} condições · ${
    comparacao.concluidas
  }/${comparacao.total_execucoes} execuções · ${taxa} req/s por cliente · janela de ${janela} s / limite ${
    protocolo.limite_por_janela ?? "—"
  }`;

  if (comparacao.estado === "interrompido") {
    elementos.autoAlerta.textContent = `Resultados parciais: ${comparacao.concluidas} de ${comparacao.total_execucoes} execuções previstas foram concluídas. O protocolo não foi finalizado; não trate a comparação como completa.`;
    elementos.autoAlerta.hidden = false;
  } else if (comparacao.estado === "executando") {
    elementos.autoAlerta.textContent = `Coleta em andamento: os valores abaixo são parciais (${comparacao.concluidas} de ${comparacao.total_execucoes} execuções).`;
    elementos.autoAlerta.hidden = false;
  } else {
    elementos.autoAlerta.hidden = true;
  }

  renderizarCardsAgregados(agregados);
  renderizarTabelaAgregados(agregados);
  renderizarTabelaIndividuais(execucoes);
  desenharGraficoComparacao(agregados);
}

function renderizarCardsAgregados(agregados) {
  elementos.cardsAgregados.replaceChildren();
  agregados.forEach((item) => {
    const condicao = item.condicao;
    const metricas = item.metricas;
    const taxa = metricas.taxa_sucesso_legitimo;
    const card = document.createElement("article");
    card.className = `agregado-card agregado-${condicao.cor}`;

    const topo = document.createElement("div");
    topo.className = "agregado-topo";
    const titulo = document.createElement("h3");
    titulo.textContent = condicao.rotulo;
    const amostras = document.createElement("span");
    amostras.textContent = `${item.execucoes} exec.`;
    topo.appendChild(titulo);
    topo.appendChild(amostras);

    const valor = document.createElement("strong");
    valor.className = "agregado-taxa";
    valor.textContent =
      taxa.media === null ? "—" : `${fmtDecimal.format(Number(taxa.media))}%`;

    const faixa = document.createElement("span");
    faixa.className = "agregado-faixa";
    faixa.textContent =
      taxa.media === null
        ? "sem amostras"
        : `faixa ${fmtDecimal.format(Number(taxa.minimo))}–${fmtDecimal.format(
            Number(taxa.maximo)
          )}% · dp ${fmtDecimal.format(
            Number(taxa.desvio_padrao)
          )} p.p.`;

    const lista = document.createElement("dl");
    lista.className = "agregado-metricas";
    lista.appendChild(
      parMetrica(
        "Sucessos",
        formatarMedia(metricas.sucessos_total.media, 1, "")
      )
    );
    lista.appendChild(
      parMetrica("429", formatarMedia(metricas.rejeitados_429.media, 1, ""))
    );
    lista.appendChild(
      parMetrica("503", formatarMedia(metricas.falhas_503.media, 1, ""))
    );
    lista.appendChild(
      parMetrica("p95 leg.", formatarMs(metricas.p95_legitimo_ms.media))
    );

    card.appendChild(topo);
    card.appendChild(valor);
    card.appendChild(faixa);
    card.appendChild(lista);
    elementos.cardsAgregados.appendChild(card);
  });
}

function parMetrica(rotulo, valor) {
  const grupo = document.createElement("div");
  const termo = document.createElement("dt");
  termo.textContent = rotulo;
  const definicao = document.createElement("dd");
  definicao.textContent = valor;
  grupo.appendChild(termo);
  grupo.appendChild(definicao);
  return grupo;
}

function formatarMedia(valor, casas = 1, sufixo = "") {
  if (valor === null || valor === undefined || Number.isNaN(Number(valor))) {
    return "—";
  }
  const formatador = new Intl.NumberFormat("pt-BR", {
    minimumFractionDigits: casas,
    maximumFractionDigits: casas,
  });
  return `${formatador.format(Number(valor))}${sufixo}`;
}

function renderizarTabelaAgregados(agregados) {
  const corpo = elementos.tabelaAgregados;
  corpo.replaceChildren();

  agregados.forEach((item) => {
    const condicao = item.condicao;
    const metricas = item.metricas;
    const taxa = metricas.taxa_sucesso_legitimo;
    const linha = document.createElement("tr");

    const nome = document.createElement("td");
    const etiqueta = document.createElement("span");
    etiqueta.className = "etiqueta";
    etiqueta.textContent = condicao.rotulo;
    nome.appendChild(etiqueta);

    linha.appendChild(nome);
    linha.appendChild(celulaTexto(String(item.execucoes), "numero"));
    linha.appendChild(
      celulaTexto(
        taxa.media === null
          ? "—"
          : `${fmtDecimal.format(Number(taxa.media))}%`,
        "numero"
      )
    );
    const variacao = document.createElement("td");
    variacao.className = "numero celula-variacao";
    variacao.textContent =
      taxa.media === null
        ? "—"
        : `${fmtDecimal.format(Number(taxa.minimo))}–${fmtDecimal.format(
            Number(taxa.maximo)
          )} p.p.`;
    linha.appendChild(variacao);
    const desvio = document.createElement("td");
    desvio.className = "numero celula-desvio";
    desvio.textContent =
      taxa.media === null
        ? "—"
        : `±${fmtDecimal.format(Number(taxa.desvio_padrao))}`;
    linha.appendChild(desvio);
    linha.appendChild(
      celulaTexto(formatarMedia(metricas.sucessos_total.media, 1, ""), "numero")
    );
    linha.appendChild(
      celulaTexto(formatarMedia(metricas.rejeitados_429.media, 1, ""), "numero")
    );
    linha.appendChild(
      celulaTexto(formatarMedia(metricas.falhas_503.media, 1, ""), "numero")
    );
    linha.appendChild(
      celulaTexto(formatarMs(metricas.p50_legitimo_ms.media), "numero")
    );
    const p95 = metricas.p95_legitimo_ms;
    linha.appendChild(
      celulaTexto(
        p95.media === null
          ? "—"
          : `${formatarMs(p95.media)} (${formatarMs(
              p95.minimo
            )}–${formatarMs(p95.maximo)})`,
        "numero"
      )
    );
    corpo.appendChild(linha);
  });
}

function renderizarTabelaIndividuais(execucoes) {
  const corpo = elementos.tabelaIndividuais;
  corpo.replaceChildren();

  execucoes.forEach((execucao) => {
    const legitimo = execucao.legitimo || {};
    const total = execucao.total || {};
    const condicao = execucao.condicao || {};
    const linha = document.createElement("tr");
    linha.appendChild(celulaTexto(String(execucao.sequencia), "numero"));
    linha.appendChild(celulaTexto(String(execucao.repeticao), "numero"));
    linha.appendChild(celulaTexto(condicao.rotulo || "—"));
    linha.appendChild(
      celulaTexto(
        legitimo.total > 0
          ? `${fmtDecimal.format(Number(legitimo.taxa_sucesso))}%`
          : "—",
        "numero"
      )
    );
    linha.appendChild(
      celulaTexto(fmtInteiro.format(Number(total.sucesso || 0)), "numero")
    );
    linha.appendChild(
      celulaTexto(fmtInteiro.format(Number(total.rejeitado || 0)), "numero")
    );
    linha.appendChild(
      celulaTexto(fmtInteiro.format(Number(total.falha_capacidade || 0)), "numero")
    );
    linha.appendChild(
      celulaTexto(formatarMs(legitimo.latencia_p50_ms), "numero")
    );
    linha.appendChild(
      celulaTexto(formatarMs(legitimo.latencia_p95_ms), "numero")
    );
    linha.appendChild(
      celulaTexto(
        `${fmtDecimal.format(Number(execucao.duracao_medida_s || 0))} s`,
        "numero"
      )
    );
    corpo.appendChild(linha);
  });
}

function celulaTexto(texto, classe = "") {
  const celula = document.createElement("td");
  if (classe) {
    celula.className = classe;
  }
  celula.textContent = texto;
  return celula;
}

function desenharGraficoComparacao(agregados) {
  const preparado = prepararCanvas(elementos.canvasComparacao);
  if (!preparado) {
    return;
  }
  const { ctx, largura, altura } = preparado;
  const margem = { topo: 24, direita: 14, baixo: 38, esquerda: 44 };
  const areaLargura = largura - margem.esquerda - margem.direita;
  const areaAltura = altura - margem.topo - margem.baixo;
  const validos = (agregados || []).filter((item) => item.execucoes > 0);
  if (!validos.length) {
    desenharMensagemCentral(
      ctx,
      largura,
      altura,
      "Aguardando execuções para comparar as mitigações."
    );
    return;
  }

  ctx.save();
  ctx.font = '11px "Segoe UI", sans-serif';
  ctx.textBaseline = "middle";
  for (let indice = 0; indice <= 4; indice += 1) {
    const valor = indice * 25;
    const y = margem.topo + areaAltura - (valor / 100) * areaAltura;
    ctx.strokeStyle = "rgba(255, 255, 255, 0.07)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(margem.esquerda, y + 0.5);
    ctx.lineTo(margem.esquerda + areaLargura, y + 0.5);
    ctx.stroke();
    ctx.fillStyle = "rgba(138, 143, 150, 0.9)";
    ctx.textAlign = "right";
    ctx.fillText(`${valor}%`, margem.esquerda - 7, y);
  }
  ctx.restore();

  const espaco = areaLargura / validos.length;
  const larguraBarra = Math.min(72, espaco * 0.48);
  validos.forEach((item, indice) => {
    const condicao = item.condicao;
    const taxa = item.metricas.taxa_sucesso_legitimo;
    const centro = margem.esquerda + indice * espaco + espaco / 2;
    const x = centro - larguraBarra / 2;
    const cor = CORES_CONDICAO[condicao.chave] || "#8a8f96";

    if (taxa.media === null) {
      ctx.fillStyle = "rgba(138, 143, 150, 0.9)";
      ctx.font = '11px "Segoe UI", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("sem dados", centro, margem.topo + areaAltura - 12);
      return;
    }

    const media = Math.max(0, Math.min(100, Number(taxa.media)));
    const minimo = Math.max(0, Math.min(100, Number(taxa.minimo)));
    const maximo = Math.max(0, Math.min(100, Number(taxa.maximo)));
    const alturaBarra = (media / 100) * areaAltura;
    const y = margem.topo + areaAltura - alturaBarra;

    ctx.fillStyle = cor;
    ctx.globalAlpha = 0.8;
    ctx.fillRect(x, y, larguraBarra, alturaBarra);
    ctx.globalAlpha = 1;

    const yMin = margem.topo + areaAltura - (minimo / 100) * areaAltura;
    const yMax = margem.topo + areaAltura - (maximo / 100) * areaAltura;
    ctx.strokeStyle = cor;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(centro, yMin);
    ctx.lineTo(centro, yMax);
    ctx.moveTo(centro - 6, yMin);
    ctx.lineTo(centro + 6, yMin);
    ctx.moveTo(centro - 6, yMax);
    ctx.lineTo(centro + 6, yMax);
    ctx.stroke();

    ctx.fillStyle = "#e6e6e6";
    ctx.font = 'bold 12px "Segoe UI", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(
      `${fmtDecimal.format(media)}%`,
      centro,
      Math.min(y, yMax) - 6
    );

    ctx.fillStyle = "rgba(138, 143, 150, 0.95)";
    ctx.font = '11px "Segoe UI", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillText(
      NOMES_CURTOS_CONDICAO[condicao.chave] || condicao.rotulo,
      centro,
      margem.topo + areaAltura + 10
    );
    ctx.fillStyle = "rgba(138, 143, 150, 0.7)";
    ctx.font = '10px "Segoe UI", sans-serif';
    ctx.fillText(
      `n=${item.execucoes}`,
      centro,
      margem.topo + areaAltura + 24
    );
  });
}

function atualizarEstimativaComparacao(comparacao = null) {
  if (!appState.dados || !elementos.estimativaAuto) {
    return;
  }
  const atual =
    comparacao || appState.dados.comparacao_automatica || {};
  let cenario = null;
  if (atual.estado === "executando" && atual.cenario) {
    cenario = atual.cenario;
  } else {
    const radio = document.querySelector('input[name="cenario"]:checked');
    cenario = radio
      ? appState.dados.cenarios.find((item) => item.chave === radio.value)
      : null;
  }
  const repeticoes = Number(elementos.repeticoes.value) || 0;
  if (!cenario || !repeticoes) {
    elementos.estimativaAuto.textContent = "—";
    return;
  }
  const condicoes = appState.dados.condicoes.length;
  const total = condicoes * repeticoes;
  const intervalo =
    Number(atual.protocolo?.intervalo_entre_execucoes_s) || 0;
  const segundos =
    total * Number(cenario.duracao_s) + Math.max(0, total - 1) * intervalo;
  elementos.estimativaAuto.textContent = `${total} execuções · duração estimada de ${formatarDuracao(
    segundos
  )}`;
}

function formatarDuracao(segundos) {
  const total = Math.max(0, Math.round(segundos));
  if (total < 60) {
    return `${total} s`;
  }
  const minutos = Math.floor(total / 60);
  const resto = total % 60;
  return `${minutos} min ${resto} s`;
}

function mostrarMensagemComparacao(texto, tipo) {
  const caixa = elementos.mensagemComparacao;
  if (!texto) {
    caixa.hidden = true;
    caixa.textContent = "";
    caixa.className = "mensagem";
    return;
  }
  caixa.textContent = texto;
  caixa.className = `mensagem mensagem-${tipo === "erro" ? "erro" : "sucesso"}`;
  caixa.hidden = false;
}

async function iniciarComparacao() {
  if (appState.ocupado) {
    return;
  }
  const selecionado = document.querySelector(
    'input[name="cenario"]:checked'
  );
  if (!selecionado) {
    mostrarMensagemComparacao("Selecione um cenário antes de comparar.", "erro");
    return;
  }
  const repeticoes = Number(elementos.repeticoes.value);
  appState.ocupado = true;
  elementos.btnComparar.textContent = "Iniciando…";
  sincronizarControles(
    appState.dados?.experimento || { estado: "ocioso" },
    appState.ultimoEstadoExperimento
  );
  mostrarMensagemComparacao("", null);

  try {
    const dados = await enviarComando("/api/comparacao/iniciar", {
      cenario: selecionado.value,
      repeticoes,
    });
    mostrarMensagemComparacao(
      dados.mensagem || "Comparação automatizada iniciada.",
      "sucesso"
    );
    await buscarEstado();
  } catch (erro) {
    mostrarMensagemComparacao(erro.message, "erro");
  } finally {
    appState.ocupado = false;
    elementos.btnComparar.textContent = "Iniciar comparação";
    if (appState.dados) {
      renderizar(appState.dados);
    }
  }
}

async function pararComparacao() {
  if (appState.ocupado) {
    return;
  }
  appState.ocupado = true;
  elementos.btnPararComparacao.textContent = "Parando…";
  sincronizarControles(
    appState.dados?.experimento || { estado: "ocioso" },
    appState.ultimoEstadoExperimento
  );

  try {
    const dados = await enviarComando("/api/comparacao/parar");
    mostrarMensagemComparacao(
      dados.mensagem || "Comparação interrompida.",
      "sucesso"
    );
    await buscarEstado();
  } catch (erro) {
    mostrarMensagemComparacao(erro.message, "erro");
  } finally {
    appState.ocupado = false;
    elementos.btnPararComparacao.textContent = "Parar comparação";
    if (appState.dados) {
      renderizar(appState.dados);
    }
  }
}

async function acessarServico() {
  if (elementos.btnLegitimo.disabled) {
    return;
  }
  elementos.btnLegitimo.disabled = true;
  elementos.btnLegitimo.textContent = "Consultando o serviço…";
  const inicio = performance.now();

  try {
    const resposta = await fetch("/api/servico", {
      cache: "no-store",
      headers: { Accept: "application/json" },
    });
    const duracao = performance.now() - inicio;
    let corpo = {};
    try {
      corpo = await resposta.json();
    } catch (_erro) {
      corpo = {};
    }

    if (resposta.status === 200) {
      mostrarResultadoLegitimo(
        "ok",
        "Serviço disponível",
        duracao,
        `HTTP 200 · processamento sintético de ${
          corpo.processamento_simulado_ms ?? "—"
        } ms`
      );
    } else if (resposta.status === 429) {
      const algoritmo = corpo.algoritmo
        ? algoritmoPorChave(corpo.algoritmo)?.rotulo || corpo.algoritmo
        : "o limitador";
      mostrarResultadoLegitimo(
        "alerta",
        "Requisição limitada",
        duracao,
        `HTTP 429 · ${algoritmo} recusou a requisição deste cliente.`
      );
    } else if (resposta.status === 503) {
      mostrarResultadoLegitimo(
        "erro",
        "Serviço indisponível",
        duracao,
        "HTTP 503 · a capacidade de atendimento estava esgotada."
      );
    } else {
      mostrarResultadoLegitimo(
        "erro",
        `Resposta HTTP ${resposta.status}`,
        duracao,
        corpo.mensagem || "Resposta inesperada do serviço."
      );
    }
  } catch (_erro) {
    const duracao = performance.now() - inicio;
    mostrarResultadoLegitimo(
      "erro",
      "Falha de transporte",
      duracao,
      "O navegador não conseguiu concluir a requisição ao serviço local."
    );
  } finally {
    elementos.btnLegitimo.disabled = false;
    elementos.btnLegitimo.textContent = "Acessar o serviço agora";
    buscarEstado();
  }
}

function mostrarResultadoLegitimo(tipo, titulo, duracao, detalhe) {
  const caixa = document.createElement("div");
  caixa.className = "resultado-item";

  const topo = document.createElement("div");
  topo.className = "resultado-topo";

  const status = document.createElement("span");
  status.className = `status-resultado status-${tipo}`;
  status.textContent = titulo;

  const tempo = document.createElement("span");
  tempo.className = "resultado-tempo";
  tempo.textContent = `${fmtDecimal.format(duracao)} ms`;

  const texto = document.createElement("p");
  texto.className = "resultado-detalhe";
  texto.textContent = `Medição do navegador: ${detalhe}`;

  topo.appendChild(status);
  topo.appendChild(tempo);
  caixa.appendChild(topo);
  caixa.appendChild(texto);
  elementos.resultadoLegitimo.replaceChildren(caixa);
}

async function iniciarExperimento(evento) {
  evento.preventDefault();
  if (appState.ocupado) {
    return;
  }
  const selecionado = document.querySelector(
    'input[name="cenario"]:checked'
  );
  if (!selecionado) {
    mostrarMensagem("Selecione um cenário antes de iniciar.", "erro");
    return;
  }

  appState.ocupado = true;
  sincronizarControles(
    appState.dados?.experimento || { estado: "ocioso" },
    appState.ultimoEstadoExperimento
  );
  elementos.btnIniciar.textContent = "Iniciando…";
  mostrarMensagem("", null);

  try {
    const dados = await enviarComando("/api/experimento/iniciar", {
      cenario: selecionado.value,
      protecao: elementos.protecao.checked,
      algoritmo: elementos.protecao.checked
        ? elementos.algoritmo.value
        : null,
    });
    mostrarMensagem(
      dados.mensagem ||
        "Experimento iniciado. Acompanhe as métricas em tempo real.",
      "sucesso"
    );
    await buscarEstado();
  } catch (erro) {
    mostrarMensagem(erro.message, "erro");
  } finally {
    appState.ocupado = false;
    elementos.btnIniciar.textContent = "Iniciar experimento";
    if (appState.dados) {
      renderizar(appState.dados);
    }
  }
}

async function pararExperimento() {
  if (appState.ocupado) {
    return;
  }
  appState.ocupado = true;
  elementos.btnParar.textContent = "Parando…";
  sincronizarControles(
    appState.dados?.experimento || { estado: "ocioso" },
    appState.ultimoEstadoExperimento
  );

  try {
    const dados = await enviarComando("/api/experimento/parar");
    mostrarMensagem(
      dados.mensagem || "Experimento interrompido.",
      "sucesso"
    );
    await buscarEstado();
  } catch (erro) {
    mostrarMensagem(erro.message, "erro");
  } finally {
    appState.ocupado = false;
    elementos.btnParar.textContent = "Parar";
    if (appState.dados) {
      renderizar(appState.dados);
    }
  }
}

async function reiniciarLaboratorio() {
  if (appState.ocupado) {
    return;
  }
  const confirmado = window.confirm(
    "Reiniciar o laboratório apaga as métricas, a comparação manual e a comparação automatizada. Deseja continuar?"
  );
  if (!confirmado) {
    return;
  }
  appState.ocupado = true;
  elementos.btnReiniciar.textContent = "Reiniciando…";
  mostrarMensagemComparacao("", null);
  sincronizarControles(
    appState.dados?.experimento || { estado: "ocioso" },
    appState.ultimoEstadoExperimento
  );

  try {
    const dados = await enviarComando("/api/laboratorio/reiniciar");
    mostrarMensagem(
      dados.mensagem || "Laboratório reiniciado.",
      "sucesso"
    );
    await buscarEstado();
  } catch (erro) {
    mostrarMensagem(erro.message, "erro");
  } finally {
    appState.ocupado = false;
    elementos.btnReiniciar.textContent = "Reiniciar laboratório";
    if (appState.dados) {
      renderizar(appState.dados);
    }
  }
}

async function enviarComando(url, corpo) {
  const opcoes = {
    method: "POST",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(corpo || {}),
  };
  const resposta = await fetch(url, opcoes);
  let dados = {};
  try {
    dados = await resposta.json();
  } catch (_erro) {
    dados = {};
  }
  if (!resposta.ok) {
    throw new Error(
      dados.erro || `Não foi possível concluir a ação (HTTP ${resposta.status}).`
    );
  }
  return dados;
}

function mostrarMensagem(texto, tipo) {
  const caixa = elementos.mensagemControle;
  if (!texto) {
    caixa.hidden = true;
    caixa.textContent = "";
    caixa.className = "mensagem";
    return;
  }
  caixa.textContent = texto;
  caixa.className = `mensagem mensagem-${tipo === "erro" ? "erro" : "sucesso"}`;
  caixa.hidden = false;
}

function desenharGraficos(serie) {
  desenharGraficoLatencia(serie);
  desenharGraficoResultados(serie);
}

function prepararCanvas(canvas) {
  if (!canvas) {
    return null;
  }
  const largura = canvas.clientWidth;
  const altura = canvas.clientHeight;
  if (largura < 20 || altura < 20) {
    return null;
  }
  const proporcao = window.devicePixelRatio || 1;
  const novaLargura = Math.round(largura * proporcao);
  const novaAltura = Math.round(altura * proporcao);
  if (canvas.width !== novaLargura || canvas.height !== novaAltura) {
    canvas.width = novaLargura;
    canvas.height = novaAltura;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(proporcao, 0, 0, proporcao, 0, 0);
  ctx.clearRect(0, 0, largura, altura);
  return { ctx, largura, altura };
}

function desenharGraficoLatencia(serie) {
  const preparado = prepararCanvas(elementos.canvasLatencia);
  if (!preparado) {
    return;
  }
  const { ctx, largura, altura } = preparado;
  const margem = { topo: 16, direita: 12, baixo: 28, esquerda: 48 };
  const areaLargura = largura - margem.esquerda - margem.direita;
  const areaAltura = altura - margem.topo - margem.baixo;
  const temDados = serie.some(
    (ponto) =>
      ponto.latencia_media_ms !== null || ponto.latencia_p95_ms !== null
  );

  const valores = [];
  serie.forEach((ponto) => {
    if (ponto.latencia_media_ms !== null) {
      valores.push(Number(ponto.latencia_media_ms));
    }
    if (ponto.latencia_p95_ms !== null) {
      valores.push(Number(ponto.latencia_p95_ms));
    }
  });
  const maximo = escalaAgradavel(Math.max(10, ...valores));
  desenharEixos(
    ctx,
    margem,
    areaLargura,
    areaAltura,
    maximo,
    (valor) => `${Math.round(valor)} ms`,
    serie
  );

  if (!temDados) {
    desenharMensagemCentral(
      ctx,
      largura,
      altura,
      "Aguardando respostas bem-sucedidas para medir a latência."
    );
    return;
  }

  const pontosMedia = [];
  const pontosP95 = [];
  serie.forEach((ponto, indice) => {
    const x =
      margem.esquerda +
      (serie.length === 1 ? 0 : (indice / (serie.length - 1)) * areaLargura);
    pontosMedia.push(
      ponto.latencia_media_ms === null
        ? { x, y: null }
        : {
            x,
            y:
              margem.topo +
              areaAltura -
              (Number(ponto.latencia_media_ms) / maximo) * areaAltura,
          }
    );
    pontosP95.push(
      ponto.latencia_p95_ms === null
        ? { x, y: null }
        : {
            x,
            y:
              margem.topo +
              areaAltura -
              (Number(ponto.latencia_p95_ms) / maximo) * areaAltura,
          }
    );
  });

  desenharLinha(ctx, pontosMedia, "#4f9d69", 2.2, []);
  desenharLinha(ctx, pontosP95, "#d39b2d", 1.6, [4, 4]);
}

function desenharGraficoResultados(serie) {
  const preparado = prepararCanvas(elementos.canvasResultados);
  if (!preparado) {
    return;
  }
  const { ctx, largura, altura } = preparado;
  const margem = { topo: 16, direita: 12, baixo: 28, esquerda: 44 };
  const areaLargura = largura - margem.esquerda - margem.direita;
  const areaAltura = altura - margem.topo - margem.baixo;
  const maximo = escalaAgradavel(
    Math.max(5, ...serie.map((ponto) => Number(ponto.total) || 0))
  );

  desenharEixos(
    ctx,
    margem,
    areaLargura,
    areaAltura,
    maximo,
    (valor) => `${Math.round(valor)}`,
    serie
  );

  const temDados = serie.some((ponto) => ponto.total > 0);
  if (!temDados) {
    desenharMensagemCentral(
      ctx,
      largura,
      altura,
      "Aguardando requisições para desenhar os resultados."
    );
    return;
  }

  const espaco = areaLargura / serie.length;
  const larguraBarra = Math.max(2, espaco * 0.62);
  const cores = ["#4f9d69", "#d39b2d", "#d0605e"];

  serie.forEach((ponto, indice) => {
    const x = margem.esquerda + indice * espaco + (espaco - larguraBarra) / 2;
    const segmentos = [
      Number(ponto.sucesso) || 0,
      Number(ponto.rejeitado) || 0,
      Number(ponto.falhas) || 0,
    ];
    let acumulado = 0;
    segmentos.forEach((valor, posicao) => {
      if (!valor) {
        return;
      }
      const alturaBarra = (valor / maximo) * areaAltura;
      const y =
        margem.topo + areaAltura - ((acumulado + valor) / maximo) * areaAltura;
      ctx.fillStyle = cores[posicao];
      ctx.globalAlpha = 0.88;
      ctx.fillRect(x, y, larguraBarra, Math.max(1, alturaBarra));
      ctx.globalAlpha = 1;
      acumulado += valor;
    });
  });
}

function desenharEixos(ctx, margem, areaLargura, areaAltura, maximo, rotuloY, serie) {
  const linhas = 4;
  ctx.save();
  ctx.font = '11px "Segoe UI", sans-serif';
  ctx.textBaseline = "middle";
  for (let indice = 0; indice <= linhas; indice += 1) {
    const fracao = indice / linhas;
    const y = margem.topo + areaAltura - fracao * areaAltura;
    ctx.strokeStyle = "rgba(255, 255, 255, 0.07)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(margem.esquerda, y + 0.5);
    ctx.lineTo(margem.esquerda + areaLargura, y + 0.5);
    ctx.stroke();
    ctx.fillStyle = "rgba(138, 143, 150, 0.9)";
    ctx.textAlign = "right";
    ctx.fillText(rotuloY(maximo * fracao), margem.esquerda - 7, y);
  }

  if (serie.length) {
    ctx.fillStyle = "rgba(138, 143, 150, 0.9)";
    ctx.textBaseline = "top";
    const indices = [0, Math.floor((serie.length - 1) / 2), serie.length - 1];
    indices.forEach((indice, posicao) => {
      const x =
        margem.esquerda +
        (serie.length === 1
          ? 0
          : (indice / (serie.length - 1)) * areaLargura);
      ctx.textAlign = posicao === 0 ? "left" : posicao === 2 ? "right" : "center";
      const data = new Date(serie[indice].segundo * 1000);
      ctx.fillText(
        fmtHora.format(data),
        x,
        margem.topo + areaAltura + 9
      );
    });
  }
  ctx.restore();
}

function desenharLinha(ctx, pontos, cor, espessura, tracejado) {
  ctx.save();
  ctx.strokeStyle = cor;
  ctx.lineWidth = espessura;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.setLineDash(tracejado);
  let desenhando = false;
  pontos.forEach((ponto) => {
    if (ponto.y === null) {
      desenhando = false;
      return;
    }
    if (!desenhando) {
      ctx.beginPath();
      ctx.moveTo(ponto.x, ponto.y);
      desenhando = true;
    } else {
      ctx.lineTo(ponto.x, ponto.y);
    }
  });
  ctx.stroke();
  ctx.restore();
}

function desenharMensagemCentral(ctx, largura, altura, mensagem) {
  ctx.save();
  ctx.fillStyle = "rgba(138, 143, 150, 0.92)";
  ctx.font = '12px "Segoe UI", sans-serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(mensagem, largura / 2, altura / 2);
  ctx.restore();
}

function escalaAgradavel(valor) {
  if (!Number.isFinite(valor) || valor <= 0) {
    return 10;
  }
  const potencia = Math.pow(10, Math.floor(Math.log10(valor)));
  const base = valor / potencia;
  let fator = 10;
  if (base <= 1) {
    fator = 1;
  } else if (base <= 2) {
    fator = 2;
  } else if (base <= 5) {
    fator = 5;
  }
  return fator * potencia;
}
