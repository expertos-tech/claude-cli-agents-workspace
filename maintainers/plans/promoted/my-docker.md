# `custom/my-docker/`: um lugar para os containers gerais da pessoa, e a skill `/my-docker` que os sobe

## 1. Problema

O produto define onde mora cada tipo de container, menos um:

| O que roda em Docker | Onde fica hoje |
| --- | --- |
| Ferramentas de validação do produto | `docker/compose.yaml` (core, read-only) |
| Ferramentas do produto | `tools/<name>/`, subidas por `/run-tools` no grupo `claude-cli-agents-tools` |
| Ferramentas da pessoa | `custom/tools/<name>/`, cada uma um repositório próprio |
| POCs | `custom/pocs/<name>/`, cada uma um repositório próprio |
| A stack de um projeto | o compose do próprio repositório em `projects/`, que o `/docker-deploy` sobe |
| **Serviços gerais** (Postgres, Redis, Kafka, Keycloak compartilhados entre projetos, imagens de terceiros) | **nenhum lugar definido** |

Sem lugar definido, esses compose files ficam soltos em qualquer pasta, com bind mounts para caminhos absolutos, fora
de qualquer regra de portas, rede ou `.env`.

### O incidente que mostrou o furo

Uma instalação real, a partir de `developer`, numa pasta vazia onde antes existia um workspace antigo:

1. O instalador verificou a pasta: vazia; ofereceu "Install here".
2. Configurou os address pools do Docker e reiniciou o Colima.
3. Containers do workspace antigo, com restart policy e bind mounts para `<pasta>/pocs-and-tools/...`, `projects/...`
   e `.history/...`, voltaram sozinhos. O Docker cria no host o caminho de origem de um bind mount que não existe, e
   recriou essas pastas.
4. `aiwp new` encontrou a pasta não vazia e parou com
   `is not empty. Install into a new folder, then move your projects into its projects/ ...`: uma orientação errada
   para esse caso, porque nada ali era projeto da pessoa.

Dois defeitos, então: o dos containers gerais sem lugar (as stacks do workspace antigo moravam em qualquer pasta, com
bind mounts absolutos), e o do instalador, que verifica a pasta antes de reiniciar o Docker e só descobre o problema
depois, com uma mensagem que induz ao erro.

## 2. Opções

### A pasta

| Opção | Ganho | Custo |
| --- | --- | --- |
| **A. `custom/my-docker/<stack>/`, pasta comum do custom layer** (como `custom/my-rules/`) | Versionada com o custom layer, sem repositório novo por stack; o nome segue `my-rules` | Uma stack não tem histórico próprio |
| B. `custom/tools/<stack>/`, um repositório por stack | Reusa o que existe | Um repositório para um compose de 20 linhas; mistura ferramenta da pessoa com serviço de terceiros |
| C. `custom/docker/` | Nome curto | Confunde com `docker/` do core (o toolbox de validação) |

### A skill

| Opção | Ganho | Custo |
| --- | --- | --- |
| **A. Estender `/run-tools`** e `scripts/run-tools.py`: as stacks de `custom/my-docker/` entram na lista, num grupo de checkboxes próprio ("My Docker") | Reusa o que `/run-tools` já faz: checkboxes, porta ocupada, configuração ausente, guard de rede (box C), rollback das imagens, `down` sem apagar volume | `run-tools.py` passa a ler o custom layer como fonte de stacks, não só de configuração |
| B. Uma skill nova, `/my-docker` (`list`, `up`, `down`, `add`) | Separação clara | Duplica a lógica de `run-tools.py` (`product-first`: nada de cópia) |
| C. Estender `/docker-deploy` | — | Ele publica um repositório de `projects/` por branch, com rollback de deploy: outro problema |

### Volumes

