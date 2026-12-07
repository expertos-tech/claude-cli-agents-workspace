# `custom/my-docker/`: um lugar para os containers gerais da pessoa, e o `/run-tools` que os sobe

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

Pasta A, skill A, volumes A, e o defeito do instalador corrigido no mesmo pedido, em uma etapa própria.

## 4. Desenho

### Layout

```text
custom/my-docker/
  README.md                 o que é, as regras abaixo, como subir (/run-tools)
  <stack>/
    compose.yaml            name: my-docker-<stack>; x-run-tools em cada serviço principal
    .env.example            as variáveis, sem valores reais
    config/                 arquivos montados read-only, quando a stack precisa
```

- O `.env` preenchido fica em `custom/env/my-docker-<stack>.env`, git-ignored, criado por `/local-env my-docker/<stack>`
  (o mesmo padrão de `custom/env/<tool>.env`); nunca um `.env` dentro de `custom/my-docker/`.
- `aiwp new` e `aiwp update` criam `custom/my-docker/` com o `README.md`, como fazem com `custom/my-rules/`.

### Regras (em `rules/rules.md` "Workspace layout" e "Host ports")

- Um serviço geral, de terceiros ou compartilhado entre projetos, mora em `custom/my-docker/<stack>/`; nunca solto
  numa pasta qualquer, nem dentro de um projeto que não é o dono dele.
- Dados só em named volumes. Bind mount só de um arquivo ou pasta de `custom/my-docker/<stack>/`, por caminho
  relativo e read-only; nunca de um caminho absoluto.
- Portas: a regra das POCs (>= 20000, a convencional + 20000 quando cabe: Postgres 25432, Redis 26379), com a linha
  na tabela "Host ports" de `custom/projects.md`, no mesmo commit que passa a usá-la.
- Cada stack é o seu compose project, `my-docker-<stack>`, para o console de containers mostrar um grupo por stack.

### `/run-tools`

- `run-tools.py list` lê também `custom/my-docker/*/compose.yaml` (com `AIWP_CUSTOM_DIR` valendo como hoje): cada
  stack é um item, com o título e a URL do `x-run-tools` do serviço principal; sem `x-run-tools`, o nome da pasta.
- Antes do `up` de uma stack: um bind mount de caminho absoluto, ou de um caminho fora da pasta da stack, ou que não
  existe, recusa a stack com o motivo (as outras sobem); a porta ocupada e a configuração ausente como já são.
- O guard de rede, o rollback das imagens e o `down` que nunca apaga volume valem para as stacks como valem para as
  ferramentas.
- Na skill, um grupo de checkboxes "My Docker"; o limite de 4 opções por pergunta e 16 no total já é tratado.

### `/import-workspace`

- Um compose file do workspace antigo fora de um repositório de projeto vira candidato a stack de
  `custom/my-docker/<stack>/`, ao lado de POC, ferramenta e projeto.
- A importação copia o arquivo como está; cada bind mount absoluto ou de dados é listado no relatório como pendência,
  para a pessoa converter em named volume. A importação não reescreve o compose.

### O instalador

- Antes de reiniciar o Docker: listar os containers com restart policy (`always`, `unless-stopped`, `on-failure`)
  cujos bind mounts ficam dentro da pasta de destino; havendo algum, avisar que eles vão recriar pastas ali e dizer
  como pará-los, antes da pergunta do restart.
- Depois do restart, verificar a pasta de novo; ela deixou de estar vazia: parar com uma mensagem que nomeia as pastas
  novas e a causa provável (containers com bind mounts ali), em vez da mensagem de `aiwp new` sobre projetos.

## 5. Decisões

- **D-1. Nome da pasta.** Recomendado: `custom/my-docker/`, como pedido, no padrão de `custom/my-rules/`.
- **D-2. Skill.** Recomendado: estender `/run-tools`, não criar uma skill nova.
- **D-3. Criar uma stack.** Recomendado: sem comando de scaffold; a pessoa pede numa sessão ("sobe um Postgres
  compartilhado") e o Claude escreve a stack pelas regras acima e pelo `README.md` da pasta. Alternativa: um
  `init-repo.sh --my-docker <stack>` que cria o esqueleto.
- **D-4. O instalador entra neste pedido.** Recomendado: sim, numa etapa própria (effort high: é o instalador).
  Alternativa: um pedido separado, de tamanho `adjustment`.
- **D-5. `/import-workspace` entra neste pedido.** Recomendado: sim, como detecção e cópia, com as pendências no
  relatório.

### Decisões assumidas (a pessoa pode reverter)

- Um compose project por stack (`my-docker-<stack>`), não um grupo único: stacks independentes sobem e param sozinhas.
- Faixa de portas igual à das POCs, com a unicidade garantida pela tabela "Host ports" de `custom/projects.md`.
- Restart policy livre na stack: sem bind mount absoluto, um restart não recria pasta no host.
- `down` só para; volume e imagem ficam, como em `/run-tools` hoje.
