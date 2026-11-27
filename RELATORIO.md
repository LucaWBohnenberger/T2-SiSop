# Relatório — SimES: simulador de E/S e de sistema de arquivos

**Integrantes:** Luca Wolffenbuttel Bohnenberger, Louise Zanol Northfleet

**Repositório:** https://github.com/LucaWBohnenberger/T2-SiSop

## 0. Resumo

O grupo implementou o núcleo do SimES e o módulo M1. O núcleo inclui os escalonadores SSTF e SCAN e os custos de CPU por polling e por interrupção (N2), além das operações do sistema de arquivos e das tabelas de arquivos abertos (N3). O M1 é uma cache de blocos com substituição LRU e FIFO e escrita write-through e write-back. Os testes do escopo passam, e os experimentos X1 a X6 foram executados e analisados. Os três resultados mais importantes:

1. **A ordem de atendimento pesa mais que a distância.** Na carga sequencial, o FCFS intercala dois fluxos sequenciais, satura o disco e leva a resposta média a 10,2 s; SSTF e SCAN recuperam a sequência e reduzem a média a 17 e 23 ms. Em compensação, o SSTF teve a maior espera máxima na carga concentrada (inanição).
2. **Polling só compensa quando o dispositivo é mais rápido que o tratamento das interrupções.** No disco rígido, o polling ocupa de 86% a 100% da CPU, contra cerca de 1% com interrupção; no dispositivo rápido, gasta metade do que a interrupção gasta.
3. **O write-back reduz as escritas físicas em até 48% (de 1.045 para 541), mas tem dois custos.** Perde até 55 blocos numa queda de energia e, com caches grandes, piora a resposta, porque cada sincronização despeja mais de 100 blocos de uma vez na fila do disco.

## 1. Escopo realizado

| Parte | Situação | Observação |
|---|---|---|
| N1 · Dispositivo (fornecido) | usado | — |
| N2 · Subsistema de E/S (SSTF, SCAN, polling, interrupção) | completo | SSTF e SCAN em `escalonadores.py`; polling e interrupção em `cpu.py`. O DMA é do M3, fora do escopo |
| N3 · Sistema de arquivos | completo | `resolver`, `mkdir`, `create`, `open`, `read`, `write`, `seek`, `close` e `unlink`. Links (M4) e proteção (M5) fora do escopo |
| N4 · Experimentos X1–X5 e relatório | completo | X1 a X5 executados; medições complementares em `analise_extra.py` |
| M1 · Cache de blocos | completo | LRU e FIFO, write-through e write-back, sincronização periódica e perda na queda de energia; experimento X6 |
| Integração (grupos de 4) | não se aplica | O grupo tem 2 integrantes |
| Bônus flash | não feito | — |

Resultado dos testes automáticos (`python3 executar.py testes`): `Ran 26 tests in 0.003s — OK (skipped=8)`. Passam os 18 testes do escopo: os fornecidos, os do núcleo e os 2 do M1. Os 8 pulados são dos módulos M2 a M6, que o grupo não escolheu.

## 2. Implementação

### N2 — Subsistema de E/S

**Onde:** `simes/es/escalonadores.py`, em `SSTF.escolher`, `SCAN.escolher` e na função auxiliar `_mais_proxima_a_frente`; `simes/es/cpu.py`, nos ramos `polling` e `interrupcao` de `custo_cpu`.

**Decisões:**

