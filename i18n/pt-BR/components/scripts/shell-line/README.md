<!-- source: components/scripts/shell-line/README.md sha256:0d1c096608b4f5a066f4b96c5dc02ac35da5abe85717de0f8e97c56ac6679647 -->

# shell-line

O leitor de linha de comando: ele lê uma linha de shell, do jeito que um shell a dividiria, e diz cada comando que ela
roda, a pasta em que cada um roda, cada caminho que toca e se alcança algo remoto. Ele nunca roda a linha, nunca lê um
arquivo que a linha nomeia e nunca olha o disco: a linha, a pasta de onde roda e a pasta home são toda a sua entrada.

- Aspas e substituições: simples, duplas, `$'...'` e barras invertidas; os comandos de `$(...)`, crases, `<(...)` e
  `>(...)` são lidos como comandos próprios.
- Redirecionamentos, here-documents (o corpo é lido; um delimitador sem aspas roda as substituições do corpo) e
  here-strings, cujo texto não é caminho.
- Atribuições antes de um comando (o ambiente dele) ou sozinhas (as variáveis da linha).
- Comandos embrulhados: `env`, `sudo`, `timeout`, `xargs`, `uv run`... são removidos, então o comando que eles rodam é o
  lido; `env -C` e `sudo -D` movem a pasta dele.
- Texto lido de novo como comando: `bash -c`, `eval`, `su -c`, `watch`, um shell alimentado por um here-document e um
  arquivo que a linha escreve por um here-document e depois roda. Um texto que ele não consegue ler, ou um passado por
  pipe a um shell, é relatado como não lido.
- `cd`, `pushd` e `popd` movem a pasta dos comandos depois deles; um `cd` dentro de `( )` ou de um pipeline fica ali.
- Remoto: um comando que roda em outra máquina ou num contêiner (`ssh`, `docker exec`), ou que alcança um sistema remoto
  ou age fora da sua pasta pelo que é (`git push`, `git send-pack`, `git archive --remote`, `curl`, `npm publish`, uma
  instalação global), entre eles os programas do próprio git rodados pelo arquivo (`git-send-pack`).

O juiz de lugar do `./workbranch/` (`place.py`) carrega este mesmo arquivo como módulo, o seu parser de linha de comando
(`guard_bash`): `walk(line, cwd, shared)` e os helpers e constantes que ele lista. Com este arquivo no lugar do
stand-in `./workbranch/tests/standins/bash_guard.py`, todos os cenários do `./workbranch/` passam
(`bash ./workbranch/tests/test-real-components.sh`).

Como rodar: [./docs/guide/shell-line.md](../../../../../components/scripts/docs/guide/shell-line.md).

## O que contém

A sua entrada, `./shell-line/shell-line.py`, a linha de comando que um chamador roda pelo caminho e o módulo que o juiz
de lugar carrega, e atrás dela um pacote Python, `shell_line`, um módulo por responsabilidade ("Bibliotecas"). Só a
biblioteca padrão. O pacote tem uma pasta própria ao lado da entrada, `./shell-line/shell_line/`: o nome da pasta do
componente tem um hífen, que nenhum nome de pacote aceita, então a entrada põe a própria pasta no `sys.path` e importa
`shell_line` dali.

| Arquivo | O que é |
| --- | --- |
| `./shell-line/shell-line.py` | A entrada: o uso (`--help`), a leitura dos argumentos, o relatório impresso como texto ou JSON, os exit codes; carregada como módulo, ela responde com todo nome público que tinha quando era um arquivo só, cada um a partir do módulo que o contém agora |
| `./shell-line/shell_line/` | As bibliotecas, um pacote Python, cada módulo usável sozinho ("Bibliotecas") |
| `./shell-line/test-shell-line.sh` | Os testes: a linha de comando e o contrato do módulo, sobre linhas inventadas (`/srv/billing-api`) |

## Bibliotecas

