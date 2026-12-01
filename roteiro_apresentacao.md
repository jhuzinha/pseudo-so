# Roteiro da apresentação — Pseudo-SO (10 minutos, 3 pessoas)

| Quem | Tempo | Assunto | Teoria que aparece |
|---|---|---|---|
| **Pessoa 1** | 0:00 – 3:20 | Visão geral, como rodar, arquitetura, despachante, PCB, threads e semáforos | Modelo de processos, PCB, semáforos |
| **Pessoa 2** | 3:20 – 6:40 | Escalonamento (filas) e memória | MLFQ, starvation e aging, paginação, LRU, Belady |
| **Pessoa 3** | 6:40 – 10:00 | Recursos de E/S, deadlock, admissão, arquivos, testes e conclusão | Condições de Coffman, starvation na admissão, alocação contígua, first-fit |

Cada pessoa **mostra o próprio trecho de código** enquanto fala; o enunciado exige que todos expliquem o código.
Os trechos marcados com *(opcional)* podem ser cortados se o tempo apertar.

## Antes de entrar na chamada

- [ ] Terminal aberto na pasta do projeto, com fonte grande.
- [ ] Rodar `./run_tests.sh --check` uma vez: tudo deve dar `PASS`.
- [ ] VS Code com os arquivos de cada parte abertos em abas (lista em cada roteiro). Para pular para uma linha: `Ctrl+G`.
- [ ] Deixar os comandos das demonstrações copiados num bloco de notas (estão em cada roteiro).
- [ ] Ensaiar com cronômetro: cada parte tem cerca de **350 palavras de fala + demonstração**.
- [ ] Lembrar: o **relatório** precisa indicar o uso de IA e a ferramenta usada (seção 6 do enunciado).

---

## Pessoa 1 — Visão geral, despachante e sincronização (0:00 – 3:20)

**Abas abertas:** terminal · `main.py` · `processo.py` · `execucao.py`

**Demonstração:**
```
./dispatcher exemplos/processes.txt exemplos/files.txt exemplos/string.txt
```

> **[terminal]** Boa noite, professora. Nosso grupo implementou o pseudo-SO em **Python 3**, usando só a biblioteca padrão: `threading`, `collections` e `dataclasses`. Para rodar, é como no enunciado: `./dispatcher` seguido dos três arquivos. *(roda o comando)*
>
> A saída segue o formato pedido: o bloco `dispatcher` com os dados de cada processo, as instruções, as operações de arquivo, o mapa do disco e as faltas de página: **7 para P0 e 15 para P1**, como no exemplo.

> **[abas dos arquivos]** Dividimos o código nos cinco módulos pedidos (`processo`, `filas`, `memoria`, `recursos` e `arquivos`) e criamos mais dois de apoio: `entrada`, que lê os arquivos, e `execucao`, que cuida das threads. O processo principal, o **despachante**, fica no `main.py`, e **é o único módulo que conhece todos os outros**: ele orquestra tudo.

> **[`main.py:55`]** O coração é este laço. Usamos um **relógio lógico**: cada volta é um tick, e **1 tick = 1 ms = 1 quantum = 1 instrução**. Em cada tick o despachante:
> 1. recebe os processos que chegaram;
> 2. admite quem conseguiu memória e E/S;
> 3. escolhe quem usa a CPU;
> 4. cede um quantum;
> 5. aplica o envelhecimento;
> 6. devolve o processo de usuário para a fila.
>
> *(opcional)* Escolhemos relógio lógico porque deixa a saída **determinística**: a mesma entrada dá sempre a mesma saída, e isso nos permitiu montar testes que comparam a saída.

> **[`processo.py:18`]** Cada processo tem um **PCB**, o bloco de controle do processo: a classe `Processo`, com PID, prioridade, tempo restante, frames, pedidos de E/S e a string de referência. O PID é a ordem da linha no arquivo, de 0 a n−1.

> **[`execucao.py:25`]** Agora a sincronização. O enunciado pede semáforos, monitores ou troca de mensagens, e nós usamos **semáforos**. Cada processo é uma **thread**, criada pelo despachante quando o processo é admitido (`main.py:121`). Para garantir que só um use a CPU por vez, fizemos uma **passagem de bastão com dois semáforos que começam em zero**:
> - o despachante dá `release` em *pode executar* e fica bloqueado em *instrução concluída*;
> - a thread acorda, executa uma instrução e dá `release` em *instrução concluída*, devolvendo o bastão.
>
> Assim a ordem da saída não depende de como o sistema operacional real escalona as threads do Python.

> Agora a **[Pessoa 2]** vai explicar como o despachante decide quem roda e como funciona a memória.

---

## Pessoa 2 — Escalonamento e memória (3:20 – 6:40)

**Abas abertas:** `main.py` · `filas.py` · `memoria.py` · terminal

**Demonstração:**
```
./dispatcher exemplos/teste_tempo_real/processes.txt exemplos/teste_tempo_real/files.txt exemplos/teste_tempo_real/string.txt
```