- **SSTF:** `min` sobre os índices da fila, usando como chave a distância absoluta até a cabeça. Como `min` devolve o primeiro mínimo e a fila está em ordem de chegada, o empate fica com a requisição mais antiga, como pedem as regras comuns. A direção devolvida é a do movimento feito (+1 se o alvo está acima, −1 se abaixo) e não muda se o alvo está no mesmo cilindro.
- **SCAN, escolha:** `_mais_proxima_a_frente` calcula `(cilindro − cabeça) × direção` para cada requisição. Valores ≥ 0 estão à frente (o mesmo cilindro conta como à frente em qualquer direção), e vence o menor, com comparação estrita para que o empate fique com o mais antigo.
- **SCAN, inversão:** se nada está à frente, o braço vai até a borda do disco (0 ou `max_cilindro`). A borda é devolvida em `passar_por`, para que o deslocamento até ela seja contado; depois a direção inverte e a busca recomeça a partir da borda. É o SCAN do livro, não o LOOK.
- **Conferência com o livro:** no exemplo da seção 10.4 (fila 98, 183, 37, 122, 14, 124, 65, 67, cabeça em 53, descendo), o SCAN atende 37 e 14, vai até o cilindro 0 e sobe até 183, num total de 236 cilindros; o SSTF também dá 236 com a ordem 65, 67, 37, 14, 98, 122, 124, 183. Os dois casos são conferidos por `test_scan_descendo_livro` e `test_sstf_livro`.
- **Polling:** devolve a duração inteira do atendimento, porque a CPU testa o registrador de estado do começo ao fim e a cópia já acontece dentro desse tempo.
- **Interrupção:** devolve `n_blocos × (CUSTO_INTERRUPCAO_MS + CUSTO_COPIA_MS_POR_BLOCO)`, uma interrupção e uma cópia por bloco, qualquer que seja o dispositivo. As constantes são lidas de `parametros.py`, sem números fixos no código.

**Dificuldades:**

- **Seguir as regras comuns à risca.** Os números precisam bater com os do livro e com os dos outros grupos. Por isso o "à frente" usa `>= 0`, e não `> 0` (o mesmo cilindro conta), e o desempate usa comparação estrita, para manter o primeiro da fila.
- **A ida do SCAN até a borda.** Essa ida não é uma requisição e precisa ir em `passar_por`. Sem ela, o braço inverteria no último pedido e o exemplo do livro daria 208 cilindros (o resultado do LOOK) em vez de 236.
- **Não contar a cópia duas vezes no polling.** No polling, a cópia dos dados está dentro do tempo de atendimento e não deve ser somada de novo.

### N3 — Sistema de arquivos

**Onde:** `simes/arquivos/sistema.py`, nas operações `resolver`, `mkdir`, `create`, `open`, `read`, `write`, `seek`, `close` e `unlink`. O grupo também escreveu três auxiliares:

- `_descer`: lê um diretório e procura um nome nele;
- `_pai_e_nome`: percorre o caminho até o pai, inclusive;
- `_registrar`: cria o FCB, aloca os blocos e põe a entrada no pai.

**Decisões:**

- **Resolução de caminhos:** `resolver` desce componente a componente com `_descer`, que lê o bloco do diretório atual (1 acesso), confere que ele é um diretório (senão, ENOTDIR) e procura o nome (senão, ENOENT); `resolver("/")` não lê nada. As operações que mexem numa entrada (`mkdir`, `create` e `unlink`) usam `_pai_e_nome`, que faz o mesmo percurso e lê também o pai, para que o custo seja igual ao de `resolver`. Por exemplo, `create("/a/b/f")` lê `/`, `/a` e `/a/b`.
- **Criação:** `_registrar` recusa nomes repetidos (EEXIST). Se o alocador não tem espaço, apaga o FCB recém-criado antes de repassar o erro, para não deixar um FCB órfão. `mkdir` grava o novo diretório e o pai (2 escritas); `create` aloca ⌈tamanho / 4096⌉ blocos e grava só o pai, já que o conteúdo não é gravado.
- **Tabelas de arquivos abertos:** `open` valida o modo (`r`, `w`, `rw` ou `a`; outro valor dá EINVAL), recusa diretórios (EISDIR), chama o gancho `_verificar_permissao` e recusa um handle já usado pelo mesmo processo. A tabela global tem uma `EntradaGlobal` por arquivo, com o contador de aberturas; a tabela do processo tem uma `EntradaProcesso` por abertura, com a posição e o modo. Assim, dois processos leem o mesmo arquivo em posições independentes.
- **Leitura:** `read` limita o intervalo ao tamanho do arquivo e lê só os blocos que contêm os bytes pedidos. Ler a partir do fim devolve 0 sem acessar o disco.
- **Escrita:** `write` aceita os modos `w`, `rw` e `a`. No modo `a`, a posição vai para o fim antes de cada escrita, mesmo depois de um `seek`, como o `O_APPEND` do POSIX. Se a escrita passa do último bloco, o arquivo é estendido pelo alocador; uma eventual realocação é contada por `_aplicar`. Depois da escrita, a posição avança, o tamanho cresce se for o caso e o FCB fica sujo. `seek` só muda a posição.
- **Fechamento:** `close` grava o diretório pai só se o FCB está sujo (o pai guarda o tamanho e a data). Também solta a trava, se ela pertence ao processo, e decrementa o contador; quando o contador chega a 0, remove a entrada global.
- **Remoção com o arquivo aberto:** `unlink` remove o nome, decrementa os links e grava o pai. Se o arquivo ficou sem links e ninguém o tem aberto, os blocos são liberados na hora; se ainda está aberto, a liberação fica para o último `close`, como no Unix.

