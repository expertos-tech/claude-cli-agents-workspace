<!-- source: components/scripts/change-control/README.md sha256:18ae3e061adfff35ea61ff74af86f41411ed6aa0531f37558cc6b9a4e99bbf0e -->

# change-control

A partir do diff de uma mudança num repositório git, e só dele, diz sempre do mesmo jeito o que a mudança precisa. Um
chamador que o adota age conforme o que ele diz, não conforme o próprio julgamento do que a mudança precisa.

- Ele nomeia o tipo de cada arquivo alterado e os checks desse tipo (Markdown, código-fonte, configuração e os tipos que
  ninguém listou).
- Ele decide quais testes rodam, cada um com o porquê, e diz WRITE A TEST para um fonte alterado que nenhum teste cobre.
- Ele encontra onde cada acréscimo ou mudança é usado: os seus dependentes (seções citadas, pontos de chamada,
  importadores, leitores).
- Ele encontra o que a mudança quebrou: uma referência a um caminho, seção ou opção apagado ou renomeado.
- Ele encontra os conflitos a ler de uma regra nova ou alterada (as outras regras sobre o mesmo assunto) e de um script
  novo ou alterado (os outros scripts de mesmo nome ou que definem uma função que ele acrescenta).
- Ele roda antes de qualquer teste de uma mudança; antes do commit, quando algo mudou desde o último teste (uma mudança
  em que nenhum teste rodou); e uma vez antes de um merge, contra a branch base, para todo o trabalho da branch, de novo
  depois de resolvido um conflito de merge. Quando os testes de uma mudança e o build passam, essa mudança é commitada
  na hora, para o próximo trabalho começar de um estado verde commitado.
- Cada teste que ele nomeia roda sozinho, como uma execução parcial dos arquivos que retorna; nada do que ele diz faz de
  uma suíte inteira a única prova válida.

Como rodar: [./docs/guide/change-control.md](../../../../../components/scripts/docs/guide/change-control.md).

## O que contém

A sua entrada, `./change-control/change-control.py`, a linha de comando que um chamador roda pelo caminho, e atrás dela
um pacote Python, `change_control`, um módulo por responsabilidade ("Bibliotecas"). Só a biblioteca padrão. O pacote tem
uma pasta própria ao lado da entrada, `./change-control/change_control/`: o nome da pasta do componente tem um hífen,
que nenhum nome de pacote aceita, então a entrada põe a própria pasta no `sys.path` e importa `change_control` dali.

| Arquivo | O que é |
| --- | --- |
| `./change-control/change-control.py` | A entrada: o uso (`--help`), a leitura dos argumentos, o relatório impresso como texto ou JSON, os exit codes |
| `./change-control/change_control/` | As bibliotecas, um pacote Python, cada módulo usável sozinho ("Bibliotecas") |
| `./change-control/test-change-control.sh` | Os testes: cenários em repositórios descartáveis (`acme`, `billing-api`) |

## Bibliotecas

Cada módulo recebe como parâmetros aquilo em que trabalha (um repositório, um `tree.Tree`, as mudanças que
`changes.read_changes()` lê, um dict de config, as opções de uma execução como um namespace com os nomes da linha de
comando) e importa só os módulos acima dele nesta tabela, nunca a entrada. A sua docstring diz o que faz e como usá-lo
sozinho, com um exemplo.

