# Relatório — SimES: simulador de E/S e de sistema de arquivos

**Integrantes:** [nome completo de TODOS os integrantes, separados por vírgula]

**Repositório:** [https://github.com/usuario/repositorio — o repositório público do grupo]

<!--
INSTRUÇÕES DO MODELO (apaguem este bloco antes de entregar)
- Este relatório é a entrega: exportem-no para PDF e CADA integrante envia o PDF no Moodle.
- Nomes completos de todos os integrantes e o link do repositório público são obrigatórios
  (linhas acima). Não coloquem matrícula, e-mail, telefone ou outro dado pessoal.
- Mantenham EXATAMENTE os títulos numerados (## 0. ... ## 8.) e os campos em negrito.
- Na seção 3, mantenham X1 a X5 e só as seções dos experimentos do escopo do grupo
  (M1 = X6, M2 = X7, M3 = X8, M4 = X9, M5 = X10, M6 = X11, integração = X12, bônus = X13).
  Apaguem as seções dos experimentos que o grupo não fez.
- Substituam todo texto entre colchetes [ ... ] pelo conteúdo do grupo.
- O campo **Veredito:** aceita só: CONFIRMADA, PARCIALMENTE CONFIRMADA ou REFUTADA.
- Em **Evidências:**, citem arquivos que existam no repositório (resultados/..., graficos/...).
- Antes de entregar, rodem:  python3 ferramentas/validar_entrega.py
-->

## 0. Resumo

[Até 10 linhas: o que o grupo implementou, quais módulos escolheu e os 3 resultados mais importantes.]

## 1. Escopo realizado

| Parte | Situação | Observação |
|---|---|---|
| N1 · Dispositivo (fornecido) | usado | — |
| N2 · Subsistema de E/S (SSTF, SCAN, polling, interrupção) | [completo / parcial] | [ ] |
| N3 · Sistema de arquivos | [completo / parcial] | [ ] |
| N4 · Experimentos X1–X5 e relatório | [completo / parcial] | [ ] |
| [M? · nome do módulo] | [completo / parcial] | [ ] |
| [Integração (grupos de 4)] | [completo / parcial] | [ ] |
| [Bônus flash] | [completo / parcial / não feito] | [ ] |

Resultado dos testes automáticos (`python3 executar.py testes`): [cole a última linha, ex.: "Ran 26 tests ... OK (skipped=6)"]

## 2. Implementação

### N2 — Subsistema de E/S

**Onde:** [arquivos e funções]

**Decisões:** [como implementaram SSTF, SCAN, polling e interrupção; casos especiais]

**Dificuldades:** [o que deu trabalho e como resolveram]

### N3 — Sistema de arquivos

**Onde:** [arquivos e funções]

**Decisões:** [resolução de caminhos, tabelas de arquivos abertos, leitura e escrita, unlink com arquivo aberto]

**Dificuldades:** [ ]

### [M? — nome do módulo]

**Onde:** [ ]

**Decisões:** [ ]

**Dificuldades:** [ ]

## 3. Experimentos

Todos os números vêm de `python3 executar.py experimentos` (resultados oficiais). Algumas
análises usam também medições extras feitas com `python3 analise_extra.py`, que usa as mesmas
cargas e parâmetros e grava só `resultados/analise_extra.txt` (não altera os CSVs oficiais).

### X1 — Escalonadores sob quatro padrões de carga

**Hipótese:** SSTF e SCAN vão reduzir o deslocamento do braço e o tempo de resposta em relação ao FCFS nas quatro cargas. O SSTF terá a menor resposta média; o SCAN, por varrer o disco de forma regular, terá a menor espera máxima (menos inanição). O maior ganho deve aparecer nas rajadas, em que a fila fica longa e há muito o que reordenar, e o menor na carga sequencial, que já chega ordenada.

**Fundamentação:** Silberschatz, 10.1.1 e 10.4: o tempo de acesso ao disco é dominado pela busca e pela latência rotacional; o FCFS é justo mas não reduz a busca (10.4.1); o SSTF sempre escolhe a menor busca e pode deixar pedidos distantes esperando, o que causa inanição (10.4.2); o SCAN atende numa varredura de borda a borda, o que limita a espera (10.4.3). No modelo (`parametros.py`), uma busca custa 1 ms + 0,003 ms por cilindro, todo pedido que não começa no bloco seguinte ao último transferido paga 4,17 ms de rotação, e 8 blocos transferem em 0,32 ms.

**Configuração:** cargas padronizadas `es_sequencial`, `es_aleatoria`, `es_concentrada` e `es_rajadas` (2.000 pedidos de 8 blocos cada), disco rígido, CPU por interrupção, escalonadores FCFS, SSTF e SCAN. Indicadores: deslocamento total do braço, resposta média e no percentil 95, maior espera e vazão. Medição extra: utilização do disco (fração do tempo em que ele está atendendo) e tempo médio de serviço.

**Resultados:** deslocamento em cilindros; tempos em ms; vazão em requisições por segundo.

| Carga | Escalonador | Deslocamento | Resposta média | Resposta p95 | Espera máxima | Vazão | Utilização do disco | Serviço médio |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| sequencial | FCFS | 7.184.093 | 10.241,05 | 19.565,45 | 20.598,06 | 61,48 | 100% | 16,27 |
| sequencial | SSTF | 2.336.365 | 17,39 | 32,79 | 37,44 | 167,49 | 95% | 5,67 |
| sequencial | SCAN | 2.469.069 | 23,21 | 43,65 | 48,59 | 167,41 | 99% | 5,89 |
| aleatória | FCFS | 3.316.472 | 50,10 | 145,09 | 193,52 | 82,45 | 86% | 10,46 |
| aleatória | SSTF | 2.631.714 | 20,99 | 48,61 | 116,65 | 82,45 | 78% | 9,44 |
| aleatória | SCAN | 3.372.680 | 31,53 | 65,06 | 116,73 | 82,36 | 90% | 10,89 |
| concentrada | FCFS | 1.864.164 | 19,80 | 48,57 | 96,02 | 83,81 | 69% | 8,29 |
| concentrada | SSTF | 1.613.030 | 15,02 | 37,20 | 130,52 | 83,81 | 66% | 7,91 |
| concentrada | SCAN | 3.338.708 | 33,20 | 68,33 | 118,75 | 83,70 | 91% | 10,83 |
| rajadas | FCFS | 3.341.490 | 266,97 | 505,32 | 597,29 | 83,46 | 88% | 10,50 |
| rajadas | SSTF | 209.811 | 147,49 | 277,72 | 296,99 | 84,42 | 49% | 5,80 |
| rajadas | SCAN | 199.955 | 148,62 | 278,70 | 285,44 | 84,42 | 49% | 5,80 |

**Evidências:** resultados/es.csv (experimento=X1); resultados/analise_extra.txt (seções 1 e 2); graficos/X1_resposta_media_ms.png; graficos/X1_deslocamento_total.png; graficos/X1_espera_max_ms.png

**Análise:** SSTF e SCAN foram melhores que o FCFS em resposta média em três das quatro cargas, mas não em todas, e o maior ganho apareceu justamente na carga sequencial, ao contrário do previsto.

- **Sequencial:** a carga tem 2 processos, cada um lendo em sequência numa região diferente do disco, com um pedido a cada 5,96 ms. O FCFS atende na ordem de chegada e alterna entre as duas regiões: quase todo pedido paga uma busca longa e a rotação, e o serviço médio sobe para 16,27 ms, quase o triplo do intervalo entre chegadas. O disco fica 100% ocupado, a fila cresce durante toda a carga e a resposta média chega a 10 s. SSTF e SCAN continuam no mesmo fluxo enquanto há pedidos dele; o pedido seguinte começa no bloco vizinho do último transferido, então não paga busca nem rotação, e o serviço cai para cerca de 5,7 ms. Cada processo é sequencial, mas o disco recebe dois fluxos intercalados, e só um escalonador que reordena recupera a sequência.
- **Aleatória:** o SSTF tem a melhor média (21 ms, 58% menos que o FCFS). O SCAN melhora a média (31,5 ms), mas percorre mais cilindros que o próprio FCFS (3,37 milhões contra 3,32 milhões): com um pedido a cada 12 ms e serviço de cerca de 10 ms, a fila é curta, e o SCAN gasta deslocamento indo até as bordas do disco (0 ou 4.999) sem pedidos lá. A vazão é igual nos três (82 req/s) porque o disco não satura: ela é ditada pelo ritmo de chegada.
- **Concentrada:** o SSTF tem a menor média (15 ms), mas a maior espera máxima (130,5 ms contra 96 do FCFS): enquanto chegam pedidos perto da cabeça, os distantes esperam, que é o efeito de inanição da seção 10.4.2. O SCAN é o pior em média (33 ms) e em deslocamento (o dobro do SSTF), porque cada varredura vai até a borda mesmo com os pedidos concentrados numa faixa; sua utilização sobe para 91%. É a motivação do LOOK e do C-LOOK, que invertem no último pedido.
- **Rajadas:** muitos pedidos chegam juntos e a fila fica longa. SSTF e SCAN reordenam a rajada, reduzem o deslocamento a cerca de 6% do FCFS e o serviço médio de 10,5 para 5,8 ms; a resposta média cai quase à metade e a espera máxima a menos da metade. Aqui o SCAN tem a menor espera máxima (285 ms), como previsto.
- A previsão de que o SCAN teria sempre a menor espera máxima só se confirmou nas rajadas; na aleatória ele empata com o SSTF e na concentrada fica atrás do FCFS.

**Veredito:** PARCIALMENTE CONFIRMADA

### X2 — Polling × interrupção conforme o dispositivo

**Hipótese:** No disco rígido o polling vai gastar muito mais CPU que a interrupção, porque a CPU fica ocupada durante toda a busca e a rotação. No dispositivo rápido a diferença vai diminuir muito, e o polling pode até sair mais barato, porque o atendimento inteiro fica mais curto que o custo de tratar as interrupções. O tempo de resposta não deve mudar entre os modos.

**Fundamentação:** Silberschatz, 13.2.1 (polling: espera ocupada, eficiente só quando o dispositivo responde rápido) e 13.2.2 (interrupções: a CPU só é envolvida quando o dispositivo avisa, mas cada interrupção custa salvar o estado e trocar de contexto). Regras do modelo (`cpu.py`): o polling custa a duração inteira do atendimento; a interrupção custa n_blocos × (0,015 + 0,002) ms, ou seja, 0,136 ms para 8 blocos, qualquer que seja o dispositivo. O dispositivo rápido não tem busca nem rotação e transfere 8 blocos em 0,064 ms.

**Configuração:** escalonador FCFS, cargas `es_aleatoria` e `es_sequencial`, dispositivos `hdd` e `rapido`, modos `polling` e `interrupcao`. Indicador principal: porcentagem do tempo total que a CPU gasta com E/S.

**Resultados:**

| Dispositivo | Carga | Modo | CPU com E/S | Resposta média (ms) | Tempo total (ms) |
|---|---|---|---:|---:|---:|
| hdd | aleatória | polling | 86,28% | 50,10 | 24.256,65 |
| hdd | aleatória | interrupção | 1,12% | 50,10 | 24.256,65 |
| hdd | sequencial | polling | 100,00% | 10.241,05 | 32.533,04 |
| hdd | sequencial | interrupção | 0,84% | 10.241,05 | 32.533,04 |
| rápido | aleatória | polling | 0,53% | 0,06 | 24.244,38 |
| rápido | aleatória | interrupção | 1,12% | 0,06 | 24.244,38 |
| rápido | sequencial | polling | 1,07% | 0,06 | 11.918,78 |
| rápido | sequencial | interrupção | 2,28% | 0,06 | 11.918,78 |

**Evidências:** resultados/es.csv (experimento=X2); graficos/X2_cpu.png

**Análise:**

- **Disco rígido:** o polling consome exatamente a fração do tempo em que o disco está ocupado: 86% na aleatória (a mesma utilização medida no X1 com FCFS) e 100% na sequencial, em que o FCFS satura o disco. A interrupção gasta só 0,136 ms por pedido, contra cerca de 10 ms de atendimento, e fica em torno de 1%.
- **Dispositivo rápido:** a relação se inverte. O atendimento inteiro dura 0,064 ms, menos que as 8 interrupções e cópias (0,136 ms), e o polling gasta cerca de metade da CPU da interrupção (0,53% contra 1,12% na aleatória; 1,07% contra 2,28% na sequencial).
- **Mesmo trabalho, porcentagens diferentes:** com interrupção, o trabalho de CPU é o mesmo em todas as linhas (2.000 × 0,136 = 272 ms). A porcentagem muda só porque o tempo total muda: 11,9 s na sequencial do dispositivo rápido, 32,5 s no disco rígido saturado.
- **Tempo de resposta:** é idêntico nos dois modos porque, no modelo, o custo de CPU não atrasa o dispositivo. Na prática, o polling ainda tira a CPU de outros processos, e a interrupção acrescenta latência a cada aviso.
- **Sistemas reais:** discos rígidos sempre usam interrupções (com DMA, que reduz o custo a uma interrupção por pedido, seção 13.2.3). Para SSDs NVMe muito rápidos, o Linux oferece filas de polling no driver NVMe, usadas pelo io_uring com `IORING_SETUP_IOPOLL`, exatamente porque a interrupção passa a pesar mais que a espera.

**Veredito:** CONFIRMADA

### X3 — Acesso sequencial × direto

**Hipótese:** As duas cargas farão cerca de 1 acesso por leitura ou escrita de 4 KiB, mas o tempo por operação será bem menor no compilador (acesso sequencial), que lê blocos vizinhos sem pagar busca e rotação, do que no banco de dados (acesso direto), em que cada posição aleatória paga busca e rotação. O `seek` não deve gerar acessos.

**Fundamentação:** Silberschatz, 11.2.1 e 11.2.2 (acesso sequencial e direto), 12.4.1 (na alocação contígua, os blocos lógicos consecutivos são fisicamente vizinhos) e 10.1.1 (tempo de posicionamento = busca + latência rotacional). Regras do modelo (`sistema.py`): `read` e `write` acessam os blocos que contêm os bytes pedidos; `open` lê um bloco por diretório do caminho; `close` grava o diretório pai só se o arquivo mudou; `seek` não acessa o disco. No disco (`disco.py`), o bloco seguinte ao último transferido não paga rotação.

**Configuração:** carga `fs_compilador` (3 compilações de 40 fontes e 15 cabeçalhos, lidos inteiros em pedaços de 4 KiB, gravando um objeto por fonte) e carga `fs_banco_dados` (3.000 transações numa tabela de 64 MiB: `seek` para uma posição aleatória e leitura de 4 KiB em 80% das vezes, ou escrita de 4 KiB mais 512 bytes no log). Alocação contígua. Indicadores: acessos e tempo por operação.

**Resultados:**

| Carga | Operações | Acessos | Acessos por operação | Tempo total (ms) | Tempo médio por operação (ms) |
|---|---:|---:|---:|---:|---:|
| compilador | 3.904 | 5.400 | 1,38 | 11.986,65 | 3,07 |
| banco de dados | 6.602 | 3.610 | 0,55 | 19.846,96 | 3,01 |

| Operação | Compilador: n | acessos médios | tempo médio (ms) | Banco: n | acessos médios | tempo médio (ms) |
|---|---:|---:|---:|---:|---:|---:|
| read | 1.719 | 1,00 | 1,483 | 2.405 | 1,00 | 5,492 |
| write | 726 | 1,00 | 0,907 | 1.190 | 1,00 | 5,543 |
| seek | — | — | — | 3.000 | 0,00 | 0,000 |
| open | 600 | 3,00 | 8,205 | 2 | 2,00 | 4,250 |
| close | 600 | 0,20 | 1,047 | 2 | 1,00 | 4,836 |
| create | 175 | 4,00 | 11,950 | 2 | 3,00 | 8,460 |
| unlink | 80 | 4,00 | 13,688 | — | — | — |

**Evidências:** resultados/arquivos.csv (experimento=X3); resultados/arquivos_por_operacao.csv (experimento=X3); graficos/X3_tempo_por_operacao.png

**Análise:**

- **Mesmo número de acessos, tempos diferentes:** as duas cargas fazem exatamente 1 acesso por `read` e por `write`, mas a leitura custa 1,48 ms no compilador e 5,49 ms no banco (3,7 vezes mais), e a escrita 0,91 contra 5,54 ms (6 vezes mais). O custo vem da posição do bloco no disco, não da quantidade de blocos.
- **Compilador:** só o primeiro `read` de cada arquivo paga busca e rotação, porque o `open` anterior leu diretórios e tirou o braço da sequência. Os seguintes leem o bloco vizinho e custam só a transferência (0,04 ms). Como os arquivos são pequenos (2 a 64 KiB), a primeira leitura pesa e a média fica em 1,48 ms.
- **Banco de dados:** cada `seek` aleatório numa tabela de 16.384 blocos (256 cilindros) leva a uma busca curta e à rotação completa: 1 + 0,003 × distância + 4,17 + 0,04, cerca de 5,5 ms por bloco.
- **Por que a média por operação é parecida (3,07 contra 3,01 ms):** o banco tem 3.000 `seek`, que custam 0 acessos e puxam a média para baixo (0,55 acessos por operação). Comparando operação por operação, o acesso direto é muito mais caro.
- **Metadados:** no compilador, o `open` custa 3 leituras (`/`, `/proj`, `/proj/src`) e é, depois de `create` e `unlink`, a operação mais cara, um custo que um cache de diretórios eliminaria. O `close` só grava o pai para os arquivos escritos (os 120 objetos entre 600 fechamentos), daí 0,20 acessos em média.
- **Sem fragmentação:** a alocação contígua não precisou realocar nada (0 realocações, 0 descontinuidades), que é o melhor caso para o acesso sequencial. Em sistemas reais, o ext4 (extents e pré-alocação) e o NTFS tentam manter os arquivos contíguos, e o Linux faz leitura antecipada (readahead) quando detecta acesso sequencial, o que o modelo não simula.

**Veredito:** CONFIRMADA

### X4 — Custo de resolver caminhos conforme a profundidade

**Hipótese:** O número de acessos de um `open` vai crescer linearmente com a profundidade d do caminho (1 leitura por diretório, d + 1 no total, contando a raiz), e o tempo do `open` vai crescer na mesma proporção, cerca de uma busca mais uma rotação (perto de 5 ms) por nível.

**Fundamentação:** Silberschatz, 11.3 (diretórios em árvore: resolver um caminho absoluto percorre um diretório por componente) e 12.3 (implementação de diretórios). Regra do modelo: resolver `/n1/.../nd/f.txt` lê d + 1 diretórios (a raiz e os d níveis), 1 bloco cada; não há cache de diretórios. Pelo modelo de disco, uma leitura que não continua a anterior paga 4,17 ms de rotação; o bloco seguinte, só 0,04 ms.

**Configuração:** para d = 1 a 10, a carga cria a cadeia `/n1/.../nd` e um arquivo de 4 KiB no fim, depois abre, lê e fecha esse arquivo 20 vezes. Alocação contígua. Indicadores: acessos e tempo médio do `open`.

**Resultados:**

| Profundidade d | Acessos por open | Tempo médio do open (ms) | Acessos por operação (carga inteira) |
|---:|---:|---:|---:|
| 1 | 2 | 4,250 | 1,06 |
| 2 | 3 | 4,290 | 1,44 |
| 3 | 4 | 4,330 | 1,83 |
| 4 | 5 | 4,370 | 2,22 |
| 5 | 6 | 4,410 | 2,61 |
| 6 | 7 | 4,450 | 3,00 |
| 7 | 8 | 4,490 | 3,40 |
| 8 | 9 | 4,530 | 3,80 |
| 9 | 10 | 4,570 | 4,20 |
| 10 | 11 | 4,610 | 4,61 |

**Evidências:** resultados/arquivos_por_operacao.csv (experimento=X4, operacao=open); resultados/arquivos.csv (experimento=X4); graficos/X4_open_por_profundidade.png

**Análise:**

- **Acessos:** seguiram exatamente d + 1, como previsto.
- **Tempo:** subiu só 0,04 ms por nível (de 4,25 para 4,61 ms), e não cerca de 5 ms. A causa está na alocação: os diretórios foram criados em sequência num disco vazio, e o alocador contíguo (primeiro encaixe) deu a eles os blocos 1, 2, 3, ..., logo depois da raiz (bloco 0). Resolver o caminho lê os blocos 0, 1, ..., d em ordem crescente. No modelo, só a primeira leitura paga a rotação de 4,17 ms; as outras são o bloco seguinte e custam só a transferência. O tempo é praticamente 4,17 + (d + 1) × 0,04 ms.
- **Num sistema real:** num sistema de arquivos usado há tempo, os diretórios ficam espalhados, e cada nível poderia custar busca mais rotação, perto do que a hipótese previa. Por isso o Linux mantém o dentry cache (cache dos nomes já resolvidos), o ext4 tenta colocar arquivos no mesmo grupo de blocos do diretório pai, e o NTFS guarda diretórios pequenos dentro da própria MFT.
- **Sem cache:** no modelo não há cache de diretórios, e os 20 `open` repetidos do mesmo arquivo leem tudo de novo. Num sistema real, a partir do segundo `open` o caminho seria resolvido na memória, sem acessar o disco.

**Veredito:** PARCIALMENTE CONFIRMADA

### X5 — Tabelas de arquivos abertos com vários processos

**Hipótese:** Como 8 processos abrem 3 páginas cada, sorteadas entre as mesmas 12, a tabela global terá no máximo 12 entradas (uma por arquivo), enquanto a soma das tabelas por processo chegará a 8 × 3 = 24 entradas. O contador de aberturas de uma página passará de 1 quando vários processos a abrirem ao mesmo tempo. Fechar um arquivo que só foi lido não deve gerar escrita.

**Fundamentação:** Silberschatz, 11.1.2 (operações sobre arquivos e as duas tabelas de arquivos abertos: a do sistema, com os dados do arquivo e o contador de aberturas, e a de cada processo, com a posição e o modo de acesso) e 12.2.1 (estruturas mantidas em memória). Regras do modelo: uma entrada global por arquivo, com contador; uma entrada de processo por abertura; a entrada global sai quando o contador zera; o `close` só grava se o FCB está sujo.

**Configuração:** carga `fs_servidor_web`: 12 páginas de 8 a 96 KiB em `/www`; 40 rodadas em que 8 processos abrem 3 páginas sorteadas cada, leem as páginas inteiras em pedaços de 16 KiB e fecham. Indicadores: tamanho máximo da tabela global, da maior tabela de processo, da soma das tabelas de processo, e maior contador de aberturas.

**Resultados:**

| Indicador | Valor |
|---|---:|
| Maior tamanho da tabela global | 12 |
| Maior tabela de um processo | 3 |
| Maior soma das tabelas de processo | 24 |
| Maior contador de aberturas de um arquivo | 6 |
| Operações (960 open, 4.346 read, 960 close, 13 de criação) | 6.279 |
| Acessos por open / tempo médio | 2,00 / 4,273 ms |
| Acessos por read / tempo médio | 3,65 / 1,183 ms |
| Acessos por close | 0,00 |

**Evidências:** resultados/arquivos.csv (experimento=X5); resultados/arquivos_por_operacao.csv (experimento=X5); graficos/X5_tabelas.png

**Análise:**

- **Tabelas:** as 24 aberturas simultâneas apontam para só 12 entradas globais. Os dados do arquivo e o contador são compartilhados, e cada processo guarda só a sua posição e o seu modo. Isso permite que dois processos leiam o mesmo arquivo em posições diferentes sem interferir um no outro (o mesmo comportamento conferido pelo teste `test_tabelas_compartilhadas`).
- **Contador:** chegou a 6, ou seja, seis dos oito processos tinham a mesma página aberta ao mesmo tempo. Um arquivo só sai da tabela global quando o último processo fecha. É esse mesmo contador que permite ao `unlink` de um arquivo aberto adiar a liberação dos blocos até o último `close`.
- **Custos:** um `read` de 16 KiB lê 4 blocos (3,65 em média por causa do último pedaço, menor). Cada processo lê uma página inteira antes de passar à próxima, então só o primeiro `read` de cada página paga a rotação, e o tempo médio fica em 1,18 ms. O `close` custa 0 acessos porque nenhuma página foi modificada.
- **No Linux:** a divisão tem uma camada a mais. A tabela de descritores de cada processo aponta para uma `struct file` (que guarda a posição e o modo, e pode ser compartilhada entre pai e filho depois de um `fork`), e esta aponta para o inode em memória, único por arquivo e com contador de referências. No Windows, cada processo tem sua tabela de handles apontando para objetos de arquivo do kernel. O modelo do livro, usado no simulador, junta as duas primeiras camadas na entrada do processo.

**Veredito:** CONFIRMADA

### X6 — Cache de blocos (M1)

**Hipótese:** A taxa de acerto vai crescer com a capacidade até estabilizar quando a cache comportar todos os blocos reutilizados, e a LRU vai acertar mais que a FIFO, porque mantém os blocos muito usados. Com write-back haverá menos escritas físicas e tempo de resposta menor que com write-through, em troca de perder os blocos sujos numa queda de energia; com write-through nada se perde.

**Fundamentação:** Silberschatz, 13.4.3 (caching) e 12.6.2 (buffer cache e page cache; gravação síncrona × assíncrona), com 12.7 (recuperação depois de falhas: dados ainda na cache se perdem). A LRU explora a localidade temporal, como na substituição de páginas (9.4.4); a FIFO ignora o uso. Regras do modelo: um acerto custa 0,001 ms por bloco; com write-back, os blocos sujos só vão ao disco quando são expulsos ou na sincronização a cada 5.000 ms; as gravações geradas pela cache não entram no tempo de resposta, mas ocupam o disco (`simulador.py`).

**Configuração:** carga `es_reuso` (3.000 pedidos de 1 bloco, 65% leituras, um pedido a cada 7,95 ms, 992 blocos distintos), escalonador FCFS, disco rígido, CPU por interrupção. Sem cache, e com LRU e FIFO de 64 a 2.048 blocos, em write-through e em write-back. Queda de energia simulada em 11.733 ms (metade da carga). Medições extras: acerto máximo possível na carga, blocos gravados em cada sincronização e tempo de resposta das leituras logo depois de uma sincronização.

**Resultados:** tempos em ms. As linhas de 2.048 blocos são idênticas às de 1.024 e foram omitidas.

| Cache | Capacidade | Escrita | Acerto | Resposta média | Resposta p95 | Escritas físicas | Perdidos na queda |
|---|---:|---|---:|---:|---:|---:|---:|
| nenhuma | — | — | — | 3.499,95 | 6.427,45 | 1.045 | 0 |
| LRU | 64 | write-through | 39,64% | 74,66 | 211,54 | 1.045 | 0 |
| LRU | 64 | write-back | 39,64% | 23,36 | 110,36 | 715 | 28 |
| LRU | 128 | write-through | 48,85% | 33,37 | 106,97 | 1.045 | 0 |
| LRU | 128 | write-back | 49,10% | 26,24 | 96,98 | 630 | 51 |
| LRU | 256 | write-through | 57,75% | 22,05 | 75,93 | 1.045 | 0 |
| LRU | 256 | write-back | 57,70% | 47,63 | 393,39 | 543 | 55 |
| LRU | 512 | write-through | 64,19% | 18,17 | 66,52 | 1.045 | 0 |
| LRU | 512 | write-back | 64,25% | 45,41 | 265,38 | 541 | 55 |
| LRU | 1.024 | write-through | 67,06% | 16,89 | 62,59 | 1.045 | 0 |
| LRU | 1.024 | write-back | 67,01% | 38,93 | 117,20 | 541 | 55 |
| FIFO | 64 | write-through | 31,30% | 436,11 | 851,18 | 1.045 | 0 |
| FIFO | 64 | write-back | 33,09% | 46,27 | 223,50 | 810 | 22 |
| FIFO | 128 | write-through | 42,56% | 51,73 | 161,19 | 1.045 | 0 |
| FIFO | 128 | write-back | 43,89% | 29,90 | 151,60 | 706 | 46 |
| FIFO | 256 | write-through | 53,20% | 25,86 | 85,65 | 1.045 | 0 |
| FIFO | 256 | write-back | 53,30% | 46,35 | 354,14 | 607 | 50 |
| FIFO | 512 | write-through | 60,56% | 20,54 | 73,68 | 1.045 | 0 |
| FIFO | 512 | write-back | 60,10% | 47,17 | 391,83 | 567 | 50 |
| FIFO | 1.024 | write-through | 67,06% | 16,89 | 62,59 | 1.045 | 0 |
| FIFO | 1.024 | write-back | 67,01% | 39,73 | 90,31 | 541 | 55 |

Medições extras (LRU): o acerto máximo possível nesta carga é 67,16% (642 das 1.955 leituras são a primeira leitura do bloco). Cada sincronização do write-back grava cerca de 28 blocos com 64 de capacidade, 62 com 128, 110 com 256 e 135 com 512 ou mais. Com 256 blocos em write-back, as leituras que chegam até 600 ms depois de uma sincronização respondem em 379,8 ms em média, contra 38,1 ms no resto do tempo.

**Evidências:** resultados/es.csv (experimento=X6); resultados/analise_extra.txt (seções 3 e 4); graficos/X6_acerto.png; graficos/X6_escrita.png

**Análise:**

- **Sem cache, o disco satura:** cada pedido de 1 bloco em posição aleatória custa cerca de 10 ms, e chega um a cada 7,95 ms. A fila cresce sem parar, e a resposta média é de 3,5 s. A cache tira o disco da saturação porque os acertos (e, no write-back, as escritas) não usam o disco, e a resposta cai para 17 a 75 ms em quase todas as configurações. A exceção é a FIFO de 64 blocos em write-through (436 ms): com só 31% de acertos e todas as escritas indo ao disco, o disco continua perto do limite.
- **Acerto:** cresce com a capacidade e estabiliza em 67,06% a partir de 1.024 blocos, nas duas políticas. Esse é o teto das faltas compulsórias (67,16%): com 1.024 blocos cabem os 992 blocos distintos da carga, nada é expulso, e LRU e FIFO passam a se comportar igual (por isso 2.048 dá o mesmo resultado). Abaixo disso, a LRU acerta de 3,6 a 8,3 pontos a mais (39,6% contra 31,3% com 64 blocos), porque a carga reutiliza blocos recentes, e a FIFO expulsa blocos ainda em uso só por terem entrado antes.
- **Escritas físicas:** com write-through, todas as 1.045 escritas vão ao disco, qualquer que seja a capacidade. Com write-back, escritas repetidas no mesmo bloco se acumulam na cache, e o disco recebe só de 541 a 810 escritas, menos quanto maior a cache, que segura o bloco sujo por mais tempo.
- **Queda de energia:** o write-through não perde nada. O write-back perde de 22 a 55 blocos, todos os que foram modificados desde a última sincronização (em 10.000 ms) e ainda estavam só na memória. A perda cresce com a capacidade, porque caches pequenas expulsam (e gravam) os sujos mais cedo.
- **O que contrariou a hipótese:** o write-back só teve resposta melhor com caches pequenas (64 e 128 blocos). Com 256 blocos ou mais, ficou pior que o write-through (47,6 contra 22,1 ms na LRU de 256, com p95 de 393 ms). A medição extra mostra a causa: a cada 5.000 ms, a sincronização joga de uma vez de 100 a 143 blocos sujos na fila FCFS, cerca de 1,4 s de trabalho de disco, e as leituras que chegam logo depois esperam atrás dessa rajada (379,8 ms contra 38,1 ms). Com caches pequenas, os sujos saem aos poucos, nas expulsões, e cada sincronização encontra poucos blocos. No write-through, cada escrita espera o disco, mas a carga de escrita fica espalhada no tempo.
- **Nos sistemas reais:** o Linux usa write-back no page cache, mas evita essa rajada. As threads de writeback acordam a cada `dirty_writeback_centisecs` (5 s) e gravam só os blocos sujos há mais de `dirty_expire_centisecs` (30 s); os limites `dirty_background_ratio` e `dirty_ratio` controlam quanto pode ficar sujo. Os escalonadores mq-deadline e BFQ dão prioridade às leituras, que são síncronas, sobre as escritas, justamente para que uma rajada de gravações não atrase as leituras. O Windows grava aos poucos com o lazy writer do gerenciador de cache. A perda na queda é o motivo de existirem `fsync` e os journals do ext4 e do NTFS.

**Veredito:** PARCIALMENTE CONFIRMADA

## 4. Relação com sistemas reais

[Para cada tema do escopo, relacionem o que o simulador mostrou com o que Windows, Linux e
macOS fazem de fato. Exemplos: escalonadores de E/S do Linux (mq-deadline, BFQ, none); cache
de páginas e gravação periódica; cache de diretórios (dentry cache); FAT/exFAT nos pendrives;
estruturas do ext4, do NTFS e do APFS; travas mandatórias do Windows × consultivas do Linux.]

## 5. Limitações do simulador

[O que o modelo simplifica e como isso pode ter afetado as conclusões.]

## 6. Conclusões

[3 a 6 conclusões objetivas.]

## 7. Referências

- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Operating System Concepts*. 9. ed. Wiley, 2013.
- [Outras fontes consultadas, com link]

## 8. Declaração de autoria e uso de IA

**Quem fez o quê:** [divisão do trabalho entre os integrantes]

**Uso de ferramentas de IA:**

| Ferramenta | Finalidade | Onde foi usada (arquivos ou seções) |
|---|---|---|
| [ex.: nenhuma] | [ ] | [ ] |