| Opção | Ganho | Custo |
| --- | --- | --- |
| **A. Dados em named volumes; bind mount só de arquivo de configuração da própria pasta da stack, relativo, read-only, conferido antes do `up`** | Um restart do Docker nunca recria pasta no host: o incidente não se repete | Quem quer ver os dados como arquivos usa `docker cp` ou um console |
| B. Bind mounts livres | Familiar | É a causa do incidente |

## 3. Recomendação

Pasta A e volumes A. Para a skill, a recomendação era estender `/run-tools`; a pessoa decidiu por uma skill nova,
`/my-docker` (D-2), que reusa a lógica de `run-tools.py` por um módulo comum, sem cópia. O instalador só ganha uma
mensagem clara da pasta não vazia (D-4).

## 4. Desenho

### Layout

```text
custom/my-docker/
  README.md                 o que é, as regras abaixo, como subir (/my-docker)
  <stack>/
    compose.yaml            name: my-docker-<stack>; x-run-tools em cada serviço principal
    .env.example            as variáveis, sem valores reais
    .env                    os valores, git-ignored (custom/.gitignore já ignora .env)
    config/                 arquivos montados read-only, quando a stack precisa
    data/                   dados de bind mount, só numa stack importada; git-ignored
```

- O `.env` preenchido fica na pasta da stack, `custom/my-docker/<stack>/.env`, escrito por `/local-env` (que já faz
  isso para qualquer pasta fora do core) e ignorado por `custom/.gitignore`. `custom/env/` existe só para as pastas do
  core, que são read-only (W-2).
- `aiwp new` e `aiwp update` criam `custom/my-docker/` com o `README.md`, sem commit, para a pessoa; nunca
  sobrescrevem uma pasta ou um README que já existe; a linha `my-docker/*/data/` entra em `custom/.gitignore` só
  quando falta (W-1). Hoje nenhum dos dois cria pasta em `custom/`: o esqueleto de `aiwp new` só cita `my-rules/` no
  README, e um `custom/` clonado com `--custom` não ganha esqueleto.

### Regras (em `rules/rules.md` "Workspace layout" e "Host ports")

- Um serviço geral, de terceiros ou compartilhado entre projetos, mora em `custom/my-docker/<stack>/`; nunca solto
  numa pasta qualquer, nem dentro de um projeto que não é o dono dele.
- Uma stack nova guarda dados em named volumes. Bind mount só de um caminho dentro de `custom/my-docker/<stack>/`,
  por caminho relativo; nunca de um caminho absoluto. Dados num bind mount (só os de uma stack importada) ficam em
  `<stack>/data/`, git-ignored.
- Portas: a regra das POCs (>= 20000, a convencional + 20000 quando cabe: Postgres 25432, Redis 26379), com a linha
  na tabela "Host ports" de `custom/projects.md`, no mesmo commit que passa a usá-la.
- Cada stack é o seu compose project, `my-docker-<stack>`, para o console de containers mostrar um grupo por stack.
- Uma stack nova é escrita pelo Claude, numa sessão, por estas regras e pelo `README.md` da pasta (D-3): sem comando
  de scaffold.

### A skill `/my-docker`

- `list`, `up <stack>...`, `down <stack>...`, `status`, num script do core (`scripts/my-docker.sh`, fino) cuja lógica
  é a de `run-tools.py`: o que as duas usam (leitura do `x-run-tools`, porta ocupada, configuração ausente, guard de
  rede com o box C, rollback das imagens, `down` que nunca apaga volume) passa a um módulo comum, chamado pelas duas;
  nada copiado.
- `list` lê `custom/my-docker/*/compose.yaml` (com `AIWP_CUSTOM_DIR` valendo como em `/run-tools`): cada stack é um
  item, com título e URL do `x-run-tools` do serviço principal; sem `x-run-tools`, o nome da pasta.
- Antes do `up` de uma stack: um bind mount de caminho absoluto, ou fora da pasta da stack, recusa a stack com o
  motivo (as outras sobem).