**Dificuldades:**

- **Fazer o custo bater com as regras em todos os casos.** O caso mais delicado foi ler também o pai em `_pai_e_nome`. Outro foi o `close`: ele só pode gravar quando o arquivo foi modificado, e no X5 os 960 `close` de páginas só lidas custaram 0 acessos.
- **Liberar um arquivo apagado enquanto está aberto.** A liberação ficou dividida em dois pontos: o `unlink`, quando ninguém tem o arquivo aberto, e o `close`, quando o último processo fecha. Os dois consultam a tabela global para saber se o arquivo ainda está aberto. O teste `test_unlink_com_arquivo_aberto` cobre esse caso.
- **Não deixar o sistema inconsistente quando uma operação falha no meio.** Exemplo: o FCB criado antes de o alocador recusar o espaço.

### M1 — Cache de blocos

**Onde:** `simes/es/cache.py`, com a classe base `Cache` (`ler`, `inserir`, `escrever`, `sincronizar`, `sujos` e os auxiliares `_tocar` e `_abrir_espaco`), as subclasses `CacheLRU` e `CacheFIFO` e a fábrica `criar_cache`.

**Decisões:**

- **Uma estrutura para as duas políticas:** um `OrderedDict` que associa cada bloco a um indicador de sujo, e em que o primeiro item é sempre a próxima vítima. LRU e FIFO diferem num único atributo, `atualiza_recencia`. Na LRU, todo acesso (leitura com acerto ou escrita) leva o bloco para o fim com `move_to_end`; na FIFO, a ordem é só a de entrada. Como as duas compartilham o mesmo código de expulsão e de escrita, a comparação do X6 mede só a política de substituição. Todas as operações são O(1), exceto `sincronizar`, que percorre a cache.
- **Expulsão:** `_abrir_espaco` retira vítimas do início até sobrar lugar e devolve as que estavam sujas, que o simulador grava no disco.
- **Write-through:** o bloco escrito entra (ou continua) limpo na cache e é devolvido para ser gravado na hora.
- **Write-back:** o bloco escrito é marcado como sujo, e a escrita devolve só os sujos expulsos. Um contador `n_sujos` responde a `sujos()` sem percorrer a cache; o simulador usa esse valor para medir a perda na queda de energia. `sincronizar` devolve todos os sujos, marca-os como limpos e zera o contador.
- **Casos de borda:**
  - se `inserir` recebe um bloco que já está na cache (duas faltas no mesmo bloco antes de a primeira terminar), só atualiza a recência e não expulsa ninguém;
  - escrever de novo num bloco já sujo não o conta duas vezes;
  - capacidade menor que 1 ou política de escrita desconhecida dá `ValueError`.

**Dificuldades:**

- **Manter o contador de sujos certo em todos os caminhos.** São eles: escrita repetida, expulsão de um bloco sujo e sincronização. Um erro ali mudaria a perda medida na queda sem que nenhum outro número denunciasse o problema; o teste `test_politicas_de_escrita` confere o contador nos casos básicos.
- **Entender por que o write-back ficou mais lento com caches grandes.** No X6, isso parecia um erro de implementação. Foi preciso medir o tamanho de cada sincronização (`analise_extra.py`) para confirmar que é efeito do modelo: a rajada de gravações entra na mesma fila FCFS que as leituras.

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

