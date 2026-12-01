# Roteiro da apresentação — Pseudo-SO (10 minutos, 3 pessoas)

A divisão segue a **vida de um processo** dentro do código: cada pessoa é dona de um conjunto de arquivos e explica esses arquivos **função por função**, com o código aberto na tela.

| Quem | Tempo | Parte da vida do processo | Arquivos que explica |
|---|---|---|---|
| **Pessoa 1** | 0:00 – 3:20 | **Antes de rodar**: leitura, chegada, rejeição, admissão | `entrada.py`, `processo.py`, `main.py` (linhas 27–138 e 226–249) |
| **Pessoa 2** | 3:20 – 6:40 | **Rodando**: filas, escolha de quem usa a CPU, threads, fim do processo | `filas.py`, `execucao.py`, `main.py` (linhas 143–194) |
| **Pessoa 3** | 6:40 – 10:00 | **Recursos**: memória, E/S e disco | `memoria.py`, `recursos.py`, `arquivos.py`, `main.py` (linhas 196–223) |

Os trechos marcados com *(opcional)* podem ser cortados se o tempo apertar.

## Antes de entrar na chamada

- [ ] Terminal aberto na pasta do projeto, com fonte grande.
- [ ] Rodar `./run_tests.sh --check` uma vez: tudo deve dar `PASS`.
- [ ] VS Code aberto. Cada pessoa deixa **só os seus arquivos** abertos em abas, na ordem do roteiro. Para pular para uma linha: `Ctrl+G`.
- [ ] Ensaiar com cronômetro. Se passar do tempo, cortar os *(opcional)*, nunca a explicação do código.
- [ ] Lembrar: o **relatório** precisa indicar o uso de IA e a ferramenta usada (seção 6 do enunciado).

---

## Pessoa 1 — Antes de rodar: leitura, chegada e admissão (0:00 – 3:20)

**Abas, nesta ordem:** terminal · `main.py` · `entrada.py` · `processo.py` · `main.py` de novo

### 1. Abertura e execução (30 s)
**[terminal]** `./dispatcher exemplos/processes.txt exemplos/files.txt exemplos/string.txt`

> Boa noite, professora. Implementamos o pseudo-SO em **Python 3**, só com a biblioteca padrão. O `dispatcher` é um script de uma linha que chama o `main.py` com os três arquivos. A saída segue o formato do enunciado, e as faltas dão **7 e 15**, como no exemplo. Eu vou explicar o que acontece **antes** de um processo rodar.

### 2. `main()` — o ponto de entrada (`main.py:226-249`)
> **[226-240]** A função `main` confere se vieram os três arquivos e chama as funções de leitura. Se algum arquivo estiver errado, cai no `except` da linha 238 e mostra "Erro na entrada", sem travar.
>
> **[242-244]** Se faltar a string de referência de algum processo, imprimimos um aviso.
>
> **[245-248]** Depois cria o `Despachante`, roda os processos, executa as operações de arquivo e mostra as faltas, nessa ordem.

### 3. Leitura dos arquivos (`entrada.py`)
> **[`entrada.py:20-29`]** `ler_processos` lê cada linha, separa por vírgula e converte para inteiro. O `enumerate` da linha 23 faz o **PID ser a ordem da linha**, de 0 a n−1, como o enunciado pede. Se a linha não tiver 8 campos, dá erro.
>
> **[`entrada.py:32-44`]** `ler_strings_referencia`: a linha *i* do `string.txt` é do processo de PID *i*. Quem ficar sem linha entra na lista `missing_pids`, que gera o aviso.

### 4. O PCB (`processo.py`)
> **[`processo.py:18-41`]** A classe `Processo` é o **PCB**, o bloco de controle do processo. As linhas 21 a 30 são o que vem do arquivo. As linhas 33 a 41 são o estado que muda durante a execução: prioridade atual, tempo restante, faltas de página, tempo de espera.
>
> **[`processo.py:43-50`]** No `__post_init__`, prioridade de usuário maior que 3 vira 3 (linha 49).
>
> **[`processo.py:52-53`]** `eh_tempo_real` é só "prioridade igual a 0".

