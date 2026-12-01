# Testes do pseudo-SO

Cada pasta tem os **três arquivos de entrada** do programa e um `expected_output.txt` com a saída gravada.

```
./dispatcher exemplos/<pasta>/processes.txt exemplos/<pasta>/files.txt exemplos/<pasta>/string.txt
```

Para rodar tudo de uma vez (na raiz do projeto):

| Comando | O que faz |
|---|---|
| `./run_tests.sh` | Roda todas as pastas e grava (sobrescreve) o `expected_output.txt` de cada uma |
| `./run_tests.sh --check` | Roda de novo e compara com o `expected_output.txt` (mostra PASS/FAIL) |

> Use `--check` depois de mexer no código. Só rode `./run_tests.sh` sem `--check` quando a mudança na saída for intencional.

---

## Como funciona cada arquivo `.txt`

Os campos são separados por vírgula; espaços são ignorados. Linhas em branco são ignoradas.

### `processes.txt` — um processo por linha

```
<chegada>, <prioridade>, <tempo de CPU>, <frames>, <impressoras>, <scanners>, <modems>, <SATA>
```

| Campo | Significado | Regras |
|---|---|---|
| chegada | Tick (ms) em que o processo chega | 0, 1, 2… |
| prioridade | `0` = tempo real; `1`, `2`, `3` = usuário | Usuário com valor > 3 vira 3 |
| tempo de CPU | Quantas instruções (= ticks = quanta) ele executa | ≥ 1 |
| frames | Tamanho máximo do working set | TR: 1 a 8 · usuário: 1 a 12 (senão é **rejeitado**) |
| impressoras | Quantidade pedida (0 = não usa) | máx. 2 |
| scanners | Quantidade pedida | máx. 1 |
| modems | Quantidade pedida | máx. 1 |
| SATA | Quantidade pedida | máx. 2 |

- O **PID é a ordem da linha**: a 1ª linha é o P0, a 2ª é o P1…
- Pedir mais dispositivos do que existem → processo **rejeitado**.
- Processo de tempo real que pede E/S → **aviso** e o pedido é ignorado.

Exemplo: `2, 0, 3, 4, 0, 0, 0, 0` → chega no tick 2, tempo real, 3 instruções, 4 frames, sem E/S.

### `string.txt` — uma string de referência por linha

```
1,2,3,4,1,2,5,1,2,3,4,5
```

- A **linha i é do processo de PID i** (a 1ª linha é do P0).
- Cada número é uma **página** acessada, na ordem.
- A **primeira página já começa carregada** (pré-carga) e não conta como falta.
- As páginas são distribuídas entre as instruções do processo. O total de faltas depende só da ordem das páginas e do número de frames.
- Se faltar a linha de um processo, o despachante imprime um **aviso** e o processo roda sem acessar páginas (0 faltas).

### `files.txt` — disco e operações de arquivo

```
10          <- linha 1: total de blocos do disco
3           <- linha 2: quantos arquivos já estão gravados (n)
X, 0, 2     <- n linhas: <nome>, <primeiro bloco>, <quantidade de blocos>
Y, 3, 1
Z, 5, 3
0, 0, A, 5  <- daqui em diante, uma operação por linha
0, 1, X
```

| Operação | Formato | Exemplo |
|---|---|---|
| Criar | `<PID>, 0, <nome>, <blocos>` | `0, 0, A, 5` → P0 cria A com 5 blocos |
| Deletar | `<PID>, 1, <nome>` | `0, 1, X` → P0 apaga X |

- Criação usa **first-fit**: o primeiro trecho de blocos livres **seguidos** a partir do bloco 0.
- **Tempo real** apaga qualquer arquivo; **usuário** só apaga o que ele mesmo criou.
- Arquivos que já estavam no disco não têm dono: só tempo real pode apagá-los.
- As operações rodam **depois** que todos os processos terminam, na ordem do arquivo.
- No mapa final, bloco livre aparece como `0`.

---

## O que cada pasta testa

| Pasta | Objetivo | O que observar na saída |
|---|---|---|
| `exemplos/` (raiz) | Exemplo do enunciado | P0 = 7 e P1 = 15 faltas. A operação 5 **cria** E (a linha é `1, 0, E, 2`), diferente do PDF do enunciado |
| `teste_tempo_real` | Tempo real x usuário | P1 (TR) chega no tick 2 e toma a CPU de P0; P2 (TR) espera P1 terminar (FIFO); só depois os processos de usuário voltam |
| `teste_starvation_cpu` | Starvation na CPU (aging) | Ver abaixo |
| `teste_starvation_admissao` | Starvation na admissão (reserva na fila global) | Ver abaixo |
| `teste_estresse` | 60 processos e 40 operações de arquivo aleatórios (semente fixa 42) | Todos os 60 processos terminam (`return SIGINT`), sem erro |
| `teste_deadlock` | — | **Pasta vazia**: sem os três `.txt`, o `run_tests.sh` pula essa pasta (SKIP) |

### `teste_tempo_real`

P0 é de usuário e começa sozinho. P1, de **tempo real**, chega no tick 2 e **toma a CPU nesse mesmo tick**, rodando até o fim (FIFO **sem preempção**). P2, também de tempo real, chega no tick 3 mas **espera P1 terminar**. Só depois os processos de usuário voltam: P3 (nível 1) roda antes de P0, que já tinha descido para o nível 3 pela realimentação.

### `teste_starvation_cpu`

P0 tem prioridade 3 e precisa de 3 instruções. Chega um processo novo de **prioridade 1 a cada tick** (60 no total), e ele sempre ganharia a CPU.

Graças ao **aging** (`envelhecer()` em `filas.py`), P0 sobe de nível depois de esperar 10 quanta e roda nos ticks **20, 32 e 45**, terminando enquanto os outros ainda estão chegando. Sem aging, P0 só rodaria depois que os 60 processos acabassem; com um fluxo infinito, nunca rodaria. Isso é **starvation**.

### `teste_starvation_admissao`

P0 precisa dos **12 frames** de usuário. Processos pequenos (1 frame cada) chegam um por tick e se sobrepõem, então os 12 frames nunca ficam livres ao mesmo tempo, e a fila global deixaria os pequenos passarem na frente.

Existe uma regra contra starvation na admissão (`ADMISSION_WAIT_LIMIT` e `_admitir_processos()` em `main.py`): depois de **10 ticks** na fila global, o processo ganha **reserva**. Ninguém atrás dele que dispute os mesmos recursos (mesma área de memória ou algum dispositivo de E/S em comum) é admitido antes dele, então os frames liberados vão se acumulando até ele caber. Resultado: P0 começa no tick **33** (sem a regra, seria só no tick 90, depois de todos).

Processos que **não** disputam nada com o reservado continuam entrando normalmente. Por exemplo, um processo de tempo real usa a outra área de memória e não é bloqueado por uma reserva de usuário.

### `teste_estresse`

Entrada gerada pelo `generate_stress_test.py` com semente fixa (sempre os mesmos números). Serve para garantir que o sistema aguenta muitos processos misturados (tempo real, usuário, E/S, rejeições) sem travar ou dar erro. Para gerar de novo:

```
python3 exemplos/generate_stress_test.py exemplos/teste_estresse
```