**Escalonamento do disco (X1).**

- **No Linux:** a camada de blocos multifila (blk-mq) oferece os escalonadores `none`, `mq-deadline`, `bfq` e `kyber`, escolhidos para cada dispositivo em `/sys/block/<disco>/queue/scheduler`. Nenhum é SSTF ou SCAN puro.
- **mq-deadline:** mantém as requisições ordenadas por setor e as atende em lotes no sentido crescente, de forma parecida com o C-LOOK. Além disso, dá a cada requisição um prazo (por padrão, 500 ms para leitura e 5 s para escrita) e atende primeiro a que venceu. É a resposta direta à inanição que o SSTF mostrou na carga concentrada, onde teve a pior espera máxima (130,5 ms).
- **BFQ:** divide o tempo do disco entre processos e, quando um processo lê em sequência, espera um instante pelo próximo pedido dele em vez de saltar para outro. É o que resolve a carga sequencial do X1, em que o FCFS alterna entre dois processos a cada pedido e destrói a sequência de ambos.
- **SSDs NVMe:** o padrão costuma ser `none`, porque não há braço para mover e o próprio dispositivo atende várias filas em paralelo.
- **Reordenação no próprio disco:** os discos SATA reordenam internamente até 32 comandos (NCQ), conhecendo a posição angular do prato, que o sistema operacional não conhece.
- **Windows e macOS:** não deixam escolher o escalonador. O Windows trabalha com prioridades de E/S e deixa a reordenação fina para o driver e o disco.

**Polling, interrupção e DMA (X2).**

- **Discos SATA:** discos rígidos e SSDs SATA usam interrupção com DMA. A controladora copia todos os blocos e gera uma interrupção por pedido, e não uma por bloco, como no modo do núcleo (seção 13.2.3; o DMA é o módulo M3, fora do escopo).
- **Quando a interrupção pesa:** com dispositivos de poucos microssegundos de latência, o custo da interrupção e da troca de contexto fica comparável ao da própria E/S. É o mesmo cruzamento que o X2 mostrou: 0,064 ms de serviço contra 0,136 ms de interrupções.
- **Polling no Linux:** por isso o Linux permite polling no NVMe. O io_uring com `IORING_SETUP_IOPOLL` consulta a fila de conclusões em vez de esperar a interrupção.
- **Rede:** o NAPI do Linux alterna entre os dois modos. Com pouco tráfego usa interrupções; sob carga, desliga as interrupções da placa e passa a consultá-la.
- **Agrupamento:** as controladoras modernas também juntam várias conclusões numa só interrupção (*interrupt coalescing*), o que reduz o custo por pedido.

**Acesso sequencial e direto (X3).**

- **Leitura antecipada:** o Linux detecta leitura sequencial e faz *readahead*, trazendo para o page cache os blocos seguintes antes de serem pedidos. O programa pode ajudar com `posix_fadvise` (`POSIX_FADV_SEQUENTIAL` ou `POSIX_FADV_RANDOM`).
- **Bancos de dados:** no acesso direto, o readahead não ajuda, e os bancos costumam manter o próprio cache de páginas. O InnoDB do MySQL, por exemplo, pode abrir os arquivos com `O_DIRECT` e cuidar sozinho do seu buffer pool.
- **Contiguidade:** o ext4 (com extents e alocação atrasada), o NTFS e o APFS tentam manter os arquivos contíguos, que é o melhor caso, simulado no X3.

**Diretórios e resolução de caminhos (X4).**

- **dentry cache:** o Linux resolve caminhos componente a componente, como o simulador, mas antes consulta o dentry cache, uma tabela em memória dos nomes já resolvidos (inclusive dos que não existem, as entradas negativas). Num sistema em uso, quase todo `open` é resolvido sem ler diretórios do disco, e o custo de d + 1 leituras do X4 só aparece no primeiro acesso.
- **Diretórios grandes:** não são listas lineares. O ext4 usa índices em árvore (htree), e o NTFS e o APFS usam árvores B.
- **Pendrives:** o FAT e o exFAT, usados em pendrives e cartões de memória, guardam os diretórios como listas e não têm journaling.

