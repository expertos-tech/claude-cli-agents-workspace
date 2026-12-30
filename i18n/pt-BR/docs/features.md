<!-- source: docs/features.md sha256:e0c82ac41d88d8aff4bdda9abe33ad820096ceaea993b5dc1e6baaf7f7ccb37b -->

# Funcionalidades

[English](../../../docs/features.md) · Português (Brasil) · [Español](../../es/docs/features.md)

## O que você recebe

- **Regras** para o agente: uma página que vale em toda sessão (`AGENTS.md`) e regras por assunto (git, segurança,
  qualidade, documentação, frontend, infraestrutura, modelos, revisão), lidas quando o assunto aparece.
- **Skills**: comandos de barra para o fluxo do dia a dia (`/merge`, `/commit`, `/push`, `/validate`, `/draft-prompt`, `/new-request`,
  `/request`, `/rename-workspace`, `/profile`, `/pilot`, `/local-env`, `/run-tools`, `/normalize-projects`,
  `/import-workspace`, `/bug-report`, `/question`: toda pergunta que o agente faz a você, montada no modelo do seu tipo).
- **Perfis e agentes**: cada execução trabalha como o developer, o architect, o qa ou o reviewer; o qa e o
  reviewer julgam sem o contexto do trabalho e nunca o alteram. Subagentes para requisitos, verificação,
  infraestrutura, scripts, documentação e pesquisa, cada um com o seu modelo e o seu effort.
- **Hooks** que guardam só o que nunca pode acontecer sem você: escrita git fora do gate, mudança na nuvem, apagar
  banco de dados, segredo num commit. [Hooks que rodam na sua máquina](hooks.md) lista todos.
- **Um gate de merge**: o trabalho acontece num clone em `.work/clones/`, e o `/merge` o leva para a branch `developer` do
  projeto depois da suíte de testes inteira, das validações, de uma varredura de segredos e de uma revisão contra o seu
  pedido.
- **Uma camada custom**: o seu próprio repositório git privado em `custom/`, para a sua empresa, a nuvem, a identidade
  visual, a lista de projetos, os pedidos e as lições. Ela nunca entra neste repositório.
- **Um guard de rede do Docker**: o Docker distribui endereços de rede que podem colidir com os que a sua máquina usa
  (roteador de casa, DNS, VPN) e cortá-la da internet, inclusive do serviço de IA. O instalador define pools de
  endereços seguros, uma sessão verifica a rede da máquina ao iniciar e oferece a correção, nada é publicado no Docker
  enquanto durar um conflito, e uma sessão nunca muda a rede da máquina.
- **Ferramentas**: um Grafana local para a telemetria do Claude Code, um console de contêineres (Docker CE no Linux,
  Colima no macOS), simuladores de login e de Safe Browsing, um console do Azurite, um relatório de uso e um alerta de
  modelo. Cada uma tem o seu README em `workspace/tools/`. O `/run-tools` inicia as que você marcar, as ferramentas de
  contêiner num único projeto compose, para que o console de contêineres as mostre como um grupo.

## A camada custom

O `custom/` é o **seu** repositório git privado, separado do produto, e o único lugar para o que é seu: nome e grafia da
empresa, nuvem e tenant, identidade visual, a lista dos seus projetos, os pedidos escritos, as lições, os `.env`
preenchidos (`custom/env/`, sempre ignorados pelo git) e o registro de prompts. O workspace funciona sem ela e pergunta,
quando precisa, a nuvem, a identidade visual e a pasta de cada projeto. Ela nunca entra num pull request para este
repositório.
