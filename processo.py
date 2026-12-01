"""Módulo de Processos.

Mantém as informações específicas de cada processo (o equivalente ao PCB,
Process Control Block). Não contém lógica de escalonamento: isso fica no
módulo de filas e no despachante.
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List

PRIORIDADE_TEMPO_REAL = 0
PRIORIDADE_USUARIO_MAIS_ALTA = 1
PRIORIDADE_USUARIO_MAIS_BAIXA = 3


@dataclass
class Processo:
    """Bloco de controle de um processo do pseudo-SO."""

    pid: int
    tempo_inicializacao: int
    prioridade_inicial: int
    tempo_processador: int
    max_frames: int
    impressora: int
    scanner: int
    modem: int
    sata: int
    string_referencia: List[int] = field(default_factory=list)

    # Estado que muda durante a execução
    prioridade: int = 0
    tempo_restante: int = 0
    instrucoes_executadas: int = 0
    proxima_referencia: int = 0
    faltas_pagina: int = 0
    tempo_espera: int = 0
    admission_wait: int = 0  # ticks esperando na fila global
    ja_despachado: bool = False
    rejeitado: bool = False

    def __post_init__(self):
        if self.prioridade_inicial < 0:
            raise ValueError(f"processo {self.pid}: prioridade negativa")
        if self.tempo_processador < 1:
            raise ValueError(f"processo {self.pid}: tempo de processador deve ser >= 1")
        # Usuário com prioridade acima de 3 vai para a fila de menor prioridade.
        self.prioridade = min(self.prioridade_inicial, PRIORIDADE_USUARIO_MAIS_BAIXA)
        self.tempo_restante = self.tempo_processador

    def eh_tempo_real(self) -> bool:
        return self.prioridade_inicial == PRIORIDADE_TEMPO_REAL

    def terminou(self) -> bool:
        return self.tempo_restante == 0

    def pedidos_recursos(self) -> Dict[str, int]:
        return {
            "impressora": self.impressora,
            "scanner": self.scanner,
            "modem": self.modem,
            "sata": self.sata,
        }

    def pede_algum_recurso(self) -> bool:
        return any(quantidade > 0 for quantidade in self.pedidos_recursos().values())

    def descartar_pedidos_recursos(self):
        """Processos de tempo real não usam E/S (especificação, seção 1.3)."""
        self.impressora = self.scanner = self.modem = self.sata = 0

    def paginas_da_proxima_instrucao(self) -> List[int]:
        """Distribui as referências restantes de forma uniforme entre as
        instruções restantes, para que as faltas de página ocorram ao longo
        da execução (e não todas de uma vez)."""
        restantes = len(self.string_referencia) - self.proxima_referencia
        if restantes <= 0:
            return []
        quantidade = math.ceil(restantes / self.tempo_restante)
        inicio = self.proxima_referencia
        self.proxima_referencia += quantidade
        return self.string_referencia[inicio:inicio + quantidade]

    def registrar_instrucao(self):
        self.instrucoes_executadas += 1
        self.tempo_restante -= 1
