"""Execução dos processos como threads sincronizadas por semáforos.

Cada processo é uma thread que fica bloqueada até o despachante liberar.
É uma passagem de bastão com dois semáforos binários por processo:

  despachante: release(pode_executar)  -> acquire(instrucao_concluida)
  processo:    acquire(pode_executar)  -> executa 1 instrução (1 ms)
               -> release(instrucao_concluida)

Assim só uma thread usa a "CPU" por vez e a saída fica na ordem certa,
independente de como o sistema real escalona as threads.
"""

import threading


class ExecucaoProcesso(threading.Thread):
    def __init__(self, processo, memoria):
        super().__init__(name=f"P{processo.pid}", daemon=True)
        self.processo = processo
        self.memoria = memoria
        self._pode_executar = threading.Semaphore(0)
        self._instrucao_concluida = threading.Semaphore(0)

    def executar_instrucao(self):
        """Chamado pelo despachante: cede a CPU por um quantum e espera."""
        self._pode_executar.release()
        self._instrucao_concluida.acquire()

    def run(self):
        while not self.processo.terminou():
            self._pode_executar.acquire()
            self._executar_uma_instrucao()
            self._instrucao_concluida.release()

    def _executar_uma_instrucao(self):
        processo = self.processo
        if processo.instrucoes_executadas == 0:
            print(f"P{processo.pid} STARTED")
        self._acessar_paginas()
        processo.registrar_instrucao()
        print(f"P{processo.pid} instruction {processo.instrucoes_executadas}")
        if processo.terminou():
            print(f"P{processo.pid} return SIGINT")

    def _acessar_paginas(self):
        """Falta de página não consome tempo de CPU (especificação, 1.2)."""
        for pagina in self.processo.paginas_da_proxima_instrucao():
            if self.memoria.referenciar(self.processo.pid, pagina):
                self.processo.faltas_pagina += 1