### 5. O laço do despachante (`main.py:55-64`)
> Este é o coração do sistema. Cada volta do `while` é **um tick do relógio lógico: 1 ms = 1 quantum = 1 instrução**. Em cada tick: recebe chegadas, admite, escolhe quem roda, executa um quantum, envelhece as filas e devolve o processo de usuário para a fila. *(opcional)* Usamos relógio lógico em vez de tempo real para a saída ser sempre a mesma com a mesma entrada.

### 6. Chegada e rejeição (`main.py:73-98`)
> **[73-83]** `_receber_chegadas` tira da lista `ainda_nao_chegaram`, que está ordenada por tempo de chegada, todo processo cujo tempo já chegou, desde que as filas tenham espaço (limite de 1000). Ele é rejeitado ou vai para a **fila global**.
>
> **[86-90]** Se um processo de tempo real pedir E/S, avisamos e zeramos o pedido, porque tempo real não usa E/S.
>
> **[92-98]** `_motivo_rejeicao`: rejeita quem pede mais frames do que a sua área tem (8 para tempo real, 12 para usuário) ou mais dispositivos do que existem.

### 7. Admissão: tudo ou nada e reserva (`main.py:100-138`)
> **[127-138]** `_alocar_memoria_e_recursos` é o **tudo ou nada**: primeiro vê se há frames livres na área; depois tenta pegar toda a E/S. Só se as duas coisas derem certo ele reserva a memória e carrega a **primeira página (pré-carga)**, nas linhas 133 a 137.
>
> **[110-119]** `_admitir_processos` percorre a fila global. Para não deixar um processo grande esperando para sempre enquanto pequenos passam na frente, quem já esperou **10 ticks** (`ADMISSION_WAIT_LIMIT`, linha 27) vira **reservado** (linha 117). Daí em diante, quem está atrás dele e **disputa os mesmos recursos** é pulado (linha 112). A função da linha 30 diz se dois processos disputam: mesma área de memória ou algum dispositivo em comum.
>
> **[121-125]** Quem é admitido vai para a fila de prontos e **ganha uma thread**, criada pelo despachante como o enunciado pede.

> Agora o processo está pronto. A **[Pessoa 2]** vai mostrar como ele é escolhido e executado.

---

## Pessoa 2 — Rodando: filas, CPU e threads (3:20 – 6:40)

**Abas, nesta ordem:** `filas.py` · `main.py` · `execucao.py` · terminal

### 1. As filas (`filas.py:22-49`)
> **[`filas.py:23-27`]** O `GerenciadorFilas` tem a **fila global**, a **fila de tempo real** e um dicionário com **três filas de usuário**, de níveis 1, 2 e 3. Todas são `deque`, que insere e remove das pontas rapidamente.
>
> **[`filas.py:42-49`]** `mover_para_pronto` tira o processo da fila global e o coloca na fila de tempo real ou na fila de usuário do nível da prioridade dele.

### 2. Quem roda (`filas.py:51-58` e `main.py:143-147`)
> **[`filas.py:51-58`]** `proximo_pronto`: se a fila de tempo real tiver alguém, ele sai primeiro. Senão, percorre os níveis 1, 2 e 3 e tira o primeiro da primeira fila não vazia.
>
> **[`main.py:143-147`]** `_selecionar_processo`: se quem está rodando é **tempo real**, retorna sem trocar (linha 146). Isso é o **FIFO sem preempção**. Senão, pede o próximo às filas.

### 3. Executar um quantum (`main.py:149-154` e `execucao.py`)
> **[`main.py:149-154`]** `_executar_um_quantum` imprime o cabeçalho do processo e chama `executar_instrucao` da thread dele. Se o processo terminou, chama `_finalizar`.
>
> **[`execucao.py:17-23`]** Cada processo é uma `Thread` com **dois semáforos que começam em 0**: `_pode_executar` e `_instrucao_concluida`.
>
> **[`execucao.py:25-28`]** O despachante dá `release` em *pode executar* e fica bloqueado no `acquire` de *instrução concluída*.
>
> **[`execucao.py:30-34`]** A thread está presa no `acquire` da linha 32. Ela acorda, executa uma instrução e dá `release` na linha 34, devolvendo o controle. É uma **passagem de bastão**: só um usa a CPU por vez, e a ordem não depende do escalonador real do Python.
>
> **[`execucao.py:36-50`]** Uma instrução imprime `STARTED` na primeira vez, acessa as páginas daquela instrução na memória (somando as faltas) e imprime `instruction N`. Na última, imprime `return SIGINT`.

