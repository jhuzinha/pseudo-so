"""Módulo de Memória.

Memória principal de 20 frames de 1 KB:
  frames 0 a 7   -> reservados para processos de tempo real
  frames 8 a 19  -> reservados para processos de usuário

Cada processo recebe um conjunto fixo de frames (seu working set máximo)
na sua área. A substituição de páginas é LRU com escopo LOCAL: a vítima é
sempre escolhida entre os frames do próprio processo. Um processo só
enxerga os frames cujo dono é ele, o que garante que não acesse a
memória de outro processo.
"""

TOTAL_FRAMES = 20
FRAMES_TEMPO_REAL = 8
TAMANHO_FRAME_KB = 1


class Frame:
    __slots__ = ("dono", "pagina", "ultimo_uso")

    def __init__(self):
        self.esvaziar()

    def esvaziar(self):
        self.dono = None
        self.pagina = None
        self.ultimo_uso = 0

    def livre(self) -> bool:
        return self.dono is None


class GerenciadorMemoria:
    def __init__(self):
        self.frames = [Frame() for _ in range(TOTAL_FRAMES)]
        self._contador_acessos = 0  # relógio lógico usado pelo LRU

    @staticmethod
    def _indices_da_area(tempo_real: bool) -> range:
        if tempo_real:
            return range(0, FRAMES_TEMPO_REAL)
        return range(FRAMES_TEMPO_REAL, TOTAL_FRAMES)

    def capacidade_area(self, tempo_real: bool) -> int:
        return len(self._indices_da_area(tempo_real))

    def _livres_da_area(self, tempo_real: bool):
        return [self.frames[i] for i in self._indices_da_area(tempo_real)
                if self.frames[i].livre()]

    def _frames_do_processo(self, pid: int):
        return [frame for frame in self.frames if frame.dono == pid]

    def pode_alocar(self, quantidade: int, tempo_real: bool) -> bool:
        return len(self._livres_da_area(tempo_real)) >= quantidade

    def alocar(self, pid: int, quantidade: int, tempo_real: bool, pagina_inicial=None):
        """Reserva os frames do processo e faz a pré-carga de uma página."""
        frames_do_processo = self._livres_da_area(tempo_real)[:quantidade]
        for frame in frames_do_processo:
            frame.dono = pid
        if pagina_inicial is not None:
            self._carregar(frames_do_processo[0], pagina_inicial)

    def liberar(self, pid: int):
        for frame in self._frames_do_processo(pid):
            frame.esvaziar()

    def referenciar(self, pid: int, pagina: int) -> bool:
        """Acessa uma página. Retorna True se houve falta de página."""
        frames_do_processo = self._frames_do_processo(pid)
        for frame in frames_do_processo:
            if frame.pagina == pagina:
                self._marcar_uso(frame)
                return False
        vitima = self._escolher_vitima_lru(frames_do_processo)
        self._carregar(vitima, pagina)
        return True

    @staticmethod
    def _escolher_vitima_lru(frames_do_processo):
        # Frames vazios vêm primeiro; entre os ocupados, o de uso mais antigo.
        return min(frames_do_processo,
                   key=lambda frame: (frame.pagina is not None, frame.ultimo_uso))

    def _carregar(self, frame, pagina: int):
        frame.pagina = pagina
        self._marcar_uso(frame)

    def _marcar_uso(self, frame):
        self._contador_acessos += 1
        frame.ultimo_uso = self._contador_acessos
