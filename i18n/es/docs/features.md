<!-- source: docs/features.md sha256:e0c82ac41d88d8aff4bdda9abe33ad820096ceaea993b5dc1e6baaf7f7ccb37b -->

# Funcionalidades

[English](../../../docs/features.md) · [Português (Brasil)](../../pt-BR/docs/features.md) · Español

## Qué obtienes

- **Reglas** para el agente: una página que vale en toda sesión (`AGENTS.md`) y reglas por tema (git, seguridad,
  calidad, documentación, frontend, infraestructura, modelos, revisión), que se leen cuando el tema aparece.
- **Skills**: comandos de barra para el flujo diario (`/merge`, `/commit`, `/push`, `/validate`, `/draft-prompt`, `/new-request`,
  `/request`, `/rename-workspace`, `/profile`, `/pilot`, `/local-env`, `/run-tools`, `/normalize-projects`,
  `/import-workspace`, `/bug-report`, `/question`: toda pregunta que te hace el agente, construida con el modelo de su
  tipo).
- **Perfiles y agentes**: cada ejecución trabaja como el developer, el architect, el qa o el reviewer; el qa y el
  reviewer juzgan sin el contexto del trabajo y nunca lo cambian. Subagentes para requisitos, verificación,
  infraestructura, scripts, documentación e investigación, cada uno con su modelo y su effort.
- **Hooks** que retienen solo lo que nunca debe ocurrir sin ti: escrituras git fuera del gate, cambios en la nube,
  borrado de bases de datos, secretos en un commit. [Hooks que se ejecutan en tu máquina](hooks.md) los enumera todos.
- **Un gate de merge**: el trabajo ocurre en un clon dentro de `.work/clones/`, y `/merge` lo lleva a la rama `developer`
  del proyecto después de la suite de pruebas completa, las validaciones, un escaneo de secretos y una revisión contra
  tu pedido.
- **Una capa custom**: tu propio repositorio git privado en `custom/`, para tu empresa, tu nube, tu identidad visual,
  la lista de proyectos, los pedidos y las lecciones. Nunca entra en este repositorio.
- **Un guard de red de Docker**: Docker reparte direcciones de red que pueden chocar con las que usa tu máquina
  (router de casa, DNS, VPN) y dejarla sin internet, incluido el servicio de IA. El instalador define pools de
  direcciones seguros, una sesión revisa la red de la máquina al iniciar y ofrece la corrección, no se publica nada en
  Docker mientras dure un conflicto, y una sesión nunca cambia la red de la máquina.
- **Herramientas**: un Grafana local para la telemetría de Claude Code, una consola de contenedores (Docker CE en
  Linux, Colima en macOS), simuladores de login y de Safe Browsing, una consola de Azurite, un informe de uso y una
  alerta de modelo. Cada una tiene su README en `workspace/tools/`. `/run-tools` inicia las que marques, las
  herramientas de contenedores en un único proyecto compose, para que la consola de contenedores las muestre como un
  grupo.

## La capa custom

`custom/` es **tu** repositorio git privado, separado del producto, y el único lugar para lo que es tuyo: nombre y
grafía de la empresa, nube y tenant, identidad visual, la lista de tus proyectos, los pedidos escritos, las lecciones,
los `.env` completados (`custom/env/`, siempre ignorados por git) y el registro de prompts. El workspace funciona sin
ella y pregunta, cuando lo necesita, la nube, la identidad visual y la carpeta de cada proyecto. Nunca entra en un pull
request a este repositorio.