**Tabelas de arquivos abertos e remoção (X5).**

- **No Linux:** as duas tabelas do X5 existem com uma camada a mais. O descritor do processo aponta para uma `struct file`, que guarda posição e modo e pode ser compartilhada depois de `fork` ou `dup`; a `struct file` aponta para o inode, único por arquivo e com contador de referências.
- **Limites:** há limites nos dois níveis. `RLIMIT_NOFILE` (`ulimit -n`) limita a tabela de cada processo, e `/proc/sys/fs/file-max` limita o total do sistema.
- **unlink com o arquivo aberto:** o simulador segue o comportamento do Unix. O nome some na hora e os blocos só são liberados no último `close`, um recurso comum para arquivos temporários.
- **No Windows:** por padrão, um arquivo aberto não pode ser apagado, a menos que quem o abriu tenha permitido com `FILE_SHARE_DELETE`.

**Cache de blocos e gravação periódica (X6).**

- **Cache unificado:** Linux, Windows e macOS usam write-back num cache unificado de páginas.
- **Substituição:** no Linux, a substituição não é uma LRU exata, que exigiria atualizar uma lista a cada acesso à memória. O kernel aproxima a LRU com listas de páginas ativas e inativas e, nas versões recentes, com a Multi-Gen LRU, que agrupa as páginas em gerações. A ideia é a mesma que fez a LRU vencer a FIFO no X6: não expulsar o que está sendo reutilizado.
- **Gravação espalhada no tempo:** é o oposto do que o simulador faz.
  - As threads de writeback acordam a cada 5 s (`dirty_writeback_centisecs`).
  - Elas gravam só o que está sujo há mais de 30 s (`dirty_expire_centisecs`).
  - Gravam mais cedo, ou freiam quem escreve, quando os sujos passam de `dirty_background_ratio` ou de `dirty_ratio`.
  - O Windows faz o mesmo com o *lazy writer* do gerenciador de cache.
  - Os escalonadores mq-deadline e BFQ ainda dão prioridade às leituras, que são síncronas, para que uma rajada de gravações não as atrase, exatamente o efeito que piorou o write-back no X6.
- **Pendrives:** o Windows usa por padrão a política "Remoção rápida", que desliga o cache de escrita do dispositivo e se aproxima do write-through. Troca desempenho por não perder dados quando o pendrive é retirado.
- **Queda de energia:** contra a perda, os sistemas oferecem `fsync` (o programa força a gravação) e journaling (ext4, NTFS) ou cópia na escrita (APFS). Esses mecanismos mantêm o sistema de arquivos consistente depois da queda, mas não recuperam dados que ainda estavam só na memória, que são os blocos perdidos no X6.

## 5. Limitações do simulador

- **Rotação fixa:** todo acesso que não continua o anterior paga 4,17 ms, meia volta, porque o modelo não sabe a posição angular do prato. Num disco real, essa latência varia de 0 a 8,3 ms, e um escalonador que a conhecesse (como o NCQ do próprio disco) teria ganhos que o simulador não mostra. A média fica correta, mas a variação some, o que deixa as respostas p95 e as esperas máximas menos dispersas que na realidade.
- **Busca linear:** 1 ms + 0,003 ms por cilindro. Nos discos reais, buscas curtas custam proporcionalmente mais (o braço acelera e desacelera), o que reduziria a vantagem do SSTF na carga concentrada.
- **Disco sem inteligência própria:** não há cache interna, leitura antecipada nem NCQ. Num disco real, o caso do FCFS na carga sequencial (resposta de 10 s) seria bem mais brando, porque o próprio disco reordenaria os pedidos e anteciparia as leituras sequenciais.
- **Uma fila FCFS para tudo:** no X6, as gravações da sincronização entram na mesma fila que as leituras e com a mesma prioridade. Sistemas reais separam as leituras síncronas das gravações assíncronas, então a piora do write-back com caches grandes está exagerada. A conclusão de que gravar tudo de uma vez prejudica as leituras continua válida.
- **CPU separada do dispositivo:** no X2, o custo de CPU não atrasa o dispositivo nem disputa a CPU com outros processos, por isso o tempo de resposta é idêntico nos dois modos. Não há custo de troca de contexto, de cache da CPU nem de agrupamento de interrupções.
- **Sistema de arquivos simplificado:**
  - Não há cache de diretórios nem de inodes, e todo `open` relê o caminho.
  - Os diretórios do X4 ficaram contíguos porque foram criados em sequência num disco vazio, que é o melhor caso possível.
  - Não há journaling, os metadados ficam no bloco do diretório pai e só são gravados no `close`, e não há fragmentação acumulada ao longo do tempo.
  - Por isso os tempos do X3 e do X4 são os de um sistema recém-formatado.
