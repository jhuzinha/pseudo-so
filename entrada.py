"""Módulo de Entrada: leitura e validação dos três arquivos .txt."""

from typing import List, Tuple

from arquivos import OperacaoArquivo
from processo import Processo

CAMPOS_POR_PROCESSO = 8


COMMENT_PREFIX = "#"


def _linhas_uteis(caminho: str) -> List[str]:
    """Linhas com conteúdo, sem as em branco e sem os comentários (# no início)."""
    with open(caminho, encoding="utf-8") as arquivo:
        linhas = (linha.strip() for linha in arquivo)
        return [linha for linha in linhas if linha and not linha.startswith(COMMENT_PREFIX)]


def _campos(linha: str) -> List[str]:
    return [campo.strip() for campo in linha.split(",")]


def ler_processos(caminho: str) -> List[Processo]:
    """Cada linha vira um processo; o PID é a ordem da linha (0 a n-1)."""
    processos = []
    for pid, linha in enumerate(_linhas_uteis(caminho)):
        valores = [int(campo) for campo in _campos(linha)]
        if len(valores) != CAMPOS_POR_PROCESSO:
            raise ValueError(f"{caminho}, linha {pid + 1}: esperava "
                             f"{CAMPOS_POR_PROCESSO} campos, encontrou {len(valores)}")
        processos.append(Processo(pid, *valores))
    return processos


def ler_strings_referencia(caminho: str, processos: List[Processo]) -> List[int]:
    """A linha i contém a string de referência do processo de PID i.

    Retorna os PIDs que ficaram sem string de referência, para que o
    despachante avise em vez de rodá-los em silêncio com 0 faltas."""
    linhas = _linhas_uteis(caminho)
    missing_pids = []
    for processo in processos:
        if processo.pid < len(linhas):
            processo.string_referencia = [int(p) for p in _campos(linhas[processo.pid])]
        else:
            missing_pids.append(processo.pid)
    return missing_pids


def ler_sistema_arquivos(caminho: str) -> Tuple[int, list, List[OperacaoArquivo]]:
    """Retorna (total de blocos, segmentos já gravados, operações)."""
    linhas = _linhas_uteis(caminho)
    total_blocos = int(linhas[0])
    quantidade_segmentos = int(linhas[1])
    fim_segmentos = 2 + quantidade_segmentos
    segmentos = [_ler_segmento(linha) for linha in linhas[2:fim_segmentos]]
    operacoes = [_ler_operacao(linha) for linha in linhas[fim_segmentos:]]
    return total_blocos, segmentos, operacoes


def _ler_segmento(linha: str) -> Tuple[str, int, int]:
    nome, inicio, tamanho = _campos(linha)
    return nome, int(inicio), int(tamanho)


def _ler_operacao(linha: str) -> OperacaoArquivo:
    campos = _campos(linha)
    pid, codigo, nome = int(campos[0]), int(campos[1]), campos[2]
    blocos = int(campos[3]) if len(campos) > 3 else 0
    return OperacaoArquivo(pid, codigo, nome, blocos)