Cada módulo recebe como parâmetros aquilo em que trabalha (uma linha, a pasta de onde roda, a pasta home que `~`
representa, o dict `shared` de uma leitura) e importa só os módulos acima dele nesta tabela, nunca a entrada. A sua
docstring diz o que faz e como usá-lo sozinho, com um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `contract` | As constantes que o juiz de lugar reutiliza: o que faz de uma palavra um texto, uma URL, os caracteres de um padrão, o orçamento de textos lidos de novo, os destinos que não são lugar, os wrappers que não consegue seguir, os comandos que apagam uma pasta inteira, um arquivo local de segredo | `TOKEN_SEPARATORS`, `URL`, `WILDCARDS`, `MAX_TEXTS`, `SAFE_TARGETS`, `UNCLEAR_WRAPPERS`, `WHOLE_CLONE`, `SECRET` |
| `grammar` | A gramática lida: os separadores e pipes, os redirecionamentos, as atribuições, as palavras reservadas que abrem e fecham um comando, os shells, os escapes de `$'...'` | `SEPARATORS`, `PIPES`, `REDIRECT`, `ASSIGNMENT`, `OPENERS`, `CLOSERS`, `SHELLS`, `WRITES`, `ANSI_C` |
| `operands` | As palavras de um comando que não são opção, e a primeira delas | `first_operand`, `plain_words` |
| `lexer` | Os tokens de um texto, como um shell o divide: palavras com as aspas removidas e as substituições lidas, separadores, redirecionamentos, here-documents com os corpos, here-strings, os padrões de um `case` | `tokens`, `Word` |
| `commands` | Os comandos simples de uma lista de tokens, em ordem, com os subshells em volta; a definição de uma função guarda o corpo | `split` |
| `wrappers` | Os wrappers e runners removidos antes de um comando (`env`, `sudo`, `timeout`, `xargs`, `uv run`...): as opções deles que recebem um valor, movem a pasta ou abrem um arquivo; a leitura das opções iniciais | `WRAPPERS`, `RUNNERS`, `_options` |
| `remote` | Se um comando roda em outra máquina ou num contêiner, ou alcança um sistema remoto ou age fora da sua pasta pelo que é, e por quê | `reach_reason`, `reaches_out`, `runs_elsewhere`, `git_reaches` |
| `walker` | Uma leitura de uma linha: uma entrada por comando, na ordem em que rodam, com pasta, redirecionamentos, ambiente, variáveis e wrappers; os textos lidos de novo como comandos; os arquivos que a linha escreve | `walk`, `shell_call`, `environment_home` |
| `stays` | Se uma palavra, um caminho ou a pasta aonde um `cd` leva fica num lugar, fora do seu `.git` (em qualquer caixa) e de um arquivo local de segredo; se um comando remove esse `.git` | `word_stays`, `path_stays`, `resolve_folder`, `removes_git`, `in_git`, `inside` |
| `report` | O relatório de uma linha como dados (o JSON da linha de comando) e como o texto que imprime; as palavras de um comando que podem nomear um caminho | `report`, `render`, `paths_of`, `describe` |

Para usar um sozinho, ponha `./shell-line/` no `sys.path` e importe o módulo: só os módulos de que precisa são
carregados e nada roda no import. Nenhum módulo roda um comando ou lê um arquivo; só o `stays` olha o disco, para
resolver links (`os.path.realpath`), como o juiz de lugar precisa:

```python
import sys

sys.path.insert(0, '/opt/scripts/shell-line')  # the folder that holds ./shell_line/
from shell_line.remote import reach_reason
from shell_line.report import render, report
from shell_line.stays import word_stays
from shell_line.walker import walk

shared = {'home': '/home/acme'}  # the folder ~ stands for; None: unknown
for entry in walk('cd src && git push origin HEAD > /tmp/out.txt', '/srv/billing-api', shared):
    print(entry['argv'], entry['folder'], reach_reason(entry['argv']))
print(word_stays('../secrets/.env', '/srv/billing-api/src', '/srv/billing-api', home=None))  # False
print(render(report('cat ~/.netrc', '/srv/billing-api', None)))
```

Uma linha que ele não consegue ler levanta `ValueError` em `walk`; `report` a transforma em `LINE: NOT READ`. Copiado
para outro lugar, o componente é a sua pasta: a entrada e `./shell_line/` juntos.

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) pedem e este componente ainda não faz:

- Carregado como módulo sem `home` em `shared` (ou sem o argumento `home` em `word_stays` e `resolve_folder`), `~`
  representa o `HOME` do ambiente. O `./workbranch/place.py` sempre o fornece (o `home` do seu perfil, `None` quando
  desconhecido); a linha de comando só tira o home de `--home`.
- O juiz de lugar o carrega como módulo, onde as regras pedem que um componente use outro pela entrada, com argumentos:
  o contrato de `guard_bash` no `./workbranch/` é o de um módulo. A linha de comando responde a mesma leitura com
  argumentos, para quando o `./workbranch/` a chamar assim.
- O que ele não lê: um script no disco que a linha roda (só um que a própria linha escreve por um here-document); texto
  que um comando monta quando roda (`$(...)` num caminho, uma variável); o corpo de uma função rodada depois pelo nome
  (os comandos dele são lidos onde é definida); um arquivo que a linha reescreve por um comando que não `cat` ou `tee`
  perde o texto só quando um comando posterior o nomeia pela mesma palavra, não por um padrão ou uma variável.