- A skill mostra as stacks em checkboxes, como `/run-tools`; `--down` para as escolhidas.

### `/import-workspace`

- O import já trata uma pasta com Dockerfile ou compose como candidato (C-n). Um candidato que não é repositório e
  cujo arquivo principal é um compose ganha a resposta `my-docker`, oferecida antes da rodada de POC; nada é
  oferecido duas vezes (W-3).
- Uma stack que o workspace novo já tem como ferramenta (de `tools/`, como `observability`) não é trazida; as outras
  vão para `custom/my-docker/<stack>/`.
- Os caminhos do compose são ajustados à pasta nova pela regra de referências do plano `migration-references`, a mesma
  do `/normalize-projects`, lida pelo ponteiro `@` (W-3): cada bind mount que apontava para o workspace antigo passa a
  um caminho relativo dentro da stack (dados em `data/`), copiando o que ele montava. Um bind mount para fora do
  workspace antigo segue as perguntas de links (L-n).
- Portas (W-4): uma porta fora da faixa mostra a porta, a nova (convencional + 20000) e cada referência à antiga em
  `custom/` e `projects/` (arquivo e linha), e pergunta: (1) remapear as portas e atualizar as referências
  (recomendado), (2) só remapear as portas, (3) não alterar a configuração do Docker (não recomendado). As
  referências em `custom/` o import atualiza; as de um projeto, a mesma regra de referências, na normalização dele.

### O instalador

- A pasta da instalação tem de estar vazia; essa é a única validação. Não há aviso de containers nem nova verificação
  depois do restart do Docker: depois da migração, o workspace antigo deixa de existir, e o caso não se repete.
- A mensagem de pasta não vazia (do instalador e do `aiwp new`) tem de mostrar o problema: destacada, com a pasta,
  o que foi encontrado nela (as entradas) e o que fazer (esvaziar a pasta ou escolher outra), sem a orientação de mover
  projetos como causa única.

## 5. Decisões

- **D-1. Nome da pasta.** `custom/my-docker/`, no padrão de `custom/my-rules/`.
- **D-2. Skill.** Uma skill nova, `/my-docker`, com a lógica comum a `run-tools.py` num módulo compartilhado.
- **D-3. Criar uma stack.** Sem comando de scaffold: o Claude escreve a stack pelas regras e pelo `README.md` da pasta.
- **D-4. Instalador.** Só a validação da pasta vazia, com uma mensagem destacada do que encontrou; sem aviso de
  containers e sem nova verificação depois do restart. Entra neste pedido, numa etapa própria.
- **D-5. `/import-workspace`.** Entra: identifica as stacks, traz as que o workspace não tem como ferramenta e ajusta os
  caminhos do compose à pasta nova.

### Decisões assumidas (a pessoa pode reverter)

- Um compose project por stack (`my-docker-<stack>`), não um grupo único: stacks independentes sobem e param sozinhas.
- Faixa de portas igual à das POCs, com a unicidade garantida pela tabela "Host ports" de `custom/projects.md`.
- Restart policy livre na stack: sem bind mount absoluto, um restart não recria pasta no host.
- `down` só para; volume e imagem ficam, como em `/run-tools` hoje.

## 6. Respostas da revisão do merge

| Warning | Decisão |
| --- | --- |
| W-1: o README em `custom/` | corrigido: sem commit, nunca sobrescreve, `.gitignore` só quando falta |
| W-2: onde fica o `.env` | na pasta da stack, `custom/my-docker/<stack>/.env` |
| W-3: a importação e a regra de caminhos | um plano próprio, `migration-references`: a regra única de referências, aplicada pelo `/normalize-projects` com aprovação e pelo `/import-workspace` por `@`; a etapa do import deste pedido espera por ele |
| W-4: portas da stack importada | avisar com as referências encontradas e perguntar as três opções |
| W-5: decisões assumidas | corrigido no pedido |
| W-6: tamanho | uma linha de motivo no pedido |
