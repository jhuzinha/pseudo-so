#!/usr/bin/env python3
"""Despachante: processo principal do pseudo-SO.

O despachante simula o tempo com um relógio lógico em que cada tick é
1 ms (o quantum). A cada tick ele:
  1. recebe os processos cujo tempo de inicialização chegou;
  2. admite da fila global quem conseguir memória e recursos de E/S;
  3. escolhe quem usa a CPU (tempo real FIFO sem preempção, depois
     filas de usuário com realimentação);
  4. cede um quantum ao processo escolhido (thread);
  5. aplica envelhecimento e devolve o processo de usuário preemptado.

Uso: python3 main.py processes.txt files.txt string.txt
"""

import sys

from arquivos import CODIGO_CRIAR, CODIGO_DELETAR, SistemaArquivos
from entrada import ler_processos, ler_sistema_arquivos, ler_strings_referencia
from execucao import ExecucaoProcesso
from filas import GerenciadorFilas
from memoria import GerenciadorMemoria
from recursos import GerenciadorRecursos

# Ticks na fila global até o processo ganhar reserva na admissão
# (mesmo valor do aging das filas de usuário).
ADMISSION_WAIT_LIMIT = 10


def _competes_for_same_resources(processo, outro) -> bool:
    """Dois processos disputam recursos se usam a mesma área de memória
    (tempo real ou usuário) ou se pedem algum dispositivo de E/S em comum."""
    if processo.eh_tempo_real() == outro.eh_tempo_real():
        return True
    pedido, pedido_outro = processo.pedidos_recursos(), outro.pedidos_recursos()
    return any(pedido[nome] > 0 and pedido_outro[nome] > 0 for nome in pedido)


