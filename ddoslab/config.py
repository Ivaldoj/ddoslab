"""Configuração fixa, algoritmos e limites de segurança do DDoSLab."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    """Descreve um cenário de carga controlado e imutável."""

    key: str
    label: str
    description: str
    clients: int
    rate_per_client: int
    duration_s: int

    @property
    def planned_requests(self) -> int:
        """Volume máximo planejado para o gerador de carga."""
        return self.clients * self.rate_per_client * self.duration_s

    def as_dict(self) -> dict[str, object]:
        return {
            "chave": self.key,
            "rotulo": self.label,
            "descricao": self.description,
            "clientes_virtuais": self.clients,
            "taxa_por_cliente": self.rate_per_client,
            "duracao_s": self.duration_s,
            "total_planejado": self.planned_requests,
        }


@dataclass(frozen=True)
class MitigationAlgorithm:
    """Metadados de um algoritmo de limitação de taxa."""

    key: str
    label: str
    short_label: str
    description: str
    advantage: str
    limitation: str
    applicability: str
    accent: str

    def as_dict(self) -> dict[str, object]:
        return {
            "chave": self.key,
            "rotulo": self.label,
            "rotulo_curto": self.short_label,
            "descricao": self.description,
            "vantagem": self.advantage,
            "limitacao": self.limitation,
            "aplicabilidade": self.applicability,
            "cor": self.accent,
        }


@dataclass(frozen=True)
class AttackScenario:
    """Cenário fixo de ataque de recurso no laboratório local."""

    key: str
    label: str
    description: str
    kind: str
    clients: int
    duration_s: int
    slow_connections_per_client: int = 0
    slow_hold_s: float = 0.0
    slow_header_interval_s: float = 0.0
    rate_per_client: int = 0
    processing_ms: int = 0
    processing_jitter_ms: int = 0

    @property
    def planned_work(self) -> int:
        """Trabalho máximo planejado, apenas como configuração do gerador."""
        if self.kind == "lento":
            waves = max(1, int(self.duration_s / max(0.1, self.slow_hold_s)))
            return self.clients * self.slow_connections_per_client * waves
        return self.clients * self.rate_per_client * self.duration_s

    def as_dict(self) -> dict[str, object]:
        return {
            "chave": self.key,
            "rotulo": self.label,
            "descricao": self.description,
            "tipo": self.kind,
            "clientes": self.clients,
            "duracao_s": self.duration_s,
            "conexoes_por_cliente": self.slow_connections_per_client,
            "retencao_s": self.slow_hold_s,
            "intervalo_cabecalhos_s": self.slow_header_interval_s,
            "taxa_por_cliente": self.rate_per_client,
            "processamento_ms": self.processing_ms,
            "processamento_jitter_ms": self.processing_jitter_ms,
            "processamento_min_ms": max(0, self.processing_ms - self.processing_jitter_ms),
            "processamento_max_ms": self.processing_ms + self.processing_jitter_ms,
            "volume_planejado": self.planned_work,
        }


@dataclass(frozen=True)
class Condition:
    """Condição comparável: linha de base ou uma mitigação."""

    key: str
    label: str
    description: str
    algorithm_key: str | None
    accent: str

    def as_dict(self) -> dict[str, object]:
        return {
            "chave": self.key,
            "rotulo": self.label,
            "descricao": self.description,
            "algoritmo": self.algorithm_key,
            "cor": self.accent,
        }


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        key="moderado",
        label="Carga moderada",
        description="Poucos clientes virtuais para observar o comportamento inicial.",
        clients=4,
        rate_per_client=4,
        duration_s=10,
    ),
    Scenario(
        key="elevado",
        label="Carga elevada",
        description="Cenário recomendado para comparar com e sem proteção.",
        clients=6,
        rate_per_client=8,
        duration_s=15,
    ),
    Scenario(
        key="pico",
        label="Pico controlado",
        description="Maior volume permitido pelo laboratório, ainda com limites rígidos.",
        clients=8,
        rate_per_client=10,
        duration_s=20,
    ),
)


ALGORITHMS: tuple[MitigationAlgorithm, ...] = (
    MitigationAlgorithm(
        key="token_bucket",
        label="Balde de fichas",
        short_label="Balde de fichas",
        description=(
            "Mantém um saldo de fichas por cliente. A taxa nominal é de "
            "2 req/s e a capacidade permite até 2 requisições imediatas."
        ),
        advantage=(
            "Suaviza a taxa ao longo do tempo e tem memória O(1) por cliente."
        ),
        limitation=(
            "Permite uma pequena rajada inicial e depende de um relógio "
            "monotônico para repor as fichas."
        ),
        applicability=(
            "APIs e serviços que precisam de limite contínuo com rajadas curtas."
        ),
        accent="teal",
    ),
    MitigationAlgorithm(
        key="fixed_window",
        label="Janela fixa",
        short_label="Janela fixa",
        description=(
            "Conta requisições em janelas fixas de 1 s. O limite é de "
            "2 requisições por janela e o contador reinicia na janela seguinte."
        ),
        advantage=(
            "Implementação simples, previsível e com estado O(1) por cliente."
        ),
        limitation=(
            "Pode aceitar rajadas na fronteira entre duas janelas, quando o "
            "contador zera."
        ),
        applicability=(
            "Proteções simples e cotas administrativas de baixo custo."
        ),
        accent="ambar",
    ),
    MitigationAlgorithm(
        key="sliding_window",
        label="Janela deslizante",
        short_label="Janela deslizante",
        description=(
            "Registra os instantes das requisições aceitas e limita a "
            "2 requisições em qualquer janela móvel de 1 s."
        ),
        advantage=(
            "Evita a rajada de fronteira da janela fixa e mantém a taxa "
            "observada mais próxima do limite em qualquer instante."
        ),
        limitation=(
            "Precisa armazenar os instantes recentes por cliente; o custo de "
            "memória cresce com o limite da janela."
        ),
        applicability=(
            "APIs sensíveis a rajadas e cenários em que a precisão temporal "
            "importa mais que o custo de memória."
        ),
        accent="azul",
    ),
)

ALGORITHM_KEYS: tuple[str, ...] = tuple(
    algorithm.key for algorithm in ALGORITHMS
)

CONDITIONS: tuple[Condition, ...] = (
    Condition(
        key="sem_protecao",
        label="Sem proteção",
        description="Referência sem limitador por cliente.",
        algorithm_key=None,
        accent="neutro",
    ),
    *(
        Condition(
            key=algorithm.key,
            label=algorithm.label,
            description=algorithm.description,
            algorithm_key=algorithm.key,
            accent=algorithm.accent,
        )
        for algorithm in ALGORITHMS
    ),
)


ATTACK_SCENARIOS: tuple[AttackScenario, ...] = (
    AttackScenario(
        key="lento",
        label="Ataque lento",
        description=(
            "Poucos clientes abrem conexões e enviam cabeçalhos parciais aos "
            "poucos, mantendo conexões ocupadas por alguns segundos."
        ),
        kind="lento",
        clients=4,
        duration_s=10,
        slow_connections_per_client=2,
        slow_hold_s=3.0,
        slow_header_interval_s=0.5,
    ),
    AttackScenario(
        key="caro",
        label="Requisição cara",
        description=(
            "Poucos clientes enviam requisições em taxa baixa, mas cada "
            "requisição ocupa uma vaga de processamento por cerca de 1,2 s, "
            "com variação aleatória."
        ),
        kind="caro",
        clients=6,
        duration_s=10,
        rate_per_client=1,
        processing_ms=1200,
        processing_jitter_ms=300,
    ),
)


@dataclass(frozen=True)
class Settings:
    """Parâmetros fixos do laboratório.

    Não existe campo de alvo externo: o gerador sempre usa o próprio servidor
    Flask em 127.0.0.1. Os valores abaixo também funcionam como travas de
    segurança para qualquer chamada da interface.
    """

    host: str = "127.0.0.1"
    port: int = 5000
    service_path: str = "/api/servico"
    max_concurrent: int = 4
    processing_ms: int = 180
    processing_jitter_ms: int = 60
    rate_limit_per_second: float = 2.0
    rate_limit_burst: int = 2
    window_seconds: float = 1.0
    legit_probe_interval_s: float = 1.0
    client_timeout_s: float = 3.0
    max_clients: int = 8
    max_rate_per_client: int = 10
    max_duration_s: int = 20
    max_planned_requests: int = 1600
    comparison_repetitions: tuple[int, ...] = (4, 8)
    comparison_default_repetitions: int = 4
    max_comparison_repetitions: int = 8
    comparison_settle_s: float = 0.4
    attack_settle_s: float = 0.5
    attack_repetitions: tuple[int, ...] = (4,)
    attack_default_repetitions: int = 4
    slow_detection_threshold_s: float = 0.15
    slow_header_timeout_s: float = 1.5
    slow_safety_timeout_s: float = 12.0
    slow_max_connections_per_client: int = 1
    slow_max_service_connections: int = 6
    slow_max_total_connections: int = 24
    slow_pause_between_waves_s: float = 0.4
    expensive_processing_ms: int = 1200
    expensive_processing_jitter_ms: int = 300
    max_attack_clients: int = 6
    max_attack_duration_s: int = 12
    scenarios: tuple[Scenario, ...] = SCENARIOS
    algorithms: tuple[MitigationAlgorithm, ...] = ALGORITHMS
    conditions: tuple[Condition, ...] = CONDITIONS
    attack_scenarios: tuple[AttackScenario, ...] = ATTACK_SCENARIOS

    def __post_init__(self) -> None:
        if self.host != "127.0.0.1":
            raise ValueError("O laboratório só pode escutar em 127.0.0.1.")
        if self.max_concurrent < 1:
            raise ValueError("O limite de concorrência deve ser positivo.")
        if self.processing_ms < 1:
            raise ValueError("O processamento simulado deve ser positivo.")
        if self.processing_jitter_ms < 0 or self.processing_jitter_ms >= self.processing_ms:
            raise ValueError(
                "A variação do processamento deve ser não negativa e menor que a média."
            )
        if self.rate_limit_per_second <= 0:
            raise ValueError("A taxa do limitador deve ser positiva.")
        if self.rate_limit_burst < 1:
            raise ValueError("A capacidade do limitador deve ser positiva.")
        if self.window_seconds <= 0:
            raise ValueError("A janela do limitador deve ser positiva.")
        if self.rate_limit_burst != self.window_limit:
            raise ValueError(
                "A capacidade do balde deve ser equivalente ao limite por janela."
            )
        if not self.scenarios:
            raise ValueError("É necessário definir ao menos um cenário.")
        if not self.algorithms:
            raise ValueError("É necessário definir ao menos um algoritmo.")
        if not self.comparison_repetitions:
            raise ValueError("É necessário permitir ao menos uma repetição.")
        if self.max_comparison_repetitions < 4:
            raise ValueError("O protocolo deve permitir ao menos quatro repetições.")
        if self.max_comparison_repetitions % 4 != 0:
            raise ValueError("O limite de repetições deve ser múltiplo de quatro.")
        if any(
            repetition < 4
            or repetition > self.max_comparison_repetitions
            or repetition % 4 != 0
            for repetition in self.comparison_repetitions
        ):
            raise ValueError(
                "As repetições devem ser múltiplas de quatro e respeitar o limite."
            )
        if self.comparison_default_repetitions not in self.comparison_repetitions:
            raise ValueError("A repetição padrão deve estar entre as permitidas.")
        if self.comparison_settle_s < 0:
            raise ValueError("O intervalo entre execuções não pode ser negativo.")
        if not self.attack_scenarios:
            raise ValueError("É necessário definir ao menos um ataque.")
        if not self.attack_repetitions:
            raise ValueError("O protocolo de ataque deve ter repetições.")
        if any(
            repetition < 4 or repetition % 4 != 0
            for repetition in self.attack_repetitions
        ):
            raise ValueError("As repetições de ataque devem ser múltiplas de quatro.")
        if self.attack_default_repetitions not in self.attack_repetitions:
            raise ValueError("Repetição padrão de ataque inválida.")
        if self.slow_detection_threshold_s <= 0:
            raise ValueError("O limiar de conexão lenta deve ser positivo.")
        if self.slow_header_timeout_s <= self.slow_detection_threshold_s:
            raise ValueError("O tempo limite de cabeçalhos deve superar o limiar lento.")
        if self.slow_safety_timeout_s < self.slow_header_timeout_s:
            raise ValueError("O tempo limite de segurança não pode ser menor.")
        if self.slow_max_connections_per_client < 1:
            raise ValueError("O limite de conexões por cliente deve ser positivo.")
        if self.slow_max_service_connections < 1:
            raise ValueError("O limite de conexões do serviço deve ser positivo.")
        if self.slow_max_total_connections < self.slow_max_service_connections:
            raise ValueError("O limite total de conexões deve ser maior.")
        if self.expensive_processing_ms <= self.processing_ms:
            raise ValueError("O custo da requisição cara deve superar o normal.")
        if (
            self.expensive_processing_jitter_ms < 0
            or self.expensive_processing_jitter_ms >= self.expensive_processing_ms
        ):
            raise ValueError(
                "A variação da requisição cara deve ser menor que a média."
            )
        if (
            self.expensive_processing_ms
            - self.expensive_processing_jitter_ms
            <= self.processing_ms + self.processing_jitter_ms
        ):
            raise ValueError(
                "O perfil caro deve permanecer mais lento que o perfil normal."
            )
        if self.expensive_processing_ms > 1500:
            raise ValueError("O custo da requisição cara excede o limite.")
        if (
            self.expensive_processing_ms + self.expensive_processing_jitter_ms
            > 1500
        ):
            raise ValueError("O custo máximo da requisição cara excede o limite.")
        for attack in self.attack_scenarios:
            if attack.kind not in {"lento", "caro"}:
                raise ValueError("Tipo de ataque desconhecido.")
            if attack.clients < 1 or attack.clients > self.max_attack_clients:
                raise ValueError("Ataque com clientes fora do limite.")
            if (
                attack.duration_s < 1
                or attack.duration_s > self.max_attack_duration_s
            ):
                raise ValueError("Ataque com duração fora do limite.")
            if attack.kind == "lento":
                if attack.slow_connections_per_client not in {1, 2}:
                    raise ValueError("Conexões por cliente fora do limite.")
                if not 0.5 <= attack.slow_hold_s <= 5.0:
                    raise ValueError("Retenção do ataque lento fora do limite.")
                if not 0.1 <= attack.slow_header_interval_s <= 2.0:
                    raise ValueError("Intervalo de cabeçalhos fora do limite.")
                if attack.planned_work > 40:
                    raise ValueError("Volume planejado do ataque lento excede o limite.")
            else:
                if attack.rate_per_client < 1 or attack.rate_per_client > 2:
                    raise ValueError("Taxa do ataque caro fora do limite.")
                if attack.processing_ms != self.expensive_processing_ms:
                    raise ValueError("Custo do ataque caro inconsistente.")
                if (
                    attack.processing_jitter_ms
                    != self.expensive_processing_jitter_ms
                ):
                    raise ValueError("Variação do ataque caro inconsistente.")
        for scenario in self.scenarios:
            if scenario.clients < 1 or scenario.clients > self.max_clients:
                raise ValueError("Cenário com quantidade de clientes fora do limite.")
            if (
                scenario.rate_per_client < 1
                or scenario.rate_per_client > self.max_rate_per_client
            ):
                raise ValueError("Cenário com taxa por cliente fora do limite.")
            if scenario.duration_s < 1 or scenario.duration_s > self.max_duration_s:
                raise ValueError("Cenário com duração fora do limite.")
            if scenario.planned_requests > self.max_planned_requests:
                raise ValueError("Cenário com volume planejado acima do limite.")

    @property
    def service_url(self) -> str:
        """URL local usada exclusivamente pelo gerador de carga."""
        return f"http://{self.host}:{self.port}{self.service_path}"

    @property
    def theoretical_capacity_per_s(self) -> float:
        """Capacidade máxima derivada da configuração, não medida em execução."""
        return self.max_concurrent / (self.processing_ms / 1000.0)

    @property
    def window_limit(self) -> int:
        """Limite de requisições por janela, equivalente à taxa configurada."""
        return max(1, int(round(self.rate_limit_per_second * self.window_seconds)))

    def scenario(self, key: str) -> Scenario | None:
        for scenario in self.scenarios:
            if scenario.key == key:
                return scenario
        return None

    def algorithm(self, key: str) -> MitigationAlgorithm | None:
        for algorithm in self.algorithms:
            if algorithm.key == key:
                return algorithm
        return None

    def condition(self, key: str) -> Condition | None:
        for condition in self.conditions:
            if condition.key == key:
                return condition
        return None

    def attack_scenario(self, key: str) -> AttackScenario | None:
        for attack in self.attack_scenarios:
            if attack.key == key:
                return attack
        return None

    def comparison_estimated_seconds(
        self, scenario: Scenario, repetitions: int
    ) -> float:
        total_runs = len(self.conditions) * repetitions
        return round(
            total_runs * scenario.duration_s
            + max(0, total_runs - 1) * self.comparison_settle_s,
            1,
        )

    def public_limits(self) -> dict[str, object]:
        """Limites que podem ser exibidos sem revelar estado interno mutável."""
        return {
            "endereco_local": f"{self.host}:{self.port}",
            "concorrencia_maxima": self.max_concurrent,
            "processamento_simulado_ms": self.processing_ms,
            "processamento_jitter_ms": self.processing_jitter_ms,
            "processamento_min_ms": self.processing_ms - self.processing_jitter_ms,
            "processamento_max_ms": self.processing_ms + self.processing_jitter_ms,
            "limite_por_cliente_s": self.rate_limit_per_second,
            "rajada_por_cliente": self.rate_limit_burst,
            "janela_s": self.window_seconds,
            "limite_por_janela": self.window_limit,
            "max_clientes_virtuais": self.max_clients,
            "max_taxa_por_cliente": self.max_rate_per_client,
            "duracao_maxima_s": self.max_duration_s,
            "volume_maximo_planejado": self.max_planned_requests,
            "capacidade_teorica_por_s": round(self.theoretical_capacity_per_s, 2),
            "repeticoes_permitidas": list(self.comparison_repetitions),
            "repeticoes_padrao": self.comparison_default_repetitions,
            "max_repeticoes": self.max_comparison_repetitions,
            "multiplo_repeticoes": 4,
            "max_execucoes_comparacao": len(self.conditions)
            * self.max_comparison_repetitions,
            "condicoes_comparacao": len(self.conditions),
            "defesa_conexao": {
                "timeout_cabecalhos_s": self.slow_header_timeout_s,
                "timeout_seguranca_s": self.slow_safety_timeout_s,
                "max_por_cliente": self.slow_max_connections_per_client,
                "max_conexoes_servico": self.slow_max_service_connections,
                "max_conexoes_lentas": self.slow_max_total_connections,
            },
            "requisicao_cara_ms": self.expensive_processing_ms,
            "requisicao_cara_jitter_ms": self.expensive_processing_jitter_ms,
            "requisicao_cara_min_ms": self.expensive_processing_ms
            - self.expensive_processing_jitter_ms,
            "requisicao_cara_max_ms": self.expensive_processing_ms
            + self.expensive_processing_jitter_ms,
            "repeticoes_ataque": list(self.attack_repetitions),
        }