### 4. Realimentação e aging (`main.py:156-160` e `filas.py:60-80`)
> **[`main.py:156-160`]** Depois do quantum, se o processo é de **usuário**, ele volta para a fila.
>
> **[`filas.py:60-64`]** `reinserir_apos_quantum` é a **realimentação**: soma 1 na prioridade, até o máximo de 3 (linha 62), e coloca o processo no fim daquela fila. Quem usa muita CPU vai descendo.
>
> **[`filas.py:66-80`]** `envelhecer` é o **aging**, contra starvation. A cada tick, quem está esperando nos níveis 2 e 3 soma 1 em `tempo_espera`; ao chegar em **10**, `_promover` o sobe um nível e zera o contador.

### 5. Fim do processo (`main.py:162-168`)
> `_finalizar` espera a thread terminar com `join`, **libera os frames e a E/S** e limpa quem está em execução.

### 6. Demonstração (30 s)
**[terminal]** `./dispatcher exemplos/teste_tempo_real/processes.txt exemplos/teste_tempo_real/files.txt exemplos/teste_tempo_real/string.txt`

> P0, de usuário, começa. P1, de tempo real, chega no tick 2 e **toma a CPU na hora**: as 3 instruções seguidas, sem preempção. P2, também de tempo real, espera P1 acabar (FIFO). Depois volta o usuário, e P3 vem antes de P0, porque P0 já tinha descido de nível.

> A **[Pessoa 3]** vai mostrar os gerenciadores de memória, de E/S e de arquivos.

---

## Pessoa 3 — Recursos: memória, E/S e disco (6:40 – 10:00)

**Abas, nesta ordem:** `memoria.py` · `recursos.py` · `arquivos.py` · `main.py` · terminal

### 1. Memória (`memoria.py`)
> **[`memoria.py:14-15` e `19-31`]** São **20 frames de 1 KB**, os 8 primeiros só para tempo real. Cada `Frame` guarda o **dono** (PID), a **página** carregada e o **último uso**.
>
> **[`memoria.py:40-43`]** `_indices_da_area` devolve os frames 0 a 7 para tempo real e 8 a 19 para usuário. Uma área nunca empresta para a outra.
>
> **[`memoria.py:58-64`]** `alocar` marca os frames livres da área com o dono e carrega a página de pré-carga no primeiro deles.
>
> **[`memoria.py:70-80`]** `referenciar`: procura a página **só nos frames do próprio processo** (linha 72, usando `_frames_do_processo`). Isso garante que **ninguém acessa a memória de outro**. Se achar, é acerto e atualiza o uso. Se não, é **falta de página**: escolhe uma vítima e carrega a página nela.
>
> **[`memoria.py:82-85`]** A vítima é o **LRU local**: entre os frames do processo, primeiro os vazios; senão, o de **menor último uso**. O último uso vem de um contador que aumenta a cada acesso (linhas 91-93).
>
> *(opcional)* No exemplo do enunciado, isso dá exatamente as 7 faltas de P0 (ver a cola abaixo).

### 2. E/S e deadlock (`recursos.py`)
> **[`recursos.py:13-18` e `22-25`]** 1 scanner, 2 impressoras, 1 modem e 2 SATA. Cada tipo vira um **semáforo contador** com essa quantidade.
>
> **[`recursos.py:33-42`]** `alocar` é o **tudo ou nada**: tenta um `acquire` **sem bloquear** para cada unidade (linha 37). Se alguma falhar, `_devolver` dá `release` em tudo que já tinha pegado e retorna `False`.
>
> Isso impede **deadlock**. Pela teoria, deadlock precisa das quatro condições de Coffman: exclusão mútua, posse e espera, não preempção e espera circular. O enunciado obriga as duas primeiras e a não preempção. Nós quebramos a **posse e espera**: ninguém fica segurando um recurso enquanto espera outro.
>
> **[`recursos.py:44-49`]** `liberar` devolve tudo quando o processo termina.