- **Cargas sintéticas e determinísticas:** cada configuração roda uma vez sobre uma carga fixa, então não há variância nem intervalos de confiança. Pequenas diferenças, como 3,07 contra 3,01 ms por operação no X3, não devem ser tomadas como significativas.
- **Queda num único instante:** a queda do X6 acontece num único momento (11.733 ms), 1.733 ms depois de uma sincronização. Se acontecesse logo antes da sincronização seguinte, a perda do write-back seria maior; o valor medido é um ponto, não o pior caso.
- **Cache sem leitura antecipada:** a cache conta blocos de 4 KiB, sem leitura antecipada, sem limite de blocos sujos e sem separar metadados de dados.

## 6. Conclusões

1. **Nenhum escalonador vence em todos os critérios, e o ganho depende do tamanho da fila.** Com fila curta (carga aleatória), SSTF e SCAN pouco mudam; com fila longa (rajadas) ou saturada (sequencial), reduzem a resposta pela metade ou muito mais. O SSTF minimiza a média, mas arrisca inanição; o SCAN limita a espera, mas paga a ida às bordas, o que justifica o LOOK e o mq-deadline.
2. **A escolha entre polling e interrupção depende só de uma comparação.** Ela compara o tempo de serviço do dispositivo com o custo de tratar as interrupções. No disco rígido (cerca de 10 ms contra 0,136 ms), a interrupção gasta de 77 a 119 vezes menos CPU. No dispositivo rápido (0,064 ms contra 0,136 ms), o polling gasta metade.
3. **No disco, o que custa é a posição do bloco, não o número de acessos.** O compilador e o banco de dados fazem 1 acesso por leitura, mas a leitura direta custa 3,7 vezes mais. No X4, dez níveis de diretório quase não pesaram (0,04 ms por nível) porque os diretórios eram contíguos.
4. **Separar a tabela global da tabela de cada processo é o que permite compartilhar arquivos.** No X5, 24 aberturas simultâneas ocuparam só 12 entradas globais, e cada processo manteve sua posição. O contador de aberturas é também o que permite adiar a liberação de um arquivo removido enquanto está aberto.
5. **Na cache, o tamanho importa mais que a política.** A LRU acerta de 3,6 a 8,3 pontos a mais que a FIFO enquanto a cache é menor que o conjunto de blocos usados. A partir de 1.024 blocos, as duas chegam ao teto de 67%, dado pelas faltas compulsórias.
6. **O write-back troca durabilidade por menos escritas e só melhora a resposta se a gravação for espalhada no tempo.** Ele cortou até 48% das escritas físicas, mas perdeu até 55 blocos na queda. Com caches grandes, a gravação concentrada a cada 5 s anulou o ganho de resposta, que é o motivo de os sistemas reais gravarem aos poucos e darem prioridade às leituras.

## 7. Referências

