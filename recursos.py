"""Módulo de Recursos (E/S).

Cada tipo de dispositivo é um semáforo contador inicializado com a
quantidade disponível. A alocação é "tudo ou nada" no momento da admissão:
o processo só sai da fila global se conseguir TODOS os recursos que pediu;
se faltar algum, devolve o que já tinha pegado. Isso elimina a condição de
"posse e espera" de Coffman e, portanto, impede deadlock. Não há preempção
de dispositivos: o processo os mantém até terminar.
"""

import threading

CAPACIDADE_RECURSOS = {
    "impressora": 2,
    "scanner": 1,
    "modem": 1,
    "sata": 2,
}


class GerenciadorRecursos:
    def __init__(self):
        self._semaforos = {nome: threading.Semaphore(quantidade)
                           for nome, quantidade in CAPACIDADE_RECURSOS.items()}
        self._alocados_por_pid = {}

    @staticmethod
    def pedido_possivel(pedido) -> bool:
        """Um pedido maior que o total existente nunca poderia ser atendido."""
        return all(0 <= quantidade <= CAPACIDADE_RECURSOS[nome]
                   for nome, quantidade in pedido.items())

    def alocar(self, pid: int, pedido) -> bool:
        obtidos = []
        for nome, quantidade in pedido.items():
            for _ in range(quantidade):
                if not self._semaforos[nome].acquire(blocking=False):
                    self._devolver(obtidos)
                    return False
                obtidos.append(nome)
        self._alocados_por_pid[pid] = obtidos
        return True

    def liberar(self, pid: int):
        self._devolver(self._alocados_por_pid.pop(pid, []))

    def _devolver(self, nomes_recursos):
        for nome in nomes_recursos:
            self._semaforos[nome].release()