### 3. Arquivos (`arquivos.py`)
> **[`arquivos.py:40-45`]** O disco é uma **lista de blocos**; bloco livre é `"0"`. O dicionário `arquivos` guarda nome, início, tamanho e **dono** de cada arquivo.
>
> **[`arquivos.py:82-88`]** `_primeiro_encaixe` é o **first-fit**: anda do bloco 0 contando blocos livres seguidos. Quando a contagem chega ao tamanho pedido, devolve o início. É **alocação contígua**.
>
> **[`arquivos.py:54-64`]** `criar` recusa nome repetido, tamanho inválido ou falta de espaço; senão, grava o arquivo com o dono.
>
> **[`arquivos.py:66-75`]** `deletar`: a regra de permissão está na linha 71. **Tempo real apaga qualquer arquivo; usuário só apaga o que criou.** Arquivos que já estavam no disco não têm dono, então só tempo real pode apagá-los.
>
> **[`main.py:196-214`]** O despachante executa as operações **depois** dos processos, na ordem do arquivo, e imprime o mapa do disco.
>
> *(opcional)* No exemplo do enunciado, a última linha é `1, 0, E, 2`, ou seja, **criar**, mas o PDF mostra uma falha ao deletar. O programa segue a entrada e cria E.

### 4. Testes e conclusão (40 s)
**[terminal]** `./run_tests.sh --check`

> Cada pasta de `exemplos/` guarda a saída esperada, e o script compara tudo de uma vez. Temos testes de tempo real, de starvation na CPU e na admissão, e um de estresse com 60 processos aleatórios.
>
> Resumindo: FIFO para tempo real, filas multinível com realimentação e aging para usuário, LRU local na memória, tudo ou nada contra deadlock, first-fit no disco, tudo sincronizado com semáforos. Obrigado. Ficamos à disposição para perguntas.

### Cola: LRU do P0 do enunciado (4 frames)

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

## Perguntas prováveis sobre o código (cada um responde as do seu arquivo)

### Pessoa 1 — `entrada.py`, `processo.py`, `main.py` (chegada e admissão)
- **Onde o PID é definido?** No `enumerate` de `entrada.py:23`: é a ordem da linha.
- **O que acontece com prioridade 5?** Vira 3 em `processo.py:49`.
- **Onde está o limite de 1000 processos?** `_receber_chegadas` só tira da lista se `filas.tem_espaco()` (`main.py:74`).
- **Por que conferir os frames antes da E/S em `_alocar_memoria_e_recursos`?** Conferir memória não pega nada; a E/S, sim. Se a memória faltar, saímos antes de pegar qualquer dispositivo.
- **A reserva pode causar deadlock?** Não. Quem está rodando já tem tudo de que precisa, sempre termina e libera. O reservado só espera os recursos voltarem.
- **Por que 10 ticks?** É o mesmo limite do aging. É um parâmetro (`main.py:27`).

### Pessoa 2 — `filas.py`, `execucao.py`, `main.py` (escalonamento)
- **Um processo de usuário sozinho é preemptado?** Sim: volta para a fila a cada tick e é escolhido de novo, descendo de nível mesmo sem concorrência.
- **Por que dois semáforos e não um?** Um para cada direção: despachante → processo e processo → despachante. Com um só, o despachante não saberia quando a instrução acabou.
- **Por que o semáforo começa em 0?** Para a thread nascer bloqueada e só rodar quando o despachante mandar.
- **Onde o tempo real deixa de ser preemptado?** `main.py:145-146` e `main.py:158`: o processo de tempo real não volta para a fila depois do quantum.
- **Por que o aging não mexe na fila do nível 1?** Porque ela já é a mais alta de usuário (`filas.py:69`).

### Pessoa 3 — `memoria.py`, `recursos.py`, `arquivos.py`
- **Como um processo é impedido de ler a memória de outro?** Em `referenciar`, ele só olha `_frames_do_processo(pid)`, os frames com o seu dono (`memoria.py:52`).
- **Onde a falta de página é contada?** A memória devolve `True` na falta, e a thread soma em `faltas_pagina` (`execucao.py:49-50`).
- **Por que `acquire(blocking=False)`?** Para não ficar parado esperando: se não conseguir, devolve tudo na hora. É o que quebra a posse e espera.
- **Por que não o banqueiro?** O processo só roda quando já tem tudo e nunca pede mais nada; o banqueiro serve para pedidos que chegam aos poucos.
- **E a fragmentação?** O first-fit gera fragmentação externa: pode sobrar espaço total, mas em buracos que não cabem o arquivo.