class Despachante:
    def __init__(self, processos):
        self.processos = {processo.pid: processo for processo in processos}
        self.ainda_nao_chegaram = sorted(
            processos, key=lambda p: (p.tempo_inicializacao, p.pid))
        self.filas = GerenciadorFilas()
        self.memoria = GerenciadorMemoria()
        self.recursos = GerenciadorRecursos()
        self.execucoes = {}
        self.em_execucao = None
        self.ultimo_pid_exibido = None
        self.relogio = 0

    # ------------------------------------------------------------------
    # Ciclo principal
    # ------------------------------------------------------------------
    def executar_processos(self):
        while self._ha_trabalho():
            self._skip_idle_time()
            self._receber_chegadas()
            self._admitir_processos()
            self._selecionar_processo()
            if self.em_execucao is not None:
                self._executar_um_quantum()
            self.filas.envelhecer()
            self._devolver_processo_preemptado()
            self.relogio += 1

    def _ha_trabalho(self) -> bool:
        return (bool(self.ainda_nao_chegaram) or not self.filas.vazias()
                or self.em_execucao is not None)

    def _skip_idle_time(self):
        """CPU ociosa e filas vazias: avança o relógio direto até a próxima
        chegada, em vez de contar tick a tick (uma chegada no tick 10^8
        travaria o programa). Nada muda na saída: ninguém estava esperando."""
        ocioso = self.filas.vazias() and self.em_execucao is None
        if ocioso and self.ainda_nao_chegaram:
            self.relogio = max(self.relogio, self.ainda_nao_chegaram[0].tempo_inicializacao)

    # ------------------------------------------------------------------
    # Chegada e admissão
    # ------------------------------------------------------------------
    def _receber_chegadas(self):
        while (self.ainda_nao_chegaram and self.filas.tem_espaco()
               and self.ainda_nao_chegaram[0].tempo_inicializacao <= self.relogio):
            processo = self.ainda_nao_chegaram.pop(0)
            self._ajustar_pedido_tempo_real(processo)
            motivo = self._motivo_rejeicao(processo)
            if motivo:
                processo.rejeitado = True
                print(f"dispatcher => processo {processo.pid} rejeitado: {motivo}\n")
            else:
                self.filas.inserir_global(processo)

    @staticmethod
    def _ajustar_pedido_tempo_real(processo):
        if processo.eh_tempo_real() and processo.pede_algum_recurso():
            print(f"dispatcher => aviso: processo {processo.pid} é de tempo real; "
                  f"pedidos de E/S ignorados\n")
            processo.descartar_pedidos_recursos()

    def _motivo_rejeicao(self, processo) -> str:
        if processo.prioridade_inicial < 0:
            return f"prioridade {processo.prioridade_inicial} é negativa"
        if processo.tempo_processador < 1:
            return f"tempo de processador {processo.tempo_processador} (deve ser pelo menos 1)"
        capacidade = self.memoria.capacidade_area(processo.eh_tempo_real())
        if not 1 <= processo.max_frames <= capacidade:
            return f"pede {processo.max_frames} frames, mas sua área tem {capacidade}"
        if not self.recursos.pedido_possivel(processo.pedidos_recursos()):
            return "pede mais dispositivos de E/S do que o sistema possui"
        return ""

    def _admitir_processos(self):
        """Admite da fila global quem conseguir memória e E/S de uma vez.

        Anti-starvation na admissão: um processo que já esperou
        ADMISSION_WAIT_LIMIT ticks e ainda não coube passa a ter reserva.
        Ninguém atrás dele que dispute os mesmos recursos (mesma área de
        memória ou algum dispositivo em comum) é admitido antes dele, então
        os recursos liberados vão se acumulando até ele caber. Quem não
        disputa nada com ele continua entrando normalmente.
        """
        reserved = []
        for processo in list(self.filas.fila_global):
            if any(_competes_for_same_resources(processo, waiting) for waiting in reserved):
                continue
            if self._alocar_memoria_e_recursos(processo):
                self._iniciar_processo(processo)
            elif processo.admission_wait >= ADMISSION_WAIT_LIMIT:
                reserved.append(processo)
        for processo in self.filas.fila_global:
            processo.admission_wait += 1

    def _iniciar_processo(self, processo):
        self.filas.mover_para_pronto(processo)
        execucao = ExecucaoProcesso(processo, self.memoria)
        self.execucoes[processo.pid] = execucao
        execucao.start()

    def _alocar_memoria_e_recursos(self, processo) -> bool:
        tempo_real = processo.eh_tempo_real()
        if not self.memoria.pode_alocar(processo.max_frames, tempo_real):
            return False
        if not self.recursos.alocar(processo.pid, processo.pedidos_recursos()):
            return False
        pagina_inicial = None
        if processo.string_referencia:  # pré-carga de uma página
            pagina_inicial = processo.string_referencia[0]
            processo.proxima_referencia = 1
        self.memoria.alocar(processo.pid, processo.max_frames, tempo_real, pagina_inicial)
        return True

    # ------------------------------------------------------------------
    # Escalonamento e execução
    # ------------------------------------------------------------------
    def _selecionar_processo(self):
        atual = self.em_execucao
        if atual is not None and atual.eh_tempo_real():
            return  # tempo real: FIFO sem preempção
        self.em_execucao = self.filas.proximo_pronto()

    def _executar_um_quantum(self):
        processo = self.em_execucao
        self._exibir_troca_de_contexto(processo)
        self.execucoes[processo.pid].executar_instrucao()
        if processo.terminou():
            self._finalizar(processo)

    def _devolver_processo_preemptado(self):
        processo = self.em_execucao
        if processo is not None and not processo.eh_tempo_real():
            self.filas.reinserir_apos_quantum(processo)
            self.em_execucao = None

    def _finalizar(self, processo):
        self.execucoes.pop(processo.pid).join()
        self.memoria.liberar(processo.pid)
        self.recursos.liberar(processo.pid)
        self.em_execucao = None
        self.ultimo_pid_exibido = None
        print()

    # ------------------------------------------------------------------
    # Saída
    # ------------------------------------------------------------------
    def _exibir_troca_de_contexto(self, processo):
        if not processo.ja_despachado:
            processo.ja_despachado = True
            self._exibir_despacho(processo)
            print(f"process {processo.pid} =>")
        elif self.ultimo_pid_exibido != processo.pid:
            separador = "\n" if self.ultimo_pid_exibido is not None else ""
            print(f"{separador}process {processo.pid} =>")
        self.ultimo_pid_exibido = processo.pid

    @staticmethod
    def _exibir_despacho(processo):
        print("dispatcher =>")
        print(f"    PID: {processo.pid}")
        print(f"    frames: {processo.max_frames}")
        print(f"    priority: {processo.prioridade_inicial}")
        print(f"    time: {processo.tempo_processador}")
        print(f"    printers: {processo.impressora}")
        print(f"    scanners: {processo.scanner}")
        print(f"    modems: {processo.modem}")
        print(f"    drives: {processo.sata}")
        print()

    def executar_operacoes_arquivo(self, sistema, operacoes):
        print("Sistema de arquivos =>")
        for numero, operacao in enumerate(operacoes, start=1):
            sucesso, mensagem = self._aplicar_operacao(sistema, operacao)
            print(f"Operação {numero} => {'Sucesso' if sucesso else 'Falha'}")
            print(f"{mensagem}\n")
        print("Mapa de ocupação do disco:")
        print(sistema.mapa_ocupacao())
        print()

    def _aplicar_operacao(self, sistema, operacao):
        processo = self.processos.get(operacao.pid)
        if processo is None:
            return False, f"O processo {operacao.pid} não existe."
        if processo.rejeitado:
            return False, f"O processo {operacao.pid} foi rejeitado e não executou."
        if operacao.codigo == CODIGO_CRIAR:
            return sistema.criar(processo.pid, operacao.nome, operacao.blocos)
        if operacao.codigo == CODIGO_DELETAR:
            return sistema.deletar(processo.pid, processo.eh_tempo_real(), operacao.nome)
        return False, f"Código de operação {operacao.codigo} inválido."

    def exibir_faltas_de_pagina(self):
        print("Número de Faltas de Páginas por processo:")
        for pid in sorted(self.processos):
            processo = self.processos[pid]
            if processo.rejeitado:
                print(f"P{pid} = não executado (rejeitado)")
            else:
                print(f"P{pid} = {processo.faltas_pagina} faltas de páginas")


def main(argumentos) -> int:
    if len(argumentos) != 4:
        print("Uso: python3 main.py processes.txt files.txt string.txt",
              file=sys.stderr)
        return 1
    try:
        processos = ler_processos(argumentos[1])
        total_blocos, segmentos, operacoes = ler_sistema_arquivos(argumentos[2])
        missing_pids = ler_strings_referencia(argumentos[3], processos)
        sistema = SistemaArquivos(total_blocos)
        for nome, inicio, tamanho in segmentos:
            sistema.gravar_existente(nome, inicio, tamanho)
    except (OSError, ValueError, IndexError) as erro:
        print(f"Erro na entrada: {erro}", file=sys.stderr)
        return 1

    for pid in missing_pids:
        print(f"dispatcher => aviso: processo {pid} não tem string de referência "
              f"no {argumentos[3]}; ele executará sem acessar páginas\n")
    despachante = Despachante(processos)
    despachante.executar_processos()
    despachante.executar_operacoes_arquivo(sistema, operacoes)
    despachante.exibir_faltas_de_pagina()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
