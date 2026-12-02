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
    """Separa por vírgula; campos vazios (ex.: vírgula sobrando no fim) são ignorados."""
    campos = (campo.strip() for campo in linha.split(","))
    return [campo for campo in campos if campo]


def _numero(campo: str, caminho: str, linha: str) -> int:
    try:
        return int(campo)
    except ValueError:
        raise ValueError(f"{caminho}: '{campo}' não é um número inteiro (linha '{linha}')") from None


def ler_processos(caminho: str) -> List[Processo]:
    """Cada linha vira um processo; o PID é a ordem da linha (0 a n-1)."""
    processos = []
    for pid, linha in enumerate(_linhas_uteis(caminho)):
        valores = [_numero(campo, caminho, linha) for campo in _campos(linha)]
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
            linha = linhas[processo.pid]
            processo.string_referencia = [_numero(p, caminho, linha) for p in _campos(linha)]
        else:
            missing_pids.append(processo.pid)
    return missing_pids


def ler_sistema_arquivos(caminho: str) -> Tuple[int, list, List[OperacaoArquivo]]:
    """Retorna (total de blocos, segmentos já gravados, operações)."""
    linhas = _linhas_uteis(caminho)
    if len(linhas) < 2:
        raise ValueError(f"{caminho}: faltam as linhas de blocos do disco e de quantidade de segmentos")
    total_blocos = _numero(linhas[0], caminho, linhas[0])
    quantidade_segmentos = _numero(linhas[1], caminho, linhas[1])
    fim_segmentos = 2 + quantidade_segmentos
    if quantidade_segmentos < 0 or fim_segmentos > len(linhas):
        raise ValueError(f"{caminho}: a linha 2 diz {quantidade_segmentos} segmentos, "
                         f"mas o arquivo não tem essa quantidade de linhas")
    segmentos = [_ler_segmento(linha, caminho) for linha in linhas[2:fim_segmentos]]
    operacoes = [_ler_operacao(linha, caminho) for linha in linhas[fim_segmentos:]]
    return total_blocos, segmentos, operacoes


def _ler_segmento(linha: str, caminho: str) -> Tuple[str, int, int]:
    campos = _campos(linha)
    if len(campos) != 3:
        raise ValueError(f"{caminho}: segmento '{linha}' deveria ter 3 campos "
                         f"(nome, primeiro bloco, quantidade de blocos)")
    nome, inicio, tamanho = campos
    return nome, _numero(inicio, caminho, linha), _numero(tamanho, caminho, linha)


def _ler_operacao(linha: str, caminho: str) -> OperacaoArquivo:
    campos = _campos(linha)
    if len(campos) < 3:
        raise ValueError(f"{caminho}: operação '{linha}' deveria ter pelo menos 3 campos "
                         f"(PID, código, nome do arquivo)")
    pid, codigo, nome = _numero(campos[0], caminho, linha), _numero(campos[1], caminho, linha), campos[2]
    blocos = _numero(campos[3], caminho, linha) if len(campos) > 3 else 0
    return OperacaoArquivo(pid, codigo, nome, blocos)
