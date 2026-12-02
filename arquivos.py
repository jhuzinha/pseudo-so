"""Módulo de Arquivos.

Disco representado como um vetor de blocos (BLOCO_LIVRE = "0").
Alocação contígua com first-fit, sempre buscando a partir do bloco 0.

Regras de permissão:
  - qualquer processo pode criar arquivos (se houver espaço);
  - processo de tempo real pode deletar qualquer arquivo;
  - processo de usuário só deleta arquivos criados por ele.
Arquivos que já estavam no disco não têm dono (dono = None).
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple

CODIGO_CRIAR = 0
CODIGO_DELETAR = 1
BLOCO_LIVRE = "0"  # pela especificação, o bloco livre é representado pelo caractere "0"


@dataclass
class OperacaoArquivo:
    pid: int
    codigo: int
    nome: str
    blocos: int = 0


@dataclass
class Arquivo:
    nome: str
    inicio: int
    tamanho: int
    dono: Optional[int]

    def blocos(self) -> range:
        """Alocação contígua: os blocos ocupados vão de início até início + tamanho - 1."""
        return range(self.inicio, self.inicio + self.tamanho)


class SistemaArquivos:
    def __init__(self, total_blocos: int):
        if total_blocos < 1:
            raise ValueError("o disco deve ter pelo menos 1 bloco")
        self.disco = [BLOCO_LIVRE] * total_blocos
        self.arquivos = {}

    def gravar_existente(self, nome: str, inicio: int, tamanho: int):
        """Carrega um arquivo que já estava no disco antes da execução."""
        arquivo = Arquivo(nome, inicio, tamanho, dono=None)
        if not self._cabe_em(arquivo.blocos()):
            raise ValueError(f"arquivo {nome} ocupa blocos inválidos ou já usados")
        self._ocupar(arquivo)

    def criar(self, pid: int, nome: str, tamanho: int) -> Tuple[bool, str]:
        if nome in self.arquivos:
            return False, f"O processo {pid} não pode criar o arquivo {nome} (já existe)."
        if tamanho < 1:
            return False, f"O processo {pid} não pode criar o arquivo {nome} (tamanho inválido)."
        inicio = self._primeiro_encaixe(tamanho)
        if inicio is None:
            return False, f"O processo {pid} não pode criar o arquivo {nome} (falta de espaço)."
        arquivo = Arquivo(nome, inicio, tamanho, dono=pid)
        self._ocupar(arquivo)
        return True, f"O processo {pid} criou o arquivo {nome} ({_descrever_blocos(arquivo.blocos())})."

    def deletar(self, pid: int, eh_tempo_real: bool, nome: str) -> Tuple[bool, str]:
        arquivo = self.arquivos.get(nome)
        if arquivo is None:
            return False, (f"O processo {pid} não pode deletar o arquivo {nome} "
                           f"porque ele não existe.")
        if not eh_tempo_real and arquivo.dono != pid:
            return False, (f"O processo {pid} não pode deletar o arquivo {nome} "
                           f"porque não foi criado por ele.")
        self._liberar(arquivo)
        return True, f"O processo {pid} deletou o arquivo {nome}."

    def mapa_ocupacao(self) -> str:
        largura = max(len(bloco) for bloco in self.disco)
        celulas = (bloco.center(largura) for bloco in self.disco)
        return "| " + " | ".join(celulas) + " |"

    def _primeiro_encaixe(self, tamanho: int) -> Optional[int]:
        livres_seguidos = 0
        for indice, bloco in enumerate(self.disco):
            livres_seguidos = livres_seguidos + 1 if bloco == BLOCO_LIVRE else 0
            if livres_seguidos == tamanho:
                return indice - tamanho + 1
        return None

    def _cabe_em(self, blocos: range) -> bool:
        dentro_do_disco = blocos.start >= 0 and blocos.stop <= len(self.disco)
        return dentro_do_disco and all(self.disco[i] == BLOCO_LIVRE for i in blocos)

    def _ocupar(self, arquivo: Arquivo):
        for indice in arquivo.blocos():
            self.disco[indice] = arquivo.nome
        self.arquivos[arquivo.nome] = arquivo

    def _liberar(self, arquivo: Arquivo):
        for indice in arquivo.blocos():
            self.disco[indice] = BLOCO_LIVRE
        del self.arquivos[arquivo.nome]


def _descrever_blocos(blocos: range) -> str:
    numeros: List[str] = [str(b) for b in blocos]
    if len(numeros) == 1:
        return f"bloco {numeros[0]}"
    return "blocos " + ", ".join(numeros[:-1]) + " e " + numeros[-1]
