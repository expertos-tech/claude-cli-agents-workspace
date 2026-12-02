# Bloqueio duro: uma rede Docker nunca toma um endereço da rede da máquina

Status: request: maintainers/requests/docker-network-guard.md (2026-11-30). Criticality: high.

## Contexto

### O incidente (2026-11-20 e 21, numa instalação de teste)

Uma sessão de `/request` subiu a cópia de uma tarefa com `aiwp-cmds.sh up`. O app era uma página estática com nginx. A
cópia criou duas redes bridge: `<grupo>_default`, interna e com gateway isolado, e `<grupo>_edge`, a única que chega
ao host.

A linha do tempo abaixo foi reconstruída pelo journal do sistema e pela transcrição da sessão:

| Quando (-03) | O que aconteceu |
| --- | --- |
| 20/11 17:39 | O notebook troca de Wi-Fi e passa a ter um endereço `10.x`. A rede de casa (`192.168.0.0/24`) sai da tabela de rotas. |
| 20/11 19:26:57 | `up` cria `<grupo>_edge`. As faixas `172.17` a `172.31` do pool padrão do Docker já estavam ocupadas por redes de outros projetos, então o Docker passa para o pool seguinte, `192.168.0.0/16` em blocos `/20`, e entrega `192.168.0.0/20`: a bridge recebe `192.168.0.1`. Como `192.168.0.0/24` não era rota do host naquele momento, nada colidiu. |
| 20/11 19:34 | A onda fecha e a cópia fica no ar para a pessoa testar, sem prazo. |
| 21/11 16:33 | O notebook volta da hibernação já na rede de casa. O roteador e o DNS dessa rede são `192.168.0.1`, que agora é um endereço local da bridge: os pacotes ao DNS são entregues à própria máquina. O systemd-resolved e o dockerd registram falhas de DNS em sequência. Sem rede, o Claude Code também para (`EAI_AGAIN`). |
| 21/11 16:47 | Reboot. O Docker restaura a rede da cópia e a bridge volta com `192.168.0.1`. |
| 21/11 17:04 a 17:08 | A pessoa remove a rede e grava `default-address-pools` (`10.200.0.0/16`, blocos `/24`) em `/etc/docker/daemon.json`. A rede volta. |

No mesmo dia, entre 17:39 e 18:54, outras bridges receberam `192.168.0.1` por cerca de um segundo cada, em execuções
de validação e de instalações de teste. O mecanismo é o mesmo: por serem curtas, não deixaram estrago.

### O que deu errado

- **O produto delega a faixa ao pool padrão do Docker.** `agent-copy.py` remove de propósito o `ipam.config` do
  projeto (a pilha final usa a mesma faixa) e deixa o Docker escolher. Sem `default-address-pools`, o Docker usa
  `192.168.0.0/16` assim que as faixas `172.x` acabam, e essa é a faixa mais comum de rede doméstica.
- **A checagem do Docker só vale no momento em que a rede é criada.** Pelo comportamento observado, o Docker 28.4
  pula um bloco que colide com uma rota do host (no dia 18/11, na rede de casa, ele pulou `192.168.0.0/20`). Num
  notebook que muda de rede, isso não basta: a rede criada em outro Wi-Fi continua de pé quando a máquina volta para
  casa. A proposta registrada pela própria sessão ("`up` confere as rotas antes de criar") teria passado neste caso.
- **A cópia viveu sem prazo.** Ela continuou de pé por 21 horas, atravessando uma troca de rede, uma hibernação e um
  reboot. Uma rede Docker persiste até alguém removê-la, e o board da onda mandou a pessoa testar a cópia sem dizer
  até quando nem como derrubá-la.
- **A sessão não mexeu na configuração do Docker**, e ela tinha razão quanto a isso. O erro estava no fluxo do
  produto, não num comando fora da regra. O diagnóstico que ela fez ficou incompleto: não percebeu que a rede de casa
  não existia no momento da criação e deu como "não confirmado" algo que o journal confirma.

### O que já protege hoje

- `guard-bash` só deixa o agente usar Docker no próprio grupo, sem `up` nem `build`. A cópia só sobe por
  `aiwp-cmds.sh up`.
- As redes internas da cópia têm `gateway_mode_ipv4: isolated` e não ganham endereço no host. Só a `_edge` ganha.
- Nada verifica a faixa de endereços de nenhuma rede, nem o pool do daemon. A lista de regras duras
  (`workspace/rules/security.md`) não fala da rede da máquina.

