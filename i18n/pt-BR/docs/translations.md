<!-- source: docs/translations.md sha256:a370220029f7182d3deb2fa9c429713e319419d8d9f72f0c47b6c8f412f99055 -->

# Traduções

[English](../../../docs/translations.md) · Português (Brasil) · [Español](../../es/docs/translations.md)

Os documentos são escritos em inglês e traduzidos para dois idiomas: `pt-BR` e `es`. A regra é
`.claude/rules/docs.md`; as validações de `scripts/check.sh` a verificam.

## O que é traduzido

- o `README.md` da raiz e todo `README.md` do repositório, incluindo os do produto e os das ferramentas;
- as páginas do `docs/` da raiz;
- as páginas de `workspace/docs/`, exceto os registros de decisão (`workspace/docs/decisions/`);
- as páginas de `workspace/tools/*/docs/`.

## O que nunca é traduzido

Regras, skills, agentes, scripts e hooks, `CLAUDE.md`, `.claude/`, os arquivos de `maintainers/` que não são
READMEs, os changelogs e os registros de
decisão. Eles ficam em inglês.

## Onde fica uma tradução

`i18n/<locale>/<mesmo caminho do arquivo em inglês>`, com `<locale>` `pt-BR` ou `es`. A tradução de `docs/hooks.md` é
`i18n/pt-BR/docs/hooks.md` e `i18n/es/docs/hooks.md`. Mantenha a estrutura do arquivo em inglês. Código, caminhos,
comandos e os termos técnicos do mercado ficam em inglês.

## A linha de origem

A linha 1 de cada tradução é exatamente:

```text
<!-- source: <caminho a partir da raiz do repositório> sha256:<sha256 do arquivo em inglês> -->
```

Recalcule-a depois da última edição do arquivo em inglês (`sha256sum <caminho>`).

## Quando

As traduções são atualizadas uma vez por ciclo, por um agente com effort medium, para todas as pendentes
(`/caw-promote qa`). Entre promoções, uma mudança num documento em inglês deixa as traduções dele pendentes.

## Links de idioma

Logo abaixo do H1, cada documento traduzido fora de `workspace/` tem uma linha que leva às traduções (`English · Português (Brasil) ·
Español`); as traduções levam a mesma linha, apontando de volta. No `README.md` da raiz ela é centralizada, em HTML.

## Links numa tradução

Um link aponta para a tradução do mesmo idioma quando ela existe; senão, para o original em inglês, com um caminho
relativo à tradução.

## O check

As validações têm uma etapa `i18n`. Com `--i18n-pending`, o modo de todo merge em `developer`, ela lista cada tradução
ausente, desatualizada (o hash difere) ou órfã (cujo original em inglês não existe) como `pending:` e passa. Sem ele, o
modo estrito do `/caw-promote main`, cada uma delas faz as validações falharem.
