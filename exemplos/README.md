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
| `python3 -m unittest discover -s tests -v` | Testes automáticos de deadlock e starvation (`tests/test_deadlock_starvation.py`) |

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
- Atenção: se faltar a linha de um processo, ele roda sem acessar páginas e termina com 0 faltas, **sem aviso**.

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
| `teste2` | Mistura de prioridades e E/S | P3 pede 20 frames → rejeitado |
| `teste3_realimentacao_aging` | Realimentação + aging com 12 processos de usuário | Todos revezam; quem espera 10 quanta no nível 3 sobe para o 2. P11 (prio 1, chega no tick 4) passa na frente |
| `teste4_memoria` | Limites de memória e LRU | P0 (TR, 9 frames) e P2 (usuário, 13 frames) rejeitados; P6 (TR) espera P1 liberar a área de TR; P5 com 3 frames tem 9 faltas contra 4 de P3/P4 com 6 frames |
| `teste5_recursos` | Disputa de E/S | P1 só começa quando P0 libera o único scanner; P2 (3 impressoras) rejeitado; P5 (TR) recebe aviso |
| `teste6_arquivos` | Sistema de arquivos | 13 operações: permissões, first-fit em buracos, nome repetido, processo inexistente e fragmentação externa (op. 9) |
| `teste7_tempo_real` | Tempo real x usuário | P1 (TR) chega no tick 2 e toma a CPU de P0; P2 (TR) espera P1 terminar (FIFO) |
| `teste8_estresse` | 60 processos aleatórios | Termina sem erro. Regerar: `python3 exemplos/generate_stress_test.py exemplos/teste8_estresse` |
| `teste9_deadlock` | Pedidos cruzados de E/S | Ver abaixo |
| `teste10_starvation_cpu` | Starvation na CPU | Ver abaixo |
| `teste11_starvation_admissao` | Starvation na admissão | Ver abaixo — **limitação conhecida** |

### `teste9_deadlock`

P0 e P1 pedem **scanner + modem** (só existe 1 de cada), e os demais pedem combinações de impressoras e SATA, até o máximo do sistema (P5 pede tudo). Se cada processo pegasse um recurso de cada vez, P0 poderia ficar com o scanner e P1 com o modem, e os dois esperariam um pelo outro para sempre (**espera circular**).

Como a admissão é **tudo ou nada**, ninguém segura recurso enquanto espera (quebra a condição de **posse e espera**). Resultado esperado: **todos terminam** (`return SIGINT` para P0 a P6), e no final todos os dispositivos estão livres de novo.

O teste automático `test_naive_incremental_allocation_deadlocks` faz o experimento de controle: com alocação incremental, duas threads com pedidos cruzados **ficam travadas**.

### `teste10_starvation_cpu`

P0 tem prioridade 3 e precisa de 3 instruções. Chega um processo novo de **prioridade 1 a cada tick** (60 no total), e ele sempre ganha a CPU.

- **Com aging** (o normal): P0 sobe de nível depois de esperar e roda nos ticks **20, 32 e 45**, terminando enquanto os outros ainda estão chegando.
- **Sem aging** (o teste automático desliga): P0 só roda depois que os 60 processos acabam. Com um fluxo infinito, ele nunca rodaria. Isso é **starvation**.

### `teste11_starvation_admissao`

P0 precisa dos **12 frames** de usuário. Processos pequenos (1 frame cada) chegam um por tick e se sobrepõem, então os 12 frames nunca ficam livres ao mesmo tempo. A fila global deixa os pequenos passarem na frente.

Resultado atual: P0 só entra no tick **90**, depois que **todos** os outros terminam. Ele não trava porque a entrada é finita, mas com um fluxo infinito esperaria para sempre. O teste automático está marcado com `@expectedFailure`; quando a admissão ganhar uma regra contra starvation (ex.: reservar a vez de quem espera há muito tempo), basta remover essa marcação.
