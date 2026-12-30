<!-- source: scripts/tests/proof-lab/reference/README.md sha256:6bb2236acc3af25d809e787fe1c2136265bd91cd2282ce3fd2af0bc4ecd96e98 -->

# Proof lab: o pedido de referência

Um pequeno pedido fixo, rodado de ponta a ponta por sessões headless do Claude Code numa cópia descartável deste
repositório cujo único remoto é um repositório bare local. Responde uma pergunta com uma medição: quanto tempo leva o
fluxo de um pedido, e quanto custa, com a mesma entrada, antes e depois de uma mudança no fluxo (`request-speed` BR-2)?

- `status-no-fetch.md`: o pedido de referência, um ajuste de effort medium, típico do trabalho daqui: um script de
  manutenção (`scripts/caw-work.sh`) ganha uma opção (`status --no-fetch`), com um cenário na suíte dele e uma linha no
  `--help`. Ele nunca roda no repositório real; o runner recusa uma árvore que já o contém.
- `status-no-fetch.indexed.md`: o mesmo pedido no formato do índice (`workspace/rules/request-writing.md` "Request
  format"), que o runner usa numa árvore cujo `maintainers/` tem o índice, registrado ali com `type` e `keywords`, para
  a execução não gastar um commit de conversão antes do trabalho; `status-no-fetch.md` fica para uma árvore mais antiga.
- `../reference.sh`: o runner. `--help` é a sua referência.
- `approve.py`: a resposta do dono aos prompts de permissão de uma execução headless, um pequeno servidor MCP que o
  runner dá a `claude --permission-prompt-tool`. Ele responde allow e registra cada prompt; `AskUserQuestion` é negado.

## Rodar

Da raiz do repositório (ou de um clone de trabalho), no commit a medir:

```bash
bash scripts/tests/proof-lab/reference.sh --dry-run                   # every step and command, nothing run
bash scripts/tests/proof-lab/reference.sh --smoke                     # the lab and two cheap prompts: 2 cents, 1 minute
bash scripts/tests/proof-lab/reference.sh --keep --max-budget-usd 40  # the real run: /caw-request, then /caw-merge
```

A execução real leva o tempo de um pedido e do seu merge (os timeouts têm padrão de 60 e 90 minutos): inicie em segundo
plano. Para comparar duas disposições, rode uma vez em cada commit (`--ref <rev>`, ou de cada checkout) e compare os dois
`run.json`.

## O que faz

1. Constrói o lab em `${TMPDIR:-/tmp}/caw-proof-lab/ref-<timestamp>/` (`PROOF_LAB_DIR` muda a pasta): `remote.git`, um
   repositório bare cujo `developer` é o commit sob teste, com o `main`, o `qa` e as tags que este repositório conhece
   do seu origin, e `claude-cli-agents-workspace/`, um clone dele. O que não está commitado não faz parte.
2. Commita o pedido de referência em `developer` e o envia ao repositório bare: numa árvore com o índice de
   `maintainers/`, em `maintainers/requests/to-do/` com a sua entrada (`workspace/scripts/index.py add request`,
   `ready` true); numa árvore mais antiga, em `maintainers/requests/` com a linha no README (Status `pending`).
3. Responde as perguntas do início da sessão na cópia: o idioma (`english`), o formato das perguntas (`root`), o modo
   de pilot (`auto`); depois roda os start hooks à mão para conferir que não perguntam nada.
4. Confere que o único remoto da cópia é o repositório bare, para fetch e para push.
5. Roda `claude -p "/caw-request status-no-fetch.md"` na cópia.
6. Acha o clone de trabalho que a sessão abriu sob o `.work/clones/` da cópia e confere o único remoto dele também.
7. Roda `claude -p "/caw-merge"` na mesma sessão (`--resume`).
8. Lê o resultado do repositório bare, escreve o registro e apaga o lab (`--keep` o mantém; uma execução que falhou
   também o mantém).

## O registro

`tmp/proof-lab/ref-<timestamp>/` deste repositório (ignorado pelo git) guarda `run.json`, a saída JSON e o stderr de cada
sessão (`request.json`, `merge.json`, `*.stderr.log`) e os prompts que o aprovador respondeu (`*.approvals.jsonl`).
`run.json` contém:

- `source`: o commit sob teste; `options`: o modelo, o permission mode, os timeouts;
- `steps`, um por chamada de sessão: o id da sessão, início, fim, `wall_seconds`, `exit_code` (124: sem tempo),
  `cost_usd` e `api_ms` daquela chamada, o que o claude informou (`reported`: custo, durações, turnos, uso por modelo),
  `prompts_answered` e `transcripts` (a pasta da sessão sob `~/.claude/projects/`, com os subagentes);
- `outcome`: o clone e a branch de trabalho, `developer` antes e depois, `request_in_qa`, `merged`;
- `totals`: segundos, custo, tempo de API, turnos.

Uma sessão retomada informa o custo e o tempo de API somados na sessão inteira; `cost_usd` e `api_ms` de um passo são a
sua própria parte. Uma comparação só vale entre duas execuções cujo `outcome.merged` é true.

## Por que é construído assim

- **O lab fica fora do repositório.** Uma cópia sob o `tmp/` deste repositório ou de um clone de trabalho não é a
  disposição sob teste: o `claudeMdExcludes` de `.claude/settings.json` exclui o próprio `CLAUDE.md` e as regras dela, e
  a sessão lê o `CLAUDE.md` das pastas acima. De uma sessão do Claude Code, o facade do git da raiz também recusa uma
  branch `developer` em qualquer lugar sob `.work/clones/`. O runner recusa um lab sob uma pasta com um `CLAUDE.md`.
- **Sem prompt, e sem dono.** As sessões rodam com `--permission-mode bypassPermissions`. Uma regra `ask` ainda pergunta
  nesse modo (o push de `developer` pelo `/caw-merge`): o `approve.py` responde, e o registro lista cada prompt
  respondido. Uma instrução é acrescentada ao system prompt: ninguém responde, então onde o procedimento pediria ao dono
  ou pararia por uma decisão (um warnings board), pegue a opção recomendada e siga. As duas fazem parte da entrada fixa:
  são iguais em toda execução.
- **Nada alcança o remoto real.** A cópia é clonada do repositório bare, então o origin dela, e o dos clones de trabalho
  abertos a partir dela, é aquela pasta; o runner confere antes de cada sessão. As sessões também rodam com git sobre ssh
  desligado e uma configuração do `gh` vazia.
- **Uma sessão própria.** As variáveis da sessão que inicia o runner (`CLAUDECODE`, o id da sessão, o effort) são
  removidas para as sessões headless, então uma execução iniciada num terminal e uma iniciada numa sessão são iguais.

## Limites

- A cópia é uma pasta que o Claude Code não marcou como confiável: ele ignora as regras `allow` do
  `.claude/settings.json` da cópia (o stderr diz isso). Com `bypassPermissions` elas não mudam nada; com outro
  `--permission-mode`, toda chamada que elas permitiriam vai para o aprovador.
- O modelo, os hooks e os settings do usuário (`~/.claude/`) valem para as sessões headless como para qualquer sessão.
- Os transcripts ficam em `~/.claude/projects/` depois que o lab é apagado; nada aqui os remove.
- O pedido de referência edita `scripts/caw-work.sh`, então o merge roda a suíte desse script: uma mudança em como essa
  suíte é selecionada ou rodada aparece na medida, que é o objetivo dela.