- SILBERSCHATZ, A.; GALVIN, P. B.; GAGNE, G. *Operating System Concepts*. 9. ed. Wiley, 2013.
- THE LINUX KERNEL DOCUMENTATION. *Multi-Queue Block IO Queueing Mechanism (blk-mq)*. Disponível em: <https://docs.kernel.org/block/blk-mq.html>. Acesso em: 26 nov. 2026. (camada de blocos e onde entram os escalonadores de E/S; X1)
- THE LINUX KERNEL DOCUMENTATION. *Deadline IO scheduler tunables*. Disponível em: <https://docs.kernel.org/block/deadline-iosched.html>. Acesso em: 26 nov. 2026. (prazos por requisição contra a inanição vista no SSTF; X1)
- THE LINUX KERNEL DOCUMENTATION. *BFQ (Budget Fair Queueing)*. Disponível em: <https://docs.kernel.org/block/bfq-iosched.html>. Acesso em: 26 nov. 2026. (divisão justa do disco entre processos; X1)
- KERRISK, M. *io_uring_setup(2) — Linux manual page*. Disponível em: <https://man7.org/linux/man-pages/man2/io_uring_setup.2.html>. Acesso em: 26 nov. 2026. (modo IORING_SETUP_IOPOLL: polling para dispositivos rápidos; X2)
- AXBOE, J. *Efficient IO with io_uring*. 2019. Disponível em: <https://kernel.dk/io_uring.pdf>. Acesso em: 26 nov. 2026. (motivação do polling em NVMe; X2)
- THE LINUX KERNEL DOCUMENTATION. *Pathname lookup*. Disponível em: <https://docs.kernel.org/filesystems/path-lookup.html>. Acesso em: 26 nov. 2026. (resolução de caminhos componente a componente e dcache; X4)
- THE LINUX KERNEL DOCUMENTATION. *Overview of the Linux Virtual File System*. Disponível em: <https://docs.kernel.org/filesystems/vfs.html>. Acesso em: 26 nov. 2026. (inode, dentry e struct file; X4 e X5)
- THE LINUX KERNEL DOCUMENTATION. *File management in the Linux kernel*. Disponível em: <https://docs.kernel.org/filesystems/files.html>. Acesso em: 26 nov. 2026. (tabela de descritores por processo, fdtable; X5)
- THE LINUX KERNEL DOCUMENTATION. *Concepts overview* (memory management). Disponível em: <https://docs.kernel.org/admin-guide/mm/concepts.html>. Acesso em: 26 nov. 2026. (page cache; X6)
- THE LINUX KERNEL DOCUMENTATION. *Multi-Gen LRU*. Disponível em: <https://docs.kernel.org/mm/multigen_lru.html>. Acesso em: 26 nov. 2026. (como o Linux aproxima a LRU na prática; X6)
- THE LINUX KERNEL DOCUMENTATION. *Documentation for /proc/sys/vm/*. Disponível em: <https://docs.kernel.org/admin-guide/sysctl/vm.html>. Acesso em: 26 nov. 2026. (dirty_writeback_centisecs e dirty_expire_centisecs: gravação periódica do write-back; X6)

## 8. Declaração de autoria e uso de IA

**Quem fez o quê:** 
Luca Wolffenbuttel Bohnenberger:
- Implementou o N2 (escalonadores SSTF/SCAN e custos de CPU), o M1 (cache LRU/FIFO e políticas de escrita), executou e organizou os experimentos X1–X6, os gráficos e as medições extras; também consolidou o resumo, o escopo, a descrição da implementação, a relação com sistemas reais, as limitações, as conclusões e as referências. 

Louise Zanol Northfleet:
- Implementou o N3 (operações do sistema de arquivos e tabelas de arquivos abertos) e preparou as hipóteses, os resultados e as análises dos experimentos X1–X6.

**Uso de ferramentas de IA:**

| Ferramenta | Finalidade | Onde foi usada (arquivos ou seções) |
|---|---|---|
| Claude | Correção de bugs e de sintaxe | `simes/es/cpu.py`, `simes/es/escalonadores.py`, `simes/arquivos/sistema.py`, `simes/es/cache.py` |
| Claude | Ajuda na escrita do relatório | `RELATORIO.md` (experimentos X1–X6) |
| Codex | Conferência do escopo, do relatório e da entrega | `RELATORIO.md`, `grupo.json`, `resultados/experimentos.csv`, `ferramentas/validar_entrega.py` |
| Claude | Pesquisa e aprofundamento dos topicos do trabalho | `RELATORIO.md` |