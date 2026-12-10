# A pasta `custom/my-scripts/`: os scripts da pessoa e as shared libs do workspace

## Problema

A camada `custom/` tem lugar para regras (`my-rules/`), containers (`my-docker/`), POCs (`pocs/`) e ferramentas
(`tools/`), mas não para scripts soltos da pessoa. Hoje um script de uso próprio só tem duas saídas: virar uma tool em
`custom/tools/<name>/`, um repositório próprio com README e "How to test", estrutura demais para um script de 30
linhas; ou ficar solto em qualquer pasta de `custom/`, sem regra nem lugar conhecido. E uma regra própria de
`custom/my-rules/` que queira chamar um script não tem onde apontar.

Também não há, para a pessoa, um conjunto declarado do que o workspace oferece para reuso, com contrato de
estabilidade.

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
- O pacote Python `scripts/workbranch/` (`life`, `hooks`, `leave`, `push`, `place`, `run`, `link`, `transition`,
  `record`, `common`) está sendo entregue pela request `scripts-given-repo-and-path` (em `doing`; o pacote existe no
  clone dela, ainda não em `developer`). São essas as shared libs.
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

Opção A. As shared libs são o pacote `scripts/workbranch/`, importado por referência; o README mostra o import e
aponta para as docstrings, sem repetir assinaturas.

## Dependência

`after`: `scripts-given-repo-and-path`, `required`. A seção "Workspace shared libs" só lista o pacote
`scripts/workbranch/` depois que ele estiver em `developer`.

## Restrições (do owner, vindas de `scripts-given-repo-and-path`)

- **R-1, referência, nunca cópia**: um script de `custom/my-scripts/` importa as libs do workspace (`sys.path` com
  `<workspace>/scripts`, depois `from workbranch import ...`) e nunca copia o código delas para `custom/`. O README
  mostra esse import e o `python3 -I -B` (o núcleo é somente leitura, e `-B` evita a tentativa de gravar o
  `__pycache__`).
- **R-2, lugar recebido, nunca inferido**: o script da pessoa recebe a raiz do workspace e os caminhos por argumento,
  como as libs; nada de achar o workspace a partir de onde o script está.
- **R-3, contrato público**: é pública uma função sem `_` no início e com docstring. O README aponta para as
  docstrings em vez de repetir assinaturas, para não haver dois lugares que podem divergir. Quebrar uma assinatura
  pública é regressão: `Removed` ou BREAKING no changelog do produto e uma nota de migração.
- **R-4, proteções não passam pelo my-scripts**: nenhum script da pessoa liga ou desliga o scan de segredo, a recusa
  de `.env` e `local.settings.json`, a trava de "só o próprio branch sai" ou o nunca-force. Elas ficam no código das
  libs e nos hooks do work, nunca num perfil ou num parâmetro.
- **R-5, sem allow automático**: nenhuma regra de permissão libera `custom/my-scripts/*` sem pergunta. O guard não
  enxerga dentro de `python3 script.py`, então rodar um script da pessoa passa pelo modo de permissão como qualquer
  comando que ele não consegue julgar.
- **R-6, o README é da pessoa**: criado só quando falta, nunca sobrescrito numa atualização. A instalação e o update
  não tocam em mais nada de `custom/my-scripts/`.
- **R-7, commit e scan**: `custom/my-scripts/` é commitado no repositório `custom/` da pessoa, e o scan de segredo
  vale no push dele como em qualquer outro.

R-4 e R-5 são as que mais importam: sem elas, `custom/my-scripts/` vira um furo, porque um script ali que fizesse push
com force, ou sem o scan, só seria barrado se o guard enxergasse dentro dele, e ele não enxerga.

## Desenho funcional

1. `aiwp new` cria `custom/my-scripts/README.md` no esqueleto de um `custom/` novo, e `aiwp update` o cria num
   `custom/` existente quando falta; nunca sobrescreve um que exista, nunca commita, não toca em mais nada da pasta,
   uma falha é aviso (R-6). É o mesmo comportamento de `custom/my-docker/README.md`.
2. O `README.md` de `custom/` (o esqueleto) ganha uma linha para `my-scripts/`.
3. `rules/rules.md` ganha o bullet de `custom/my-scripts/`: o que vai ali (scripts da pessoa, livres ou chamados por
   uma regra, skill ou agent de `custom/my-rules/`), estrutura livre, pasta comum da camada (sem repositório
   próprio), rodados do checkout de `custom/` (D-1), as libs por referência (R-1), o lugar por argumento (R-2), as
   proteções que nenhum script desliga (R-4), nenhuma permissão automática (R-5); e o que não vai ali (código de um
   projeto vai para o projeto; uma ferramenta com UI ou porta, para `custom/tools/`).
4. Uma regra própria associa um script pelo caminho, no texto da regra
   (`python3 -I -B custom/my-scripts/<file> <workspace> ...`): não há registro, índice nem comando novo.
5. O README de `my-scripts/` traz a descrição direta e a seção "Workspace shared libs": o pacote `workbranch`, seus
   módulos em uma linha cada, o import por referência com `python3 -I -B` (R-1), a raiz e os caminhos recebidos por
   argumento (R-2) e o ponteiro para as docstrings como contrato (R-3).
6. O contrato público (R-3) vale no produto: a regra de scripts do produto (`rules/scripts.md`) diz que uma função
   pública de `scripts/workbranch/` é contrato, e o review de um merge trata a quebra sem `Removed`/BREAKING e sem
   nota de migração como achado.
7. O gate de um clone de `custom/` que muda um arquivo de `my-scripts/` checa que ele faz parse (Python com
   compilação, shell com `bash -n`), como um POC; o scan de segredo já roda no push (R-7). Nenhum teste é exigido.
8. Nenhuma regra de permissão nova para `custom/my-scripts/` (R-5).
9. Documentação do produto (`workspace/docs/`) e traduções de `i18n/` no mesmo passo.

Rascunho do README (arquivo do produto, em inglês; o texto final sai da request):

```markdown
# My scripts

Your own scripts: free ones, or ones a rule, skill or agent of `custom/my-rules/` calls by their path. The structure
of this folder is yours; it is a plain folder of the custom layer, committed with it, and a script runs from this
checkout. The code of a project goes into the project, and a tool with a UI or a port into `custom/tools/<name>/`.

A script here never turns off a protection of the workspace (the secret scan, the refusal of `.env` files, "only the
work's own branch leaves", never a force push), and no permission rule lets it run without the session's question.

## Workspace shared libs

The Python package `scripts/workbranch/` of the workspace, by reference: import it, never copy its code here.

- `life`, `hooks`, `leave`, `push`, `place`, `run`, `link`, `transition`, `record`, `common`: one line each.
- Your script gets the workspace root and every path as arguments, as the libraries do; it never finds the workspace
  from where it sits.

    import sys
    workspace = sys.argv[1]
    sys.path.insert(0, f"{workspace}/scripts")
    from workbranch import place

Run it with `python3 -I -B custom/my-scripts/<file> <workspace> ...`: the core is read only, and `-B` keeps Python
from trying to write its `__pycache__` there.

The contract is each public function's docstring (a name with no leading `_`): read it there, never a copy of it. A
change that breaks a public signature comes as `Removed` or BREAKING in the workspace's `CHANGELOG.md`, with a
migration note.
```

## Melhorias propostas

- **I-1**: o README aponta para as docstrings do pacote, não para uma lista em `scripts/README.md` nem para
  assinaturas copiadas (R-3). Motivo: o `aiwp update` nunca sobrescreve o README da pessoa, então qualquer cópia
  envelheceria; a docstring anda com o código.
- **I-2**: o gate checa o parse dos scripts de `my-scripts/` que mudaram, como faz com um POC. Motivo: hoje o
  `custom_checks` daria `SKIP tests` para eles, e um script quebrado chamado por uma regra só falharia na sessão.
- **I-3**: R-4 e R-5 escritos no bullet de `rules/rules.md` e no README, não só no código. Motivo: o `guard-bash` vê só
  a chamada (`python3 custom/my-scripts/x.py`), não o que o script faz por dentro; a pessoa precisa saber que as
  proteções moram nas libs e nos hooks, e que nenhuma permissão a dispensa da pergunta.

## Decisões assumidas (podem ser revistas)

- **A-1**: target `product` (respondido nesta sessão): a manutenção não tem `custom/` e não muda.
- **A-2**: pasta comum de `custom/`, sem repositório próprio (opção A).
- **A-3**: o produto escreve só o `README.md`; nenhuma subpasta, exemplo ou comando de scaffold.
- **A-4**: as shared libs são só o pacote `workbranch`; as bibliotecas shell de `scripts/lib/` e os comandos com
  `--json` ficam internos, sem contrato.
- **A-5**: criticidade baixa, prioridade baixa: nada quebra hoje sem a pasta.

## Decisões tomadas

- **D-1 (2026-12-10): do checkout de `custom/`, em `developer`.** Uma regra chama `custom/my-scripts/<file>`; o que
  entrou por `/merge` já pode rodar, sem promoção.
- **D-2 (2026-12-10): contrato público estável (R-3).** Pública é a função sem `_` com docstring; quebrar uma
  assinatura pública é `Removed` ou BREAKING no changelog do produto, com nota de migração.
- **D-3 (2026-12-10): a lista é o pacote `scripts/workbranch/` (R-1).** Por referência, depois que
  `scripts-given-repo-and-path` estiver em `developer`.

Nenhuma decisão em aberto: o plano está pronto para virar request.