## Instruções

### O bloqueio duro (nova linha em "Hard rules" do produto)

- Proposta de regra: **criar uma rede Docker que possa tomar um endereço de uma rede da máquina** (o daemon sem pool
  configurado, um pool dentro de `192.168.0.0/16`, ou uma faixa que colida com uma rota, um endereço, o gateway ou o
  DNS do host) **ou mudar a configuração de rede da máquina** (o daemon do Docker, interfaces, rotas, firewall, DNS).
  Motivo: sem rede, nem a sessão nem a pessoa conseguem trabalhar, e a pessoa pode nem saber de onde veio a falha.
- O bloqueio recai sobre a condição, não sobre a ação. Com o daemon configurado num pool seguro, `up`, a validação e
  as ferramentas seguem como hoje. Isso respeita a regra do produto de que um validador nunca recusa o que a pessoa
  pediu: o que se recusa é o estado perigoso, e a correção dele cabe à pessoa.
- Esta é uma mudança em `workspace/rules/security.md` e em hooks do núcleo, então precisa da decisão do dono
  registrada neste plano (`.claude/rules/product.md`).

### Uma verificação só, em todo caminho que cria rede

- Uma função compartilhada (`workspace/scripts/lib/`) que, antes de criar qualquer rede:
  1. lê `docker info --format '{{json .DefaultAddressPools}}'` e recusa quando a lista vem vazia (vale o padrão do
     Docker, que inclui `192.168.0.0/16`) ou quando algum pool cai dentro de `192.168.0.0/16`;
  2. recusa quando algum pool colide com uma rota ou um endereço atual do host;
  3. ao recusar, imprime o trecho de `daemon.json` e os comandos que a pessoa roda no terminal: editar com `sudo` e
     reiniciar o Docker. O agente nunca os roda.
- Depois de criar (a verificação posterior): toda rede do grupo cuja faixa contenha o gateway ou o DNS do host, ou
  colida com outra rota, derruba o grupo na hora, e a execução é recusada.
- Caminhos que criam rede hoje: `aiwp-cmds.sh up` (`agent-copy.py`), `validate.sh` e o gate (`docker compose run` de
  `docker/compose.yaml`), `sonar.sh`, `run-tools`, `/docker-deploy`. Os caminhos da manutenção também entram:
  `/caw-test-install` e `tests/`.
- `guard-bash`: antes de uma linha que cria rede (`docker network create`, `docker compose up|run|create`,
  `docker run --network` com uma rede nova), faz a mesma checagem do pool, e recusa as mudanças na rede da máquina:
  escrita em `/etc/docker/`, `systemctl` sobre o Docker ou o NetworkManager, `ip addr|route|link` que alteram algo,
  `nmcli` que altera algo, `iptables`/`nft` com escrita, `resolvectl` com set.

### A vida de uma cópia

- A cópia não volta sozinha depois de um reboot: o override força `restart: "no"`.
- Uma cópia tem prazo: `status` e o início da sessão apontam cópias mais antigas que um limite, já com o comando
  `down`. O board da onda diz até quando a cópia fica no ar e como derrubá-la.
- Conferir se `/merge` e `close` já derrubam a cópia e as redes dela. Se não derrubam, passam a derrubar.

### A instalação e o diagnóstico

- `aiwp new` e a atualização checam o pool do daemon e avisam com o trecho pronto. O bloqueio só age na primeira rede
  criada.
- Um diagnóstico para a pessoa rodar no terminal, que funciona mesmo com a sessão sem rede: lista toda rede Docker,
  de qualquer projeto, cuja faixa colida com a rede atual ou contenha o gateway ou o DNS, e mostra o comando para
  removê-la.

### Documentação

- `workspace/docs/` (instalação e Docker): por que o workspace exige `default-address-pools` e como escolher a faixa.
- A lição registrada pela sessão de teste é substituída pelo comportamento real: a checagem precisa acontecer em todo
  uso e deve impedir o pool perigoso, não só checar as rotas no momento da criação.

