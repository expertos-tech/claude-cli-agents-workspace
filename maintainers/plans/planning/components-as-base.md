# `components/` como base do produto e do mantenedor, sem a pasta `workspace/`

## Contexto

- Hoje `workspace/` é uma cópia do que a pessoa recebe na instalação: `aiwp new` e `aiwp update` copiam os arquivos
  versionados dessa pasta como estão, sem montar nada.
- O mantenedor usa o produto por referência: as regras, skills e agents de `.claude/` são camadas que apontam para
  `workspace/rules/...`, e os scripts de `tests/` chamam os de `workspace/scripts/`.
- `components/scripts/` já existe neste repositório, com os scripts standalone que antes tinham um repositório próprio
  (request `scripts-into-maintainer`). Ninguém os usa até o owner autorizar.
- A ideia: `components/` passa a ser a única base, tanto para o produto quanto para o mantenedor. Como o instalador
  monta o ambiente, o repositório não precisa mais ter um ambiente montado dentro dele.

### O que a mudança alcança, medido em 2026-12-21

- `workspace/` tem 737 arquivos: 444 em `tools/`, 184 em `scripts/`, 62 em `rules/`, 20 em `docker/`, 10 em `docs/` e
  17 nos demais lugares.
- O texto `workspace/` aparece 907 vezes em `tests/`, 276 em `.claude/`, 59 em `docs/`, 30 no `CLAUDE.md` da raiz e 14
  em `install.sh`.
- 58 arquivos de `workspace/scripts/`, fora os testes, descobrem um caminho a partir do lugar onde eles próprios estão.
- O comando `aiwp` de cada máquina é um link para `workspace/scripts/aiwp.sh` da pasta de dados, e o `aiwp update` já
  instalado troca a pasta de dados para a versão nova e executa esse mesmo caminho.

## Pré-condição

- Só começa depois que o request `aiwp-cmds-unified` terminar e for testado no layout atual, com `workspace/`.
- Os scripts de `components/scripts/` precisam estar autorizados pelo owner antes de o produto ou o mantenedor usá-los.
- Até lá, nada muda em `workspace/` nem no mantenedor por causa deste plano: ele só registra a ideia.

## Instruções

### A pasta `components/`

- Reunir em `components/` os componentes do produto: `scripts`, `skills`, `rules`, `guides`, `profiles` e os demais.
- Não existe mais a pasta `workspace/` neste repositório.

### O mantenedor

- Usa os componentes direto da pasta `components/`, sem cópia.
- Só tem algo próprio onde o comportamento dele é diferente do comportamento do produto.

### O produto e o instalador

- O script de instalação copia tudo de `components/` e monta o ambiente.
- A pasta final da instalação continua no mesmo padrão de hoje: para quem usa o workspace, nada muda de lugar.
- A diferença de caminho entre `components/` e a instalação é resolvida com uma variável global no script e um replace.

## Orientações finais

1. Avalie esta proposta antes de agir sobre ela.
2. Pergunte em caso de dúvida.
3. Pesquise as boas práticas na web só com termos genéricos: nunca o nome de uma empresa, cliente ou projeto, um
   caminho ou uma URL interna numa busca.
4. Não se prenda só a este texto: evolua a ideia e proponha melhorias.
5. Lacunas encontradas:
   - Para onde vai o que não é scripts, skills, rules, guides nem profiles: `tools/` (444 dos 737 arquivos), `docker/`,
     `templates/`, `assets/`, `migrations/`, `docs/`, `AGENTS.md`, `CLAUDE.md`, `VERSION` e `CHANGELOG.md`? Tudo entra
     em `components/`, ou `tools/` e `docker/` ficam em outra pasta da raiz?
   - O que são `guides` e `profiles` em relação ao que existe: `guides` é `workspace/docs/`, e `profiles` são os agents
     de `workspace/rules/agents/`?
   - `workspace/scripts/` e `components/scripts/` viram uma pasta só. O que sobra de `workspace/scripts/` depois do
     `aiwp-cmds-unified` ganha uma pasta por componente, como os standalone, ou fica solto em `components/scripts/`?
   - Uma máquina já instalada perde o comando `aiwp` no primeiro `aiwp update` que não encontrar
     `workspace/scripts/aiwp.sh` na versão nova. Fica nesse caminho um arquivo mínimo que só chama o novo, por quantas
     versões, ou a pessoa executa o instalador de novo?
   - As versões antigas só têm `workspace/`. O `aiwp rollback` usa primeiro o backup da instalação, mas o que falta no
     backup, e o `aiwp repair` de uma versão antiga, vêm da pasta de dados: o `aiwp` novo lê os dois layouts, ou só o
     novo?
   - O replace muda o conteúdo dos arquivos, e o manifesto da instalação guarda o hash de cada um: o hash passa a ser
     o do arquivo já montado? Quais tipos de arquivo passam pelo replace, e o que falha quando sobra um caminho sem
     trocar?
   - Sem um ambiente montado no repositório, onde as suites do produto rodam: direto em `components/`, ou numa
     instalação montada em `tmp/` a cada execução?
   - A migração é feita de uma vez ou por componente (por exemplo, primeiro as rules, depois as skills), com
     `workspace/` e `components/` convivendo no meio?
   - Hoje uma mudança em `workspace/` ou `install.sh` é o que gera a versão do produto (`vX.Y.Z`): passa a ser qualquer
     mudança em `components/`?
   - O plano `maintenance-scripts-folder` tira de `tests/` os scripts do mantenedor e os leva para `scripts/` na raiz:
     ele roda antes, entra nesta migração ou deixa de fazer sentido?