> **[`main.py:143`]** Temos dois tipos de processo. Os de **tempo real**, prioridade 0, vão para uma fila **FIFO sem preempção**: quando começam, rodam até terminar. É esta linha: se quem está rodando é tempo real, o despachante não troca.

> **[`filas.py:51`]** Os de usuário usam **filas multinível com realimentação**, com três níveis. A função `proximo_pronto` atende primeiro o tempo real; se não houver nenhum, pega o primeiro da fila de maior prioridade. Dentro de cada nível é **round-robin com quantum de 1 ms**.

> **[`filas.py:60`]** A **realimentação**: a cada quantum usado, o processo desce um nível, até o 3. A ideia da teoria é que o escalonador não sabe quanto cada processo vai durar, então **aprende pelo comportamento**: os curtos terminam logo e os longos descem.
>
> **[`filas.py:66`]** O risco disso é **starvation** de quem fica lá embaixo. Para evitar, implementamos o **aging**: quem espera **10 quanta** sobe um nível.

> **[terminal]** *(roda o teste de tempo real)* P0 é de usuário e começa rodando. P1, de tempo real, chega no tick 2 e **toma a CPU na hora**, rodando as 3 instruções seguidas até o fim. P2, também de tempo real, **espera P1 terminar**, porque a fila é FIFO. Só depois os processos de usuário voltam, e P3 vem antes de P0, porque P0 já tinha descido de nível.

> **[`memoria.py:40`]** Na memória são **20 frames: 8 só para tempo real e 12 só para usuário**. Um processo que pede mais frames do que a sua área tem é rejeitado.
>
> **[`memoria.py:52`]** Cada frame tem um **dono**, e o processo só procura páginas nos próprios frames, então **nunca acessa a memória de outro**. É a proteção pedida no enunciado.

> **[`memoria.py:82`]** A substituição é **LRU local**: a vítima é a página usada há mais tempo, mas escolhida só entre os frames do próprio processo. A cada acesso gravamos um contador no frame, e a vítima é a de menor valor.
>
> No exemplo do enunciado, P0 tem 4 frames e a string `1,2,3,4,1,2,5,1,2,3,4,5`. A primeira página entra por **pré-carga** (`main.py:133-137`) e não conta como falta, e o total dá exatamente as **7 faltas** esperadas. Quando chega a página 5, a vítima é a 3 e não a 1, porque a 1 e a 2 acabaram de ser usadas.
>
> *(opcional)* E o LRU, por ser um algoritmo de pilha, **não sofre a anomalia de Belady**: mais frames nunca geram mais faltas.

> A **[Pessoa 3]** vai mostrar os recursos de E/S, a admissão, o sistema de arquivos e os testes.

### Cola para a Pessoa 2: LRU do P0 do enunciado (4 frames)

Se a professora pedir o passo a passo, use esta tabela:

| Página | Resultado | Frames depois |
|---|---|---|
| 1 | pré-carga | 1 |
| 2 | **falta** | 1 2 |
| 3 | **falta** | 1 2 3 |
| 4 | **falta** | 1 2 3 4 |
| 1 | acerto | 1 2 3 4 |
| 2 | acerto | 1 2 3 4 |
| 5 | **falta** (sai o 3) | 1 2 5 4 |
| 1 | acerto | 1 2 5 4 |
| 2 | acerto | 1 2 5 4 |
| 3 | **falta** (sai o 4) | 1 2 5 3 |
| 4 | **falta** (sai o 5) | 1 2 4 3 |
| 5 | **falta** (sai o 1) | 5 2 4 3 |

Total: **7 faltas** (seriam 8 sem a pré-carga).

---

## Pessoa 3 — E/S, deadlock, admissão, arquivos, testes e conclusão (6:40 – 10:00)

**Abas abertas:** `recursos.py` · `main.py` · `arquivos.py` · terminal

**Demonstrações:**
```
./dispatcher exemplos/teste_starvation_cpu/processes.txt exemplos/teste_starvation_cpu/files.txt exemplos/teste_starvation_cpu/string.txt | grep "instruction" | grep -n "^P0 "
./dispatcher exemplos/teste_starvation_admissao/processes.txt exemplos/teste_starvation_admissao/files.txt exemplos/teste_starvation_admissao/string.txt | grep "instruction" | grep -n "^P0 "
./run_tests.sh --check
```

> **[`recursos.py:22`]** Os recursos são **1 scanner, 2 impressoras, 1 modem e 2 SATA**. Cada tipo é um **semáforo contador** iniciado com a quantidade disponível.

> **[`recursos.py:33`]** O ponto principal aqui é o **deadlock**. Pela teoria, ele só acontece se as **quatro condições de Coffman** valem juntas: exclusão mútua, posse e espera, não preempção e espera circular. O enunciado **obriga** duas delas: exclusão mútua e não preempção. Então quebramos a **posse e espera**: a alocação é **tudo ou nada**. O processo tenta pegar todas as unidades que pediu; se faltar uma, **devolve tudo** e continua na fila global sem segurar nada. Por isso não existe deadlock.

> **[`main.py:100`]** Mas o tudo ou nada cria outro problema: um processo grande, por exemplo um que pede os 12 frames de usuário, pode ficar **esperando para sempre** enquanto processos pequenos passam na frente dele na fila global. É **starvation na admissão**.
>
> A solução usa a mesma ideia do aging: depois de **10 ticks** na fila global, o processo ganha uma **reserva**, e ninguém atrás dele que dispute os mesmos recursos entra antes. Disputar quer dizer usar a mesma área de memória ou algum dispositivo em comum. Quem não disputa nada com ele, como um processo de tempo real, continua entrando normalmente.

> **[terminal]** *(roda os dois primeiros comandos)* O número antes dos dois pontos é o quantum em que P0 usou a CPU.
> - **Starvation na CPU:** P0 tem prioridade 3 e chega um processo de prioridade 1 a cada tick. Mesmo assim, graças ao aging, ele roda nos quanta **21, 33 e 46**, no meio do fluxo.
> - **Starvation na admissão:** P0 pede os 12 frames. Com a reserva, ele começa no quantum **34**. Sem ela, só entrava no 91, depois de todo mundo.

> **[`arquivos.py:82`]** O sistema de arquivos usa **alocação contígua com first-fit**, sempre a partir do bloco 0: a função conta blocos livres seguidos e devolve o primeiro trecho onde o arquivo cabe.
>
> **[`arquivos.py:71`]** A permissão: **tempo real apaga qualquer arquivo; usuário só apaga o que criou**. As operações rodam depois dos processos, e no mapa o bloco livre aparece como `0`.
>
> *(opcional)* Um detalhe: no exemplo do enunciado, a última operação é `1, 0, E, 2`, ou seja, **criar**, mas a saída do PDF diz que falhou ao deletar. Nosso programa segue a entrada e cria o E nos blocos 8 e 9.

> **[terminal]** *(roda `./run_tests.sh --check`)* Por fim, cada pasta de teste guarda a saída esperada, e esse script compara tudo de uma vez. Também temos um teste de estresse com **60 processos aleatórios**: todos terminam, sem travar.

> Para resumir:
> - FIFO para tempo real;
> - filas multinível com realimentação e aging para usuário;
> - LRU local na memória;
> - tudo ou nada contra deadlock, com reserva contra starvation na admissão;
> - first-fit no disco;
> - tudo sincronizado com semáforos.
>
> Obrigado. Ficamos à disposição para perguntas.

---

## Perguntas prováveis (cada um responde as da sua parte)

### Pessoa 1
- **Por que threads e não processos de verdade (fork, multiprocessing)?** Threads compartilham a memória do programa, então o despachante e os módulos usam as mesmas estruturas sem precisar trocar mensagens. O enunciado permite os dois.
- **Por que dois semáforos e não um só?** Um para cada direção: despachante → processo ("pode executar") e processo → despachante ("terminei a instrução"). Com um só, o despachante não saberia quando a instrução acabou.
- **Por que relógio lógico e não `sleep(0.001)`?** O `sleep` depende do sistema operacional real e não é exato. O relógio lógico dá uma saída determinística e testável.
- **Quem cria os processos?** O despachante, na admissão (`main.py:121`, função `_iniciar_processo`), como pede o enunciado.
- **E se faltar a linha de um processo no `string.txt`?** O despachante imprime um aviso e o processo roda sem acessar páginas (`main.py`, função `main`).

### Pessoa 2
- **Um processo de usuário sozinho é preemptado?** Sim. A cada tick ele volta para a fila e é escolhido de novo, e desce de nível mesmo sem concorrência. Foi uma decisão do grupo.
- **E se a prioridade de usuário vier maior que 3?** Vira 3 (`processo.py:49`).
- **O que acontece numa falta de página?** Conta a falta e carrega a página no lugar da vítima LRU. Pelo enunciado, o processo **não perde a CPU**.
- **O número de faltas muda se as referências forem distribuídas de outro jeito entre as instruções?** Não. Com frames fixos, o LRU só depende da ordem da string.
- **Onde fica o aging?** `filas.py:66` (`envelhecer`) e `filas.py:76` (`_promover`).

### Pessoa 3
- **Por que não o algoritmo do banqueiro?** O tudo ou nada é mais simples e suficiente: o processo só roda quando já tem tudo, então nunca pede nada durante a execução. O banqueiro faz sentido quando os pedidos chegam aos poucos.
- **A reserva não pode causar deadlock?** Não. Quem já está rodando tem tudo de que precisa e não pede mais nada, então sempre termina e libera os recursos. O reservado só espera os recursos voltarem.
- **Por que 10 ticks?** É o mesmo limite do aging das filas de usuário (`ADMISSION_WAIT_LIMIT` em `main.py:27`). É um parâmetro: um valor menor favorece os grandes, um maior favorece a vazão.
- **E a fragmentação?** O first-fit gera **fragmentação externa**: pode haver blocos livres suficientes no total, mas espalhados em buracos que não cabem o arquivo.
- **Quem pode apagar os arquivos que já estavam no disco?** Só tempo real, porque eles não têm dono.
- **E se um processo de tempo real pedir E/S?** O despachante imprime um aviso e ignora o pedido (`main.py:86`), porque pelo enunciado tempo real não usa E/S.
