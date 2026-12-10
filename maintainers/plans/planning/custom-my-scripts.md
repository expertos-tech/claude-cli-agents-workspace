# A pasta `custom/my-scripts/`: os scripts da pessoa e as shared libs do workspace

## Problema

A camada `custom/` tem lugar para regras (`my-rules/`), containers (`my-docker/`), POCs (`pocs/`) e ferramentas
(`tools/`), mas não para scripts soltos da pessoa. Hoje um script de uso próprio só tem duas saídas: virar uma tool em
`custom/tools/<name>/`, um repositório próprio com README e "How to test", estrutura demais para um script de 30
linhas; ou ficar solto em qualquer pasta de `custom/`, sem regra nem lugar conhecido. E uma regra própria de
`custom/my-rules/` que queira chamar um script não tem onde apontar.

Também não há, para a pessoa, uma lista do que o workspace já oferece para reuso: `scripts/lib/env.sh` e
`scripts/lib/projects.sh` são bibliotecas internas, citadas só em `scripts/README.md` como "Sourced by" de scripts do
produto, sem promessa de estabilidade.

## O pedido

- Uma pasta `custom/my-scripts/`, para scripts que a pessoa associa às suas regras ou usa livremente.
- A estrutura interna é livre: o produto não impõe subpastas nem nomes.
- A pasta traz um `README.md`, escrito pelo produto, com:
  1. uma descrição direta da pasta;
  2. uma seção "Workspace shared libs": os scripts prontos do workspace que a pessoa pode usar para compor os seus.

## O que existe hoje (lido no código)

- `workspace/scripts/aiwp.sh`: `custom_skeleton` escreve o `README.md` de um `custom/` novo, com a lista das pastas;
  `ensure_my_docker` cria `custom/my-docker/README.md` em `aiwp new` e `aiwp update` só quando falta, nunca
  sobrescreve, e não commita (a pessoa commita); uma falha é aviso, nunca uma falha do `new` ou do `update`.
  `my_docker_readme` imprime esse README.
- `workspace/rules/rules.md` "Workspace layout" e "Custom layer": o bullet de `custom/my-docker/` e a lista do que
  `custom/` guarda.
- `workspace/scripts/aiwp-gate.sh` `custom_checks`: num clone de `custom/` o gate checa só o que mudou, por tipo
  (índices, configuração de regras, stacks de `my-docker/`); o resto sai como `SKIP tests`.
- `workspace/scripts/lib/`: `env.sh` (onde fica o `.env` preenchido de uma pasta do núcleo) e `projects.sh` (qual
  pasta de `projects/` é repositório, qual POC ou tool de `custom/` está fora do workspace) servem a qualquer script;
  `index-driver.sh` e os `flow-*.sh` são internos do fluxo git.
- Comandos de leitura com saída estável em JSON: `python3 -I -B scripts/index.py ... --json` (o índice de planos e
  requests), `python3 -I scripts/git-flow.py kind|table` (o tipo de um repositório e a tabela do fluxo),
  `bash scripts/my-docker.sh list --json` (as stacks).
- `custom/my-docker/` é a referência de forma: pasta comum de `custom/`, sem repositório próprio, README do produto,
  regras escritas por Claude numa sessão, sem comando que gere nada.

## Opções

### Opção A: pasta comum de `custom/`, como `my-docker/` (recomendada)

`custom/my-scripts/` é uma pasta versionada pelo próprio `custom/`, entra por `/merge` de um clone de `custom/` como
qualquer arquivo da camada, e o produto só escreve o README.

- Ganho: zero estrutura nova; mesmo caminho de `my-docker/`, que a pessoa já conhece; um script de 30 linhas entra num
  commit.
- Custo: os scripts não têm versão própria nem tag; seguem a versão de `custom/`.

### Opção B: repositório próprio, como uma tool

`custom/my-scripts/` vira um repositório (tipo `custom` do fluxo), com `developer`, `main` e tag.

- Ganho: versão e histórico próprios.
- Custo: é exatamente a estrutura que a pessoa quer evitar; para isso já existe `custom/tools/<name>/`.

### Opção C: só documentar, sem pasta

Uma linha no README de `custom/` dizendo onde pôr scripts.

- Ganho: nada a construir.
- Custo: não atende ao pedido (a pasta e a seção de shared libs).

## Recomendação

Opção A, com a seção "Workspace shared libs" curta no README e a lista mantida em `scripts/README.md` (I-1).

## Desenho funcional

1. `aiwp new` cria `custom/my-scripts/README.md` no esqueleto de um `custom/` novo, e `aiwp update` o cria num
   `custom/` existente quando falta; nunca sobrescreve um que exista, nunca commita, uma falha é aviso. É o mesmo
   comportamento de `custom/my-docker/README.md`.
2. O `README.md` de `custom/` (o esqueleto) ganha uma linha para `my-scripts/`.
3. `rules/rules.md` ganha o bullet de `custom/my-scripts/`: o que vai ali (scripts da pessoa, livres ou chamados por
   uma regra, skill ou agent de `custom/my-rules/`), estrutura livre, pasta comum da camada (sem repositório
   próprio), e o que não vai (código de um projeto vai para o projeto; uma ferramenta com UI ou porta, para
   `custom/tools/`).
4. Uma regra própria associa um script pelo caminho, no texto da regra (`bash custom/my-scripts/<file>`): não há
   registro, índice nem comando novo.
5. `scripts/README.md` ganha a seção "Shared libs": as bibliotecas e os comandos que o produto declara para reuso
   (D-3), cada um com o que faz, como usar e o compromisso de estabilidade (D-2). É a fonte da lista.
