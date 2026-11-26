"""Módulo de Filas.

Estrutura (Figura 1 da especificação):
  fila global  -> processos que chegaram mas ainda aguardam memória/recursos
  fila de tempo real (prioridade 0) -> FIFO sem preempção
  filas de usuário (prioridades 1, 2 e 3) -> múltiplas filas com realimentação

Realimentação: a cada quantum usado, o processo de usuário desce um nível.
Envelhecimento (aging): processo de usuário que espera LIMITE_ENVELHECIMENTO
quanta numa fila sobe um nível, evitando starvation.
"""

from collections import deque

from processo import PRIORIDADE_USUARIO_MAIS_ALTA, PRIORIDADE_USUARIO_MAIS_BAIXA

LIMITE_PROCESSOS = 1000
LIMITE_ENVELHECIMENTO = 10
NIVEIS_USUARIO = range(PRIORIDADE_USUARIO_MAIS_ALTA, PRIORIDADE_USUARIO_MAIS_BAIXA + 1)


class GerenciadorFilas:
    def __init__(self, limite_envelhecimento=LIMITE_ENVELHECIMENTO):
        self.fila_global = deque()
        self.fila_tempo_real = deque()
        self.filas_usuario = {nivel: deque() for nivel in NIVEIS_USUARIO}
        self.limite_envelhecimento = limite_envelhecimento

    def total(self) -> int:
        prontos_usuario = sum(len(fila) for fila in self.filas_usuario.values())
        return len(self.fila_global) + len(self.fila_tempo_real) + prontos_usuario

    def vazias(self) -> bool:
        return self.total() == 0

    def tem_espaco(self) -> bool:
        return self.total() < LIMITE_PROCESSOS

    def inserir_global(self, processo):
        self.fila_global.append(processo)

    def mover_para_pronto(self, processo):
        """Tira o processo da fila global e o classifica pelo tipo."""
        self.fila_global.remove(processo)
        if processo.eh_tempo_real():
            self.fila_tempo_real.append(processo)
        else:
            processo.tempo_espera = 0
            self.filas_usuario[processo.prioridade].append(processo)

    def proximo_pronto(self):
        """Tempo real primeiro; depois a fila de usuário de maior prioridade."""
        if self.fila_tempo_real:
            return self.fila_tempo_real.popleft()
        for nivel in NIVEIS_USUARIO:
            if self.filas_usuario[nivel]:
                return self.filas_usuario[nivel].popleft()
        return None

    def reinserir_apos_quantum(self, processo):
        """Realimentação: quem usou o quantum inteiro perde um nível."""
        processo.prioridade = min(processo.prioridade + 1, PRIORIDADE_USUARIO_MAIS_BAIXA)
        processo.tempo_espera = 0
        self.filas_usuario[processo.prioridade].append(processo)

    def envelhecer(self):
        """Aging: soma um quantum de espera e promove quem esperou demais.
        A fila de nível 1 não precisa envelhecer (já é a mais alta)."""
        for nivel in list(NIVEIS_USUARIO)[1:]:
            fila = self.filas_usuario[nivel]
            for processo in list(fila):
                processo.tempo_espera += 1
                if processo.tempo_espera >= self.limite_envelhecimento:
                    self._promover(processo, fila, nivel - 1)

    def _promover(self, processo, fila_atual, novo_nivel):
        fila_atual.remove(processo)
        processo.prioridade = novo_nivel
        processo.tempo_espera = 0
        self.filas_usuario[novo_nivel].append(processo)
