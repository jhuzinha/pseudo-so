# Pseudo-SO — Introdução a Sistemas Operacionais (UnB)

## Requisitos

- Python 3.8 ou superior (testado no 3.12), em ambiente UNIX/Linux.
- Apenas a biblioteca padrão (`threading`, `collections`, `dataclasses`, `math`, `sys`).
  Nenhuma biblioteca de terceiros.

## Como executar

```
./dispatcher processes.txt files.txt string.txt
```

ou, equivalente:

```
python3 main.py processes.txt files.txt string.txt
```

Exemplo do enunciado: `./dispatcher exemplos/processes.txt exemplos/files.txt exemplos/string.txt`

## Testes

Os testes ficam em `exemplos/`. Cada pasta tem os três arquivos de entrada e um `expected_output.txt` com a saída gravada. O formato de cada `.txt` e o que cada teste verifica estão explicados em [`exemplos/README.md`](exemplos/README.md).

Rodar um teste específico (na raiz do projeto):

```
./dispatcher exemplos/teste_tempo_real/processes.txt exemplos/teste_tempo_real/files.txt exemplos/teste_tempo_real/string.txt
./dispatcher exemplos/teste_starvation_cpu/processes.txt exemplos/teste_starvation_cpu/files.txt exemplos/teste_starvation_cpu/string.txt
./dispatcher exemplos/teste_starvation_admissao/processes.txt exemplos/teste_starvation_admissao/files.txt exemplos/teste_starvation_admissao/string.txt
./dispatcher exemplos/teste_estresse/processes.txt exemplos/teste_estresse/files.txt exemplos/teste_estresse/string.txt
```

| Pasta                         | O que testa                                                                            |
| ----------------------------- | -------------------------------------------------------------------------------------- |
| `exemplos/` (raiz)          | Exemplo do enunciado (P0 = 7 e P1 = 15 faltas de página)                              |
| `teste_tempo_real`          | Tempo real interrompe o usuário e roda até o fim (FIFO sem preempção)              |
| `teste_starvation_cpu`      | Aging: processo de prioridade 3 roda mesmo com chegadas de prioridade 1 a cada tick    |
| `teste_starvation_admissao` | Reserva na fila global: processo que pede os 12 frames não fica esperando para sempre |
| `teste_estresse`            | 60 processos aleatórios terminam sem erro                                             |

Rodar todos de uma vez:

| Comando                    | O que faz                                                                                                                                                                                    |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `./run_tests.sh --check` | Roda todas as pastas e compara com o `expected_output.txt` (PASS / FAIL). **Use depois de mexer no código.**                                                                        |
| `./run_tests.sh`         | Roda todas as pastas e grava a saída como `expected_output.txt` (use só quando a mudança na saída for intencional). |

Pastas sem os três `.txt` aparecem como `SKIP` e são ignoradas.

**O que olhar em cada teste:** veja [exemplos/GUIA_TESTES.md](exemplos/GUIA_TESTES.md), com um resumo de cada teste e as linhas da saída em que focar.

## Módulos

| Arquivo         | Papel                                                                                         |
| --------------- | --------------------------------------------------------------------------------------------- |
| `main.py`     | Processo principal (despachante): relógio lógico, admissão, escalonamento, saída          |
| `processo.py` | Módulo de Processos (PCB)                                                                    |
| `filas.py`    | Módulo de Filas: global, tempo real (FIFO) e 3 filas de usuário com realimentação e aging |
| `memoria.py`  | Módulo de Memória: 20 frames (8 TR + 12 usuário), LRU local, pré-carga de 1 página       |
| `recursos.py` | Módulo de Recursos: semáforos contadores, alocação tudo-ou-nada                           |
| `arquivos.py` | Módulo de Arquivos: alocação contígua first-fit, permissões                              |
| `execucao.py` | Threads dos processos sincronizadas por semáforos (passagem de bastão)                      |
| `entrada.py`  | Leitura dos três arquivos de entrada                                                         |


## Desenvolvido por

- Geilson dos Santos Sá - 23/1006239  
- Jhuliana Valeria S. Santos - 19/0030526
- Laíssa Beatriz S. da Silva - 22/2032982