| Módulo | O que faz | Funções principais |
| --- | --- | --- |
| `common` | A parada num erro (`change-control: <message>`, exit 2) e as chamadas do git | `die`, `git` |
| `patterns` | As expressões regulares do que uma linha nomeia: opções, nomes de arquivo, títulos entre aspas, code spans, negações, passos | `OPTION`, `FILE_TOKEN`, `QUOTED`, `CODE_SPAN`, `NEGATION`, `STEPS` |
| `kinds` | O tipo de um caminho (pelo nome, extensão e shebang) e os seus papéis: teste, fixture, instruções, manifesto, ci, histórico | `kind_of`, `roles_of`, `CODE_KINDS`, `CONFIG_KINDS`, `TEST_NAME` |
| `tree` | Um lado de uma mudança: a árvore de trabalho, ou a árvore de um commit lida dos objetos git sem checkout | `Tree` (`files`, `has`, `has_dir`, `read`, `grep`) |
| `code_lines` | O que são as linhas de um texto shell ou Python: prosa ou código, as condições sob as quais rodam, as opções e funções de que tratam | `prose_lines`, `enclosing_conditions`, `accepted_options`, `definitions`, `enclosing_functions`, `option_refs` |
| `changes` | As mudanças de um diff (árvore de trabalho, merge base ou um commit), cada uma com os textos, as linhas e as palavras alteradas | `read_changes`, `Change`, `parse_raw`, `parse_patch`, `word_changes` |
| `markdown` | A estrutura de um texto Markdown: títulos, as seções que contêm uma linha, passos, âncoras | `headings`, `chain`, `section_names`, `step_of`, `slug` |
| `references` | Caminhos e as referências a eles: o nome pelo qual um arquivo é citado, um nome como palavra inteira, uma citação resolvida | `unique_suffix`, `boundary`, `resolve`, `windows`, `writes_over` |
| `checks` | Os checks rodados num arquivo alterado (marcadores de conflito, JSON, TOML, Python, shell, links Markdown) e o comando de lint de cada tipo | `builtin_checks`, `markdown_links`, `lint_commands` |
| `runners` | O comando que roda um arquivo de teste, e o runner próprio de um pacote para os testes Python dele | `test_command`, `runner_of`, `stem_key` |
| `selection` | Os testes de que uma mudança precisa, cada um com o porquê; um fonte que nenhum teste cobre; as mudanças que não precisam de nenhum | `select_tests`, os seus passos `change_tests`, `naming_lines`, `naming_tests`, `config_tests`, `merge_only_runs`, `not_run` |
| `mentions` | Onde um caminho é citado, os caminhos nunca listados, as referências a um caminho apagado ou renomeado que já não resolvem | `mentions`, `excluded`, `history`, `gone_dependents` |
| `markdown_dependents` | Quem cita uma seção ou um passo alterado de um arquivo Markdown, quem o importa inteiro | `markdown_dependents` |
| `interface` | O que a mudança de um arquivo de código tocou, como quem o chama vê: opções, funções e escopo | `interface` |
| `code_dependents` | O código que roda ou importa um arquivo de código alterado, as chamadas de uma função alterada, os documentos que usam as opções dele | `code_dependents`, `go_import_path` |
| `config_dependents` | O código que lê um arquivo de configuração alterado, e as chaves dele acrescentadas, removidas ou alteradas | `config_dependents`, `changed_keys`, `parse_config` |
| `conflicts` | Os conflitos a ler de uma regra ou script novo ou alterado: os candidatos por assunto, nome e função | `conflicts`, `rule_conflicts`, `script_conflicts`, `rule_subjects` |
| `analysis` | Tudo o que o relatório contém, como dados simples: o que o comando imprime | `analyse` |
| `report` | O relatório como texto, numa ordem fixa, cada seção um passo próprio | `render`, `changes_lines`, `checks_lines`, `tests_lines`, `dependents_lines`, `broken_lines`, `closing_lines` |

Para usar um sozinho, ponha `./change-control/` no `sys.path` e importe o módulo: só os módulos de que precisa são
carregados, e nada roda no import. Uma função lê o git como lê sob a entrada, e não escreve nada:

```python
import sys
from argparse import Namespace

sys.path.insert(0, '/opt/scripts/change-control')  # the folder that holds ./change_control/
from change_control.analysis import analyse
from change_control.changes import read_changes
from change_control.conflicts import conflicts
from change_control.report import tests_lines

repo = '/srv/acme'  # the top folder of the repository
label, old, new, changes = read_changes(repo, Namespace(commit=None, base='origin/main'), {})
for change in changes:
    found = conflicts(change, new, {}, []) if change.status != 'D' else None
    if found:
        print(change.path, len(found['rows']), 'conflicts to read')
report = analyse(repo, Namespace(commit=None, base='origin/main', exclude=None), {})
print('\n'.join(tests_lines(report)))
```

