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
python3 despachante.py processes.txt files.txt string.txt
```
Exemplo do enunciado: `./dispatcher exemplos/processes.txt exemplos/files.txt exemplos/string.txt`

## Módulos
| Arquivo | Papel |
|---|---|
| `despachante.py` | Processo principal: relógio lógico, admissão, escalonamento, saída |
| `processo.py` | Módulo de Processos (PCB) |
| `filas.py` | Módulo de Filas: global, tempo real (FIFO) e 3 filas de usuário com realimentação e aging |
| `memoria.py` | Módulo de Memória: 20 frames (8 TR + 12 usuário), LRU local, pré-carga de 1 página |
| `recursos.py` | Módulo de Recursos: semáforos contadores, alocação tudo-ou-nada |
| `arquivos.py` | Módulo de Arquivos: alocação contígua first-fit, permissões |
| `execucao.py` | Threads dos processos sincronizadas por semáforos (passagem de bastão) |
| `entrada.py` | Leitura dos três arquivos de entrada |

## Decisões de projeto (interpretações da especificação)
1. Cada tick do relógio lógico = 1 ms = 1 quantum = 1 instrução.
2. Processo de usuário com prioridade maior que 3 é tratado como prioridade 3.
3. Realimentação: após cada quantum, o processo de usuário desce um nível (até o 3).
   Aging: após 10 quanta esperando, sobe um nível.
4. Admissão: o processo só sai da fila global se obtiver todos os frames e todos os
   recursos de E/S de uma vez (evita deadlock por quebrar "posse e espera").
5. Campos de recurso no processes.txt = quantidade pedida (0 = não usa).
   Pedidos de E/S de processos de tempo real são ignorados (com aviso).
6. Processo que pede mais frames que sua área (ou mais recursos do que existem) é rejeitado.
7. Pré-carga: a primeira página da string de referência já está na memória e não conta
   como falta. As referências são distribuídas uniformemente entre as instruções.
8. As operações de arquivo são executadas após todos os processos, na ordem do arquivo.
   Arquivos que já estavam no disco não têm dono: só processos de tempo real podem apagá-los.
9. No mapa do disco, blocos livres aparecem como `0`.
