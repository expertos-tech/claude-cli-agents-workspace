<!-- source: workspace/scripts/performance/README.md sha256:612b612662a6b309bbede0b41d3e5ea4e4566322972deea2534d2a2e2bf49227 -->

# performance

Mede como o workspace se comporta nas sessões reais: quanto do trabalho do Claude vai para o processo do workspace, quanto para validação e gate, quantas perguntas chegam a você, quanto contexto cada sessão carrega e quanto tempo leva até a primeira edição.

## Como rodar

Precisa da stack de observabilidade no ar. Sem ela o script recusa, com o comando que a sobe:

```bash
bash scripts/run-tools.sh up observability   # or /run-tools in a session
python3 -I -B scripts/performance/measure.py --name after-the-gate
```

- Grava `custom/performance/<yyyy-mm-dd>-<name>.md` (nome padrão: `measurement`). Sem `custom/`, passe `--out <folder>`.
- O período começa onde a medição anterior terminou. `--since <date>` escolhe outro início; `--all` mede tudo o que os transcripts ainda guardam.
- O relatório compara com a medição anterior e põe lado a lado as últimas cinco (`--compare <n>` muda o número).
- **Por projeto:** linhas entregues por hora de trabalho do agente, em código e em documentação, com o total do período e a taxa anterior de cada projeto. As horas vêm dos turnos das sessões, cada pedido atribuído ao projeto que as ferramentas dele mais tocaram (`projects/<project>`, um clone em `.work/clones/`); as linhas vêm dos commits de agente (`[#automatic-agent-commit]`) dos repositórios de `projects/`, sem arquivos gerados (lock, build, imagens, fontes). Com menos de meia hora num projeto, a taxa fica em branco. Sem `git` na máquina, a seção diz isso e o resto do relatório sai igual.
- Os números de cada relatório vão nele mesmo, num comentário `performance-data`, e é dali que a próxima medição compara.

## O que lê

- Os transcripts das sessões abertas na raiz do workspace (`~/.claude/projects/<root>/*.jsonl`), só a sessão principal; subagentes ficam de fora.
- Só agregados saem do script: nenhum texto de prompt, nenhum conteúdo de arquivo.
- O formato dos transcripts é interno do Claude Code e pode mudar entre versões. Os transcripts são apagados depois de `cleanupPeriodDays` (30 dias por padrão): meça antes disso.
- A classificação de cada tool call é heurística (`classify` e `SCRIPT_CATEGORY` em `measure.py`). Quando um script do workspace muda de nome ou de papel, atualize ali.

## Como testar

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_performance.py'
```

## Para onde vai o tempo de um pedido (`request-time.py`)

Diz, por sessão de pedido e no total, para onde o tempo vai: o modelo principal, a espera por subagentes, provas (testes, lint, o gate), git, leitura. Também conta as execuções de prova que se repetiram sem nada mudado. Não precisa de stack: só lê os transcripts e imprime.

```bash
python3 -I -B scripts/performance/request-time.py                                # the last 12 request sessions
python3 -I -B scripts/performance/request-time.py --since 2026-11-01 --json tmp/request-time.json
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d             # one session, each subagent listed
python3 -I -B scripts/performance/request-time.py --session 1a2b3c4d --from 2026-12-22T02:58:03Z --to 2026-12-22T04:41
python3 -I -B scripts/performance/request-time.py --root <another workspace> --all
```

- **Quais sessões:** as que rodaram `/request` (aqui ou num clone de trabalho), com cinco minutos ativos ou mais (`--min-active <seconds>`). `--last <n>` (padrão 12), `--since <date>` e `--until <date>` (UTC, `YYYY-MM-DD[THH:MM]`) escolhem o período; `--all` pega todas as guardadas e também as sessões que só rodaram `/merge`; `--session <id>` pega uma sessão, o que quer que ela tenha rodado.
- **Um pedido de uma sessão longa:** `--from <time>` e `--to <time>`, com `--session` (UTC, `YYYY-MM-DD[THH:MM[:SS]][Z]`, então um horário do `history` do pedido no índice serve como está), contam só o que aconteceu dentro daquela janela: os registros da thread principal e de cada subagente dentro dela, uma chamada Bash iniciada dentro dela (cortada no fim dela), os subagentes com um registro dentro dela. O pedido e os merges são os comandos digitados dentro dela; sem janela, a sessão inteira como antes.
- **Quais transcripts:** as sessões abertas na raiz dada por `--root` (padrão: este workspace) e nos clones de trabalho dele (`.work/clones/<work>/<repo>`, e `tmp/work/<work>/<repo>` nos transcripts guardados de antes), cada uma com os seus subagentes (`<session>/subagents/`). `--transcripts <folder>` lê uma única pasta de transcripts em vez disso.
- **Por sessão:** a duração e o tempo ativo (a duração menos a espera por você: prompts, perguntas, permissão); na thread principal, o tempo do modelo, das chamadas Bash dele por classe e da espera por subagentes e provas em segundo plano; as execuções de prova de toda thread, o tempo com uma prova rodando, as suítes completas fora e dentro da fase de merge, e as execuções de suíte repetidas sem nenhuma edição na thread desde a última execução da mesma suíte; os subagentes com tempo ativo, execuções de prova e tempo de prova.
- **No total:** a mesma linha, depois os baldes da thread principal e das threads de subagentes, as chamadas Bash por classe, as execuções de prova por tipo (full, suite, lint, e2e), as repetições pelo que foi editado no meio, as suítes mais rodadas e os subagentes por tipo, modelo e effort.
- `--json <file>` grava os mesmos agregados, por sessão e no total, para comparar antes e depois de uma mudança de regras.
- Só agregados saem do script: nenhum texto de prompt, nenhum conteúdo de arquivo, nenhum texto de comando. Uma prova é nomeada pelo nome base do seu script (`aiwp-gate.sh`, `test_invoice.py`) ou pela ferramenta (`pytest`, `npm-test`); uma sessão pelo id dela (os oito primeiros caracteres no texto) e o nome do arquivo de pedido ou da pasta de trabalho; uma pasta de transcripts pelo caminho dela a partir da raiz.
- As classes de comandos (prova, git, leitura, outros), os tipos de prova e os comandos que abrem cada fase são uma tabela no topo de `request-time.py` (`COMMAND_CLASSES`, `PHASES`). Ele conhece as provas de um workspace (`scripts/aiwp-gate.sh`, `aiwp-cmds.sh gate`, `scripts/validate.sh`, `pytest`, `npm test`, `go test`, `mvn test`...) e do repositório do próprio workspace (`scripts/check.sh`, `tests/test-*.sh`, uma instalação de teste). Um projeto com outro comando de teste: acrescente-o ali.
- O método (como cada intervalo entre dois registros de uma thread vai para um balde) está na docstring no topo do script. Códigos de saída: `0` o relatório foi impresso, `1` nenhuma sessão casa, `2` erro de uso.

```bash
cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_request_time.py'
```
