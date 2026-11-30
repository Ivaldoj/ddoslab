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
    rate_limit_per_second: float = 2.0
    rate_limit_burst: int = 2
    window_seconds: float = 1.0
    legit_probe_interval_s: float = 1.0
    client_timeout_s: float = 3.0
    max_clients: int = 8
    max_rate_per_client: int = 10
    max_duration_s: int = 20
    max_planned_requests: int = 1600
    comparison_repetitions: tuple[int, ...] = (2, 3)
    comparison_default_repetitions: int = 3
    max_comparison_repetitions: int = 3
    comparison_settle_s: float = 0.4
    scenarios: tuple[Scenario, ...] = SCENARIOS
    algorithms: tuple[MitigationAlgorithm, ...] = ALGORITHMS
    conditions: tuple[Condition, ...] = CONDITIONS

    def __post_init__(self) -> None:
        if self.host != "127.0.0.1":
            raise ValueError("O laboratório só pode escutar em 127.0.0.1.")
        if self.max_concurrent < 1:
            raise ValueError("O limite de concorrência deve ser positivo.")
        if self.processing_ms < 1:
            raise ValueError("O processamento simulado deve ser positivo.")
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
        if self.max_comparison_repetitions < 2:
            raise ValueError("O protocolo deve permitir repetições.")
        if any(
            repetition < 2 or repetition > self.max_comparison_repetitions
            for repetition in self.comparison_repetitions
        ):
            raise ValueError("Repetição fora do limite do protocolo.")
        if self.comparison_default_repetitions not in self.comparison_repetitions:
            raise ValueError("A repetição padrão deve estar entre as permitidas.")
        if self.comparison_settle_s < 0:
            raise ValueError("O intervalo entre execuções não pode ser negativo.")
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
            "max_execucoes_comparacao": len(self.conditions)
            * self.max_comparison_repetitions,
            "condicoes_comparacao": len(self.conditions),
        }