## Orientação final

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte quando houver dúvida.
3. Pesquise as boas práticas na web apenas com termos genéricos (por exemplo "docker default-address-pools overlap
   LAN", "docker bridge subnet conflict host network"), nunca com o nome de uma empresa, cliente ou projeto, um caminho
   ou uma URL interna.
4. Não se prenda a este texto: evolua a ideia e proponha melhorias.
5. As lacunas encontradas, uma por linha:
   - D-1 Alcance: o bloqueio vale só para as redes que o workspace cria (scripts e `guard-bash` diante de uma linha que
     cria rede, como recomendado) ou também para os projetos da própria pessoa, rodados por ela no terminal (fora do
     alcance de um hook)?
   - D-2 Faixa segura: basta qualquer `default-address-pools` fora de `192.168.0.0/16` e sem colidir com a rede atual
     (recomendado; os `10.200.0.0/16` de hoje passam), ou o workspace exige uma faixa fixa? Vale lembrar que redes
     corporativas e VPNs costumam usar `10.0.0.0/8`, e `100.64.0.0/10` é a faixa da Tailscale.
   - D-3 A cópia passa a fixar uma faixa explícita por rede, escolhida pelo script, ou confia no pool do daemon mais a
     verificação posterior (recomendado: menos código, mesmo efeito)?
   - D-4 Prazo da cópia: qual limite (por exemplo 12 h)? Só avisar, ou derrubar sozinho também?
   - D-5 Mudar a rede da máquina vira regra dura (`deny`), ou só pede confirmação como o `sudo` faz hoje?
   - D-6 Isso passa à frente da rodada 0 (`session-names`, as três correções do `/caw-merge`), como pede o "antes de
     qualquer coisa"? Recomendado: sim, porque mexe nos hooks e no `agent-copy.py`, que nenhum dos itens da rodada 0
     altera.
   - D-7 O diagnóstico do terminal fica dentro de `aiwp` (`aiwp doctor`) ou vira um script próprio?

---

O desenho abaixo traz as respostas do dono (2026-11-30) e vale sobre as instruções acima onde elas divergem.

## Problema

A cópia de uma tarefa criou a rede `_edge` num Wi-Fi `10.x`. Com as faixas `172.x` do Docker ocupadas, ela recebeu
`192.168.0.0/20`, e a bridge ficou com `192.168.0.1`. No dia seguinte, a máquina voltou para a rede de casa, onde
o roteador e o DNS são `192.168.0.1`, e perdeu a rede. Desde a v23, o Docker só confere colisão com as rotas on-link
e o DNS que existem no momento em que cria a rede. A causa de fundo é o pool padrão, que inclui `192.168.0.0/16`.

## Opções

| Opção | A favor | Contra |
| --- | --- | --- |
| A. Só documentar o `default-address-pools` | Nenhum código | Depende de a pessoa ler; o incidente se repete |
| B. Conferir as rotas antes de criar a rede | Simples | Passaria no incidente: a rede de casa não estava ativa |
| C. Instalador configura uma faixa incomum, checagem no início da sessão, bloqueio duro ao criar rede, saída sem Docker | Ataca a causa, avisa e não trava o trabalho | Mais código: instalador, hook, scripts, playground |

## Recomendação

A opção C, com o desenho abaixo.

## Desenho

### 1. Instalação

- O instalador exige um Docker. Sem nenhum respondendo, ele oferece instalar (o padrão) ou seguir sem Docker:
  Colima no macOS, docker-ce no Linux e no WSL. Sem Docker a instalação termina, e o que depende dele avisa quando
  for usado.
- Num Docker novo ou já existente, o instalador configura o pool de endereços numa faixa incomum: `10.213.0.0/16`
  em blocos `/24`. Se essa faixa colidir com uma rede da máquina, ele passa para a próxima de uma lista curta.
- Um pool já configurado, fora de `192.168.0.0/16` e sem colisão, é mantido.
- Antes de reiniciar o Docker, o instalador pergunta, avisando que os containers em execução param.

### 2. A checagem

- Termina com `0` quando não há Docker respondendo ou quando nada colide.
- Termina com `1`, nomeando cada conflito, quando o pool não está configurado ou está dentro de `192.168.0.0/16`, ou
  quando uma rede ou um pool do Docker se sobrepõe a uma rede da máquina: rotas on-link, endereços, gateway ou DNS.

### 3. Início da sessão

- A checagem roda em todo início de sessão. Com `1`, o quadro A aparece no terminal na hora, mesmo que a sessão não
  consiga falar com o serviço de IA, e a primeira resposta pergunta: 1. Corrigir, 2. Seguir sem corrigir.

### 4. Corrigir

- Remove as redes de cópias do workspace que estão em conflito e move o pool do Docker (Colima ou o motor
  instalado) para a faixa do item 1, perguntando antes de reiniciar.
- Uma rede de outro projeto não é removida: a mensagem diz qual é e dá o comando para removê-la.
- Quando a correção precisa da senha de administrador (`sudo` no Linux), o agente não roda nada. Ele mostra o
  comando para rodar num terminal fora do Claude Code (quadro D), porque a sessão não tem como receber a senha.
  Depois disso, a checagem roda de novo.

### 5. Seguir sem corrigir

- A sessão segue, com a mensagem B.
- Enquanto a checagem falhar, vale o bloqueio duro: o workspace não publica nada no Docker.

### 6. Toda publicação no Docker passa pela checagem

- Os pontos de publicação de hoje:
  - a cópia de uma tarefa, no fim de uma onda do `/request` (`aiwp-cmds.sh up`);
  - a pilha final, pelo `/docker-deploy` (`aiwp-cmds.sh deploy`) e pelo `rollback`;
  - as ferramentas, pelo `/run-tools`;
  - o Sonar (`sonar.sh`);
  - na manutenção, o `/caw-docker-deploy` e o `/caw-test-install`.
- Com a checagem falhando, a publicação para e mostra o quadro C, com as opções 1. Corrigir e 2. Subir sem Docker.
- A opção 2 vale para o que é do projeto (a cópia e a pilha final). Nas ferramentas, no Sonar e no `rollback`, ela
  vira "não publicar agora".
- Um ponto de publicação novo entra na mesma checagem.
- Os containers do próprio workspace (validações, gate, gitleaks, o scanner do Sonar) não são publicação: seguem como
  hoje, e a checagem nunca os para. O que não pode haver é conflito com a rede local; resolvido isso, tudo segue como
  já fazemos.

### 7. Subir sem Docker (o playground)

- **Onde:** uma pasta temporária em `tmp/playground/<trabalho>/<clone>/`. O app roda direto na máquina, numa porta
  livre.
- **Versões portáteis:** os runtimes e os serviços (por exemplo, o banco de dados) usam versões portáteis, baixadas
  e rodando dentro dessa pasta, com as dependências também lá dentro. Nada é instalado na máquina.
- **Limite:** sobe o que dá. Um serviço sem versão portátil fica de fora, e a mensagem diz qual.
- **Ciclo de vida:** é destruído no `/merge` ou no `close`, como a cópia.
- O app perde o isolamento da cópia e vê a rede da máquina; o quadro C diz isso.

### 8. Regras duras (`workspace/rules/security.md`) e `guard-bash`

- Publicar no Docker ou criar uma rede Docker com a checagem falhando.
- O agente mudar a rede da máquina: interfaces, rotas, firewall, DNS, o serviço de rede.
- A configuração de rede do Docker (Colima ou o motor instalado) só muda pela correção do item 4.

### 9. `aiwp network`

- `aiwp network` roda a checagem, e `aiwp network --fix` roda a correção, num terminal e sem sessão. É a saída
  quando a rede já caiu.

### 10. Manutenção

- A instalação de teste, o `/caw-docker-deploy` e todo teste deste repositório que cria uma rede Docker
  (`tests/test-caw-work.sh`, os testes de scripts do produto) rodam a mesma checagem antes.

## Quadros

Exibidos no idioma da pessoa; aqui em português.

**A, no início da sessão:**

```text
╭─ ⚠ CONFLITO DE REDE NO DOCKER ─────────────────────────────
│ O quê:    a rede agent_1120-exemplo_edge (192.168.0.0/20) usa
│           o endereço do seu roteador (192.168.0.1).
│ Risco:    a máquina pode perder a internet e o DNS a qualquer
│           momento, e esta sessão junto.
│ Causa:    o Docker distribui endereços de faixas comuns em
│           redes domésticas.
│ Correção: remove as redes de cópia em conflito e passa o
│           Docker para a faixa 10.213.0.0/16. O Docker
│           reinicia, e os containers em execução param.
╰────────────────────────────────────────────────────────────
  1. Corrigir
  2. Seguir sem corrigir
```

**B, depois de "Seguir sem corrigir":**

> Combinado, a sessão segue. Enquanto o conflito existir, o workspace não publica nada no Docker. O motivo é
> simples: se a rede da máquina cair, eu perco a conexão com o serviço de IA e não consigo mais corrigir nada, nem
> avisar você. Na hora de publicar, ofereço subir sem Docker. Para corrigir quando quiser, rode
> `aiwp network --fix` num terminal ou abra uma nova sessão.

**C, na publicação bloqueada:**

```text
╭─ ⛔ PUBLICAÇÃO NO DOCKER BLOQUEADA ─────────────────────────
│ O quê:    o conflito de rede continua: a rede
│           agent_1120-exemplo_edge (192.168.0.0/20) usa o
│           endereço do seu roteador (192.168.0.1).
│ Por quê:  publicar criaria outra rede na mesma situação, e se
│           a rede da máquina cair eu não consigo mais corrigir.
│ Opção 1:  corrigir agora e publicar no Docker em seguida.
│ Opção 2:  subir sem Docker, num playground temporário: tudo
│           em versões portáteis dentro da pasta do playground,
│           nada instalado na máquina, e o app fica sem o
│           isolamento do Docker.
╰────────────────────────────────────────────────────────────
  1. Corrigir
  2. Subir sem Docker
```

**D, quando a correção precisa de senha:**

> Esta correção mexe na configuração do Docker e precisa da sua senha de administrador. Eu não consigo digitá-la
> daqui. Abra um terminal fora do Claude Code, rode o comando abaixo e me avise quando terminar, para eu conferir de
> novo: `aiwp network --fix`.

## Fora do escopo

- Um prazo de vida para a cópia: as checagens e o bloqueio já impedem o problema. Se a pessoa muda algo à mão, ela
  foi avisada.
- Os projetos da pessoa rodados à mão no terminal.
- Uma faixa fixa por rede na cópia.

## Decisões (respondidas pelo dono em 2026-11-30)

- D-1 Alcance: todo ponto do workspace que publica no Docker ou cria rede, mais o `guard-bash`. Os projetos rodados
  à mão ficam fora.
- D-2 Faixa: `10.213.0.0/16` em `/24`, depois uma lista curta; um pool seguro já existente é mantido.
- D-3 Faixa fixa na cópia: não.
- D-4 Prazo da cópia: não há.
- D-5 Rede da máquina: é regra dura. A configuração de rede do Docker muda só pela correção.
- D-6 Ordem: antes da rodada 0.
- D-7 Diagnóstico: `aiwp network` e `aiwp network --fix`.
- D-8 Recusa ao publicar ou criar rede: sim, é o bloqueio duro.
- D-9 Quando a correção precisa de senha: o comando roda num terminal fora do Claude Code.
- D-10 Publicação bloqueada: quadro C, com 1. Corrigir ou 2. Subir sem Docker, em todo ponto de publicação, os
  automáticos incluídos.
- D-11 Playground: pasta temporária, runtimes e serviços em versões portáteis dentro dela, nada instalado na
  máquina; sobe o que dá e diz o que ficou de fora; é destruído no `/merge` ou no `close`.
- D-12 Containers do workspace: não são publicação; seguem como hoje, e a checagem nunca os para (resposta ao
  aviso W-1 da revisão do merge).
- D-13 Instalador: exige Docker, instala por padrão (Colima no macOS, docker-ce no Linux e no WSL) ou segue sem;
  configura a faixa e pergunta antes de reiniciar.
- D-14 Alerta de início: o quadro A aparece no terminal mesmo sem acesso ao serviço de IA, e a primeira resposta
  pergunta 1 ou 2.
- D-15 Faixa fora de 10.0.0.0/8 (aviso W-1 da revisão do merge, 2026-12-01): `192.168.255.0/24`, faixa privada que
  roteadores domésticos raramente usam, entra como última candidata, em redes /28, só quando todas as 10.x colidem
  (uma VPN com rota 10.0.0.0/8, por exemplo). Uma faixa dentro dela não é conflito só por estar em
  192.168.0.0/16; continua conflito se colidir com uma rede, endereço, gateway ou DNS da máquina.
- D-16 Comandos do Docker (aviso W-2 da revisão do merge, 2026-12-01): o `guard-bash` não nega comandos que
  controlam o motor do Docker (`systemctl` e `service` de docker e containerd, `colima`, `dockerd`). A checagem é
  sobre a rede, não sobre os comandos: continuam negados a publicação sob conflito, o `rm` fora do grupo da tarefa,
  a escrita nos arquivos de configuração de rede do Docker e as mudanças na rede da máquina.