6. O README de `my-scripts/` traz a descrição direta e a seção "Workspace shared libs" com o essencial: como achar a
   raiz do workspace a partir de um script, como fazer `source` de uma biblioteca, a lista curta e o ponteiro para
   `scripts/README.md` "Shared libs", que o `aiwp update` mantém atualizada.
7. O gate de um clone de `custom/` que muda um arquivo de `my-scripts/` checa que ele faz parse (shell com `bash -n`,
   Python com compilação), como um POC, e o scan de segredos que já existe; nenhum teste é exigido (I-2).
8. Documentação do produto (`workspace/docs/`) e traduções de `i18n/` no mesmo passo.

Rascunho do README (arquivo do produto, em inglês; o texto final sai da request):

```markdown
# My scripts

Your own scripts: free ones, or ones a rule, skill or agent of `custom/my-rules/` calls by their path
(`bash custom/my-scripts/<file>`). The structure of this folder is yours; it is a plain folder of the custom layer,
committed with it. The code of a project goes into the project, and a tool with a UI or a port into
`custom/tools/<name>/`.

## Workspace shared libs

Ready parts of the workspace to compose your scripts. The full list, with what each one does and its stability, is
`scripts/README.md` "Shared libs", updated by `aiwp update`.

- Find the workspace root from a script here: `root="$(cd "$(dirname "$0")/../.." && pwd)"`.
- Shell libraries: `source "$root/scripts/lib/projects.sh"` (the repositories of `projects/`),
  `source "$root/scripts/lib/env.sh"` (where the filled `.env` of a core folder lives).
- Read-only commands with JSON output: `python3 -I -B "$root/scripts/index.py" --root "$root/custom" list --json`,
  `python3 -I "$root/scripts/git-flow.py" kind <repo>`, `bash "$root/scripts/my-docker.sh" list --json`.
```

## Melhorias propostas

- **I-1**: a lista completa das shared libs mora em `scripts/README.md`, não no README de `my-scripts/`. Motivo: o
  `aiwp update` nunca sobrescreve o README de `custom/`, então uma lista só ali envelheceria na primeira versão que
  mudasse uma biblioteca; o README da pessoa fica com o essencial e o ponteiro.
- **I-2**: o gate checa o parse dos scripts de `my-scripts/` que mudaram, como faz com um POC. Motivo: hoje o
  `custom_checks` daria `SKIP tests` para eles, e um script quebrado chamado por uma regra só falharia na sessão.
- **I-3**: a regra diz, no bullet de `my-scripts/`, que um script ali obedece às mesmas regras rígidas de qualquer
  comando. Motivo: o `guard-bash` vê só a chamada (`bash custom/my-scripts/x.sh`), não os comandos de dentro do
  script; um `git push` em `projects/` escrito ali escaparia do guard. Não é um buraco novo (um script de
  `custom/tools/` já pode isso), mas a pasta torna o caso mais comum.

## Decisões assumidas (podem ser revistas)

- **A-1**: target `product` (respondido nesta sessão): a manutenção não tem `custom/` e não muda.
- **A-2**: pasta comum de `custom/`, sem repositório próprio (opção A).
- **A-3**: o produto escreve só o `README.md`; nenhuma subpasta, exemplo ou comando de scaffold.
- **A-4**: bibliotecas Python não entram na lista: os scripts do produto rodam com `python3 -I`, que tira a pasta
  `scripts/` do `sys.path`, então importar um módulo do produto exigiria mexer no `sys.path`, frágil a cada update. O
  reuso em Python é pelos comandos com `--json`.
- **A-5**: nenhuma permissão nova: rodar um script de `my-scripts/` segue o modo de permissão da sessão e o
  `guard-bash`, como qualquer comando.
- **A-6**: criticidade baixa, prioridade baixa: nada quebra hoje sem a pasta.

## Decisões tomadas

- **D-1 (decidida em 2026-12-10): do checkout de `custom/`, em `developer`.** Uma regra chama
  `custom/my-scripts/<file>`; o que entrou por `/merge` já pode rodar, sem promoção.

## Decisões em aberto

D-2 e D-3 esperam uma lista de regras que o owner traz de outra sessão, que está melhorando os scripts gerais do
produto; se a lista não as responder, voltam como pergunta.

- **D-1** (as opções, mantidas para referência): de onde um script de `my-scripts/` roda.
  - Do checkout de `custom/` (em `developer`) (recomendado): o que entrou por `/merge` já pode ser chamado por uma
    regra; o caminho da regra é `custom/my-scripts/<file>`, o mesmo da escrita.
  - Da cópia somente leitura de `main` (`.work/custom-main/my-scripts/`), como as stacks de `my-docker/`: só roda o
    que foi promovido (`/promote main custom`); custa uma promoção a cada script novo e um caminho diferente na regra.
- **D-2**: o compromisso do produto com as shared libs declaradas.
  - Estáveis (recomendado): uma mudança que quebre uma função ou a saída de um comando da lista sai como breaking no
    `CHANGELOG.md` do produto e num arquivo de `migrations/`; o que não está na lista continua interno, sem promessa.
  - Sem promessa: a lista é só informativa; um update pode quebrar um script da pessoa sem aviso.
- **D-3**: o que entra na lista.
  - As duas bibliotecas de uso geral (`lib/env.sh`, `lib/projects.sh`) e os comandos de leitura com `--json`
    (`index.py`, `git-flow.py kind|table`, `my-docker.sh list`) (recomendado): cobre os dois jeitos de compor, por
    `source` e por chamada, sem expor o fluxo git.
  - Só as duas bibliotecas shell: lista menor, menos compromisso; quem escreve em Python fica sem nada.
  - Tudo de `scripts/lib/`, os `flow-*.sh` inclusos: mais reuso, mas congela internos do fluxo git que mudam a cada
    request do fluxo.