Um módulo que chama o git para o processo com exit `2` numa falha do git, como a entrada faz (`common.die`, um
`SystemExit` que o chamador pode capturar). Copiado para outro lugar, o componente é a sua pasta: a entrada e
`./change_control/` juntos.

## Os seus requisitos

Os requisitos para os quais foi construído, cada um conferido contra o código e os testes.

1. Uma trava lógica: quem age sobre uma mudança age conforme o que ele diz, não conforme o próprio julgamento.
   Atendido: `NOTHING ELSE`.
2. O tipo de cada mudança e os checks da plataforma que rodam nela: Markdown, código-fonte, configuração e os tipos que
   ninguém listou. Atendido: `CHANGES` (tipo e papéis), `CHECKS` (os checks que roda, o comando de lint de cada tipo,
   `checks` de `--config`).
3. Quais testes rodam, devolvidos como instruções. Atendido: `TESTS`, cada um com o porquê, `WRITE A TEST`, o runner do
   próprio pacote.
4. Onde cada acréscimo ou mudança é usado: os dependentes. Atendido: `DEPENDENTS`.
5. Uma regra nova ou alterada: os conflitos com as outras regras; um script novo ou alterado: o mesmo. Atendido em
   parte: os conflitos a ler no fim de `DEPENDENTS`, os candidatos encontrados por assunto, nome e função ("Ainda não
   atendido").
6. Determinístico e preciso, para um modelo não esquecer nada nem testar mais do que precisa. Atendido: saída ordenada,
   sem relógio nem ambiente; o cenário `deterministic`.
7. Roda durante o trabalho, antes de qualquer teste e antes de um commit do que nenhum teste rodou, e diz o que testar.
   Atendido: o modo padrão, a árvore de trabalho contra `HEAD`; os momentos estão no `--help` e no fim do relatório.
8. Num merge roda primeiro, uma vez, contra a branch base, e de novo depois de resolvido um conflito. Atendido:
   `--base <ref>` e o check de marcadores de conflito.
9. A inteligência determinística de toda sessão, como uma IDE. Atendido como um programa que qualquer sessão chama com
   uma linha; nada nesta pasta o liga a uma sessão.
10. Construído sozinho, como um programa externo independente de qualquer workspace, provado cruzando mudanças reais de
    um repositório, como um único script. Atendido: uma entrada que o chamador roda pelo caminho, só a biblioteca
    padrão, a lógica no pacote ao lado, bibliotecas pequenas, cada uma usável sozinha ("Bibliotecas"); não atendido: a
    prova em mudanças reais não está registrada nesta pasta ("Ainda não atendido").
11. Os agentes são instruídos a chamá-lo com uma linha curta. Não atendido aqui: nenhuma regra do repositório que contém
    esta pasta manda um agente chamá-lo.

## Ainda não atendido

O que as regras de [./docs/architecture.md](../../../../../components/scripts/docs/architecture.md) e
[./docs/components.md](../../../../../components/scripts/docs/components.md) e os requisitos pedem e este componente
ainda não faz:

- Requisito 5: ele encontra os candidatos a conflito, não o conflito em si. Duas regras sobre o mesmo assunto são
  listadas, com uma marca quando uma linha nega e a outra não; se elas se contradizem, quem lê é uma pessoa ou um
  agente. Os conflitos de um script são só os de um nome de arquivo e de uma função de nível superior que ele
  acrescenta.
- Requisito 10: a prova dele em commits reais de um repositório (`--commit <rev>` ao longo de um intervalo de um
  histórico real, cada relatório conferido) não está registrada nesta pasta.
