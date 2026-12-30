<!-- source: workspace/tools/telemetry-relay/README.md sha256:618d28c44e74b6accfc9ae63d8999f73d0ddf66bdb909d9b045fd376644a2464 -->

# telemetry-relay

- [Qué es](#qué-es)
- [Cómo ejecutarlo](#cómo-ejecutarlo)
- [La pantalla](#la-pantalla)
- [Cómo probar](#cómo-probar)
- [Cómo desinstalar](#cómo-desinstalar)
- [Cómo hacer el deploy](#cómo-hacer-el-deploy)

## Qué es

Un servicio local de esta máquina, Linux o macOS, que recibe telemetría OTLP (traces, métricas y logs) y envía cada
ítem, tal como se recibió, a todos los destinos que listes: la herramienta `observability`, otro colector OTLP o un
endpoint OTLP de un servicio. Cada destino tiene su propia cola y su propia dead letter, guardadas en un archivo SQLite,
así que un destino lento o caído nunca retrasa a los demás, y lo recibido y aún no entregado sobrevive a un reinicio del
servicio o de la máquina.

Es un servicio en Go sin Docker. Por defecto escucha solo en el host de loopback, en sus propios puertos: OTLP/gRPC en
`127.0.0.1:24317` y OTLP/HTTP (protobuf o JSON) en `127.0.0.1:24318`; con `RELAY_ALLOWED_NETWORKS` definida, estos dos
también reciben de las máquinas de las redes que listes ("Cómo ejecutarlo", paso 5). La herramienta `observability`
conserva `4317` y `4318`, y puede ser uno de los destinos. Una fuente usa el relay solo cuando la apuntas a él. Se inicia
solo en cada inicio de sesión gráfica (`systemd --user` en Linux, un LaunchAgent en macOS). Una pantalla local en el
navegador, en `127.0.0.1:24319`, muestra las colas y la salud de cada destino y ejecuta las acciones sobre ellos y sobre
el servicio; la abre el launcher "Telemetry Relay" (el menú de aplicaciones en Linux; Aplicaciones, Spotlight y Launchpad
en macOS).

Lo que llega al relay se envía sin cambios: no se quita ningún campo, incluidos los datos personales (el e-mail de un
usuario, ids de cuenta, entradas de herramientas y comandos). Lista solo un destino que pueda recibirlo todo.

- Un ítem de una fuente gRPC o http/protobuf llega a un destino HTTP con los mismos bytes, y a un destino gRPC como el
  mismo mensaje, incluidos los campos que su versión de OTLP no conoce.
- Un ítem de una fuente http/json llega a un destino HTTP con el mismo JSON; un destino gRPC lo recibe convertido a
  protobuf, así que los campos JSON que OTLP no define no se llevan allí.
- Un ítem rechazado (conexión rechazada, un timeout, una respuesta de error) se queda a la cabeza de la cola de su
  destino y se envía de nuevo, tras una espera que se duplica desde `RELAY_RETRY_INITIAL` hasta `RELAY_RETRY_MAX`.
- Cuando un destino lleva rechazando durante `RELAY_DEAD_LETTER_AFTER` (5 minutos), cada ítem de su cola que esperó ese
  tiempo va a su dead letter, con la hora y el error del rechazo; los ítems llegados después tienen sus propios 5
  minutos. Un rechazo tras un éxito reinicia el tiempo, así que una cola larga no se aparca por un solo error, y un
  reinicio del servicio también lo reinicia.
- La dead letter no expira nunca: un ítem sale de ella solo con un replay, que lo devuelve al final de la cola y lo envía
  de nuevo durante otros 5 minutos, o con un descarte, que lo borra y no envía nada.
- La entrega es al menos una vez: un reinicio justo después de una entrega puede enviar ese ítem de nuevo.

## Cómo ejecutarlo

Requisitos: Linux con `systemd --user` y una sesión gráfica, o macOS con sus propias herramientas (`launchctl`,
`codesign`, `osacompile`, `sips`, `iconutil`, `plutil`); Go (la versión de `go.mod`) y `make`, que solo usa el build.
`make install` y `make uninstall` eligen el instalador del sistema según `uname -s`: `linux/` o `macos/`; cualquier otro
sistema se rechaza antes del build.

1. Los destinos, en la capa custom: copia `destinations.example.json` a
   `custom/config/telemetry-relay/destinations.json` y lista los tuyos. Cada uno tiene un `name` (letras minúsculas,
   dígitos y `-`), un `protocol` (`grpc` o `http`), un `endpoint` y, opcionalmente, `headers` y un `timeout` (por
   defecto `10s`). El endpoint es una URL base: OTLP/HTTP añade `/v1/traces`, `/v1/metrics` o `/v1/logs`; uno gRPC
   necesita su puerto y ninguna ruta. `http://` sin TLS solo se acepta para un host de loopback, o para una dirección IP
   de una red que listes en `RELAY_PLAINTEXT_NETWORKS` (paso 6), de modo que la telemetría cruza una red sin cifrar solo
   donde lo permites; cualquier otro host usa `https://`. Los campos desconocidos impiden el arranque.
2. Las credenciales: `/local-env tools/telemetry-relay` crea `custom/env/telemetry-relay.env` a partir de
   `.env.example`. El valor de un header nombra una credencial como `${VAR}`
   (`"Authorization": "Bearer ${BACKUP_OTLP_TOKEN}"`), y el archivo env contiene `BACKUP_OTLP_TOKEN=...`. Una variable
   sin definir impide el arranque, nunca un header vacío. El mismo archivo admite los ajustes `RELAY_*` opcionales que
   lista `.env.example`.
3. En la carpeta `tools/telemetry-relay`:

   ```bash
   make install
   ```

   Compila el binario en `~/.cache/telemetry-relay/bin` (esta carpeta es de solo lectura en un workspace instalado),
   luego `linux/install-relay.sh` lo instala en `~/.local/bin`, escribe la unit `telemetry-relay.service` con las rutas
   de la capa custom de este workspace, la habilita para cada inicio de sesión y la arranca. También instala el launcher
   de la pantalla: `~/.local/share/applications/telemetry-relay.desktop`, su icono y el script que ejecuta,
   `~/.local/bin/telemetry-relay-open`. Se niega a ejecutarse sin archivo de destinos y a sobrescribir una unit, un
   launcher o un open script que no escribió. Ejecutarlo de nuevo es seguro; después de cambiar los destinos o el archivo
   env, `systemctl --user restart telemetry-relay` los aplica.

   En macOS, `macos/install-relay.sh` instala el binario en `~/.local/bin` y lo firma ad hoc con el identificador estable
   `com.aiworkspace.telemetry-relay` (`codesign`), para que un permiso concedido a él sobreviva a una reinstalación.
   Escribe el LaunchAgent `~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`: ejecuta el binario en cada
   inicio de sesión, lo reinicia solo después de un fallo (`KeepAlive` ante una salida sin éxito, con 5 segundos de
   separación) y registra en `~/Library/Logs/telemetry-relay.log`. Su entorno tiene solo dos rutas, el archivo de
   destinos y el archivo env (`RELAY_DESTINATIONS_FILE`, `RELAY_ENV_FILE`): launchd no tiene archivo env, así que el
   propio servicio lee el archivo env al arrancar, lo lee, nunca lo ejecuta, y ninguna credencial ni ajuste entra en el
   plist. Construye la app `~/Applications/Telemetry Relay.app` con el icono del relay y la registra, y luego carga el
   LaunchAgent (`launchctl bootstrap`), que arranca el servicio. Se niega a ejecutarse sin archivo de destinos o con una
   herramienta ausente, y a sobrescribir un LaunchAgent o una app que no escribió. Después de cambiar los destinos o el
   archivo env, `launchctl kickstart -k gui/$(id -u)/com.aiworkspace.telemetry-relay` los aplica; la app lee
   `RELAY_UI_LISTEN` al instalarse, así que cambiarlo requiere `make install` de nuevo.

   En macOS, un servicio arrancado por launchd que envía a una dirección de la red local (paso 6) necesita el permiso de
   Red Local: System Settings > Privacy & Security > Local Network, activado para `telemetry-relay`. Sin él, los envíos
   fallan con `no route to host`, mientras la misma dirección responde desde una terminal. Después de activarlo,
   reinicia el servicio con el comando `kickstart -k` de arriba: el proceso en ejecución no lo toma. El identificador de
   firma conserva el permiso entre reinstalaciones.
4. Apunta una fuente al relay. Para Claude Code, en sus settings: `OTEL_EXPORTER_OTLP_PROTOCOL` `grpc` y
   `OTEL_EXPORTER_OTLP_ENDPOINT` `http://127.0.0.1:24317` (o `http/protobuf` y `http://127.0.0.1:24318`).
5. Opcional, para recibir de otras máquinas de la red local: en el archivo env, `RELAY_ALLOWED_NETWORKS` lista las redes
   autorizadas a enviar, como redes CIDR separadas por comas, IPv4 o IPv6 (`192.168.0.0/24` o
   `192.168.0.0/24,10.20.0.0/16`). Vacía, el valor por defecto, solo envía esta máquina, y `RELAY_GRPC_LISTEN` y
   `RELAY_HTTP_LISTEN` deben estar en `127.0.0.1`; una entrada que no sea una red CIDR impide el arranque. Definida, esos
   dos pueden escuchar en `0.0.0.0` (`RELAY_GRPC_LISTEN=0.0.0.0:24317`, `RELAY_HTTP_LISTEN=0.0.0.0:24318`), y cada
   conexión se comprueba a la entrada: la de esta máquina o de una red listada se atiende, cualquier otra se cierra antes
   de leer nada de ella, y el journal nombra el receiver y la dirección rechazada. La pantalla se queda en `127.0.0.1`,
   haya lista o no. Los receivers son OTLP simple, sin TLS ni autenticación, así que lista solo redes en las que
   confíes. Después de `systemctl --user restart telemetry-relay`, las otras máquinas apuntan a la dirección de esta
   máquina en la red local (`ip -4 addr` la muestra, p. ej. `192.168.0.10`): `OTEL_EXPORTER_OTLP_ENDPOINT`
   `http://192.168.0.10:24317` para `grpc`, o `http://192.168.0.10:24318` para `http/protobuf`; esta máquina conserva
   `127.0.0.1`. Un firewall de la máquina debe dejar entrar `24317` y `24318` desde esas redes.
6. Opcional, para enviar a otro relay de la red local, o a cualquier destino de una red en la que confíes sin TLS: en el
   archivo env, `RELAY_PLAINTEXT_NETWORKS` lista las redes donde un destino puede usar `http://` sin TLS, como redes CIDR
   separadas por comas, IPv4 o IPv6 (`192.168.0.112/32`, o `192.168.0.0/24`). Vacía, el valor por defecto, `http://` solo
   alcanza el host de loopback. Definida, un destino cuyo host es una dirección IP dentro de una de ellas admite `http://`
   (`http://192.168.0.112:24317` para el receiver gRPC de otro relay, `http://192.168.0.112:24318` para su OTLP/HTTP); un
   nombre de host nunca, ya que adónde resuelve puede cambiar después del arranque, y cualquier otro host se rechaza con
   `endpoint: http:// only for a loopback host or an IP address of RELAY_PLAINTEXT_NETWORKS; use
   https://`. Una entrada que no sea una red CIDR impide el arranque. La telemetría y los headers de esos destinos cruzan
   la red sin cifrar: lista solo redes en las que confíes, una sola dirección cuando puedas. Concierne solo a los
   destinos: lo que aceptan los receivers sigue siendo `RELAY_ALLOWED_NETWORKS` (paso 5). En macOS se aplica el permiso de
   Red Local del paso 3.

Las colas y las dead letters viven en `~/.local/state/telemetry-relay/relay.db` (`RELAY_STATE_DIR`), legible solo por ti.
El log va al journal en Linux (`journalctl --user -u telemetry-relay`) y a `~/Library/Logs/telemetry-relay.log` en macOS;
nombra cada rechazo y su error, cada paso a una dead letter, replay y descarte, y cada conexión rechazada por
`RELAY_ALLOWED_NETWORKS`, nunca la telemetría. Un destino quitado del archivo conserva sus ítems en cola y en dead
letter, nombrados en el log en cada arranque, hasta que vuelva.

## La pantalla

La pantalla es una página del propio servicio, en `http://127.0.0.1:24319/` (`RELAY_UI_LISTEN`, una dirección de
loopback). Muestra la identidad del proyecto, se actualiza cada 2 segundos y muestra:

- El servicio: en ejecución, y si arranca al iniciar sesión (on, off, o unknown cuando `systemctl --user`, o `launchctl`
  en macOS, no puede responder). Cuando la página no recibe respuesta, el servicio aparece como detenido.
- Cada destino, en el orden del archivo: su protocolo y host, su salud, los ítems en su cola y en su dead letter,
  enviados, fallidos y el último error con su hora.
  - Salud: `ok`, o `refusing` desde un intento rechazado hasta el siguiente ítem que acepte.
  - Sent: los ítems que el destino aceptó. Failed: los intentos rechazados, así que un ítem reenviado tres veces cuenta
    tres. Ambos cuentan desde que arrancó el servicio, en memoria, y empiezan de cero en cada arranque.
  - El último error es el texto del último rechazo, conservado después de que el destino vuelve a aceptar. La pantalla
    nunca muestra la telemetría, los headers ni las credenciales de un destino.

El área de ajustes ejecuta las acciones y muestra el resultado de cada una (`backup: 12 items replayed`) o su error:

- Por destino: Replay dead letter (de vuelta al final de su cola, enviados de nuevo), Discard dead letter (borrados, no
  se envía nada) y Clear queue (lo que espera en la cola se borra y nunca se envía; la dead letter se queda). Discard y
  Clear piden antes una confirmación en la página.
- El servicio: Stop the service, tras una confirmación. Se detiene limpiamente y no se reinicia solo; vuelve a arrancar
  en el siguiente inicio de sesión cuando el arranque al iniciar sesión está activado, o ahora con
  `systemctl --user start telemetry-relay`. Desactivar (o activar) el arranque al iniciar sesión ejecuta
  `systemctl --user disable` (o `enable`) sobre la unit; no detiene ni inicia el servicio en ejecución.
- En macOS las mismas acciones pasan por `launchctl`: Stop the service descarga el LaunchAgent
  (`launchctl bootout gui/<uid>/com.aiworkspace.telemetry-relay`), y el servicio se detiene limpiamente; vuelve a
  arrancar en el siguiente inicio de sesión cuando el arranque al iniciar sesión está activado, o ahora con
  `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.aiworkspace.telemetry-relay.plist`, el comando que muestra
  la página. El arranque al iniciar sesión es `launchctl disable` (o `enable`)
  `gui/<uid>/com.aiworkspace.telemetry-relay`, leído de vuelta con `launchctl print-disabled`. Con el arranque al iniciar
  sesión desactivado, launchd rechaza el bootstrap: ejecuta antes
  `launchctl enable gui/$(id -u)/com.aiworkspace.telemetry-relay`, que lo activa de nuevo.

Solo actúa la propia página de la pantalla. El servicio responde solo a los nombres de host `127.0.0.1:<port>` y
`localhost:<port>`, lo que detiene a un sitio que reasigna su nombre DNS al host de loopback, y una acción necesita un
`POST` con el `Origin` de la propia pantalla (`http://127.0.0.1:<port>` o `http://localhost:<port>`) y un cuerpo JSON.
Una página de otro sitio, una petición sin `Origin`, un enlace o un formulario se rechazan con 403 y no cambian nada; el
rechazo queda en el log con su ruta y motivo. La página no ejecuta ningún script inline, y ningún otro sitio puede
ponerla en un frame.

El launcher "Telemetry Relay" del menú de aplicaciones ejecuta `~/.local/bin/telemetry-relay-open`. Con el servicio en
ejecución, abre la pantalla en el navegador, en el `RELAY_UI_LISTEN` del archivo env cuando es una dirección
`127.0.0.1:<port>`, si no en la predeterminada. Con el servicio detenido, muestra una notificación del escritorio,
"Telemetry relay is stopped", con el comando que lo arranca: `systemctl --user start telemetry-relay`. Nunca arranca el
servicio por sí mismo. En macOS, la app "Telemetry Relay" hace lo mismo: si `launchctl print` muestra el servicio en
ejecución, abre la pantalla en el `RELAY_UI_LISTEN` del archivo env tal como estaba al instalar (una dirección
`127.0.0.1:<port>`, si no la predeterminada); detenido, muestra una notificación con el comando `launchctl bootstrap`
de arriba.

## Cómo probar

```bash
make check
```

Ejecuta `gofmt`, `go vet`, el build y las pruebas, parsea los scripts de `linux/` y `macos/` y ejecuta
`linux/test-launcher.sh`, `linux/test-install.sh` y `macos/test-install.sh`, todos en Linux o macOS. Las pruebas arrancan
los receivers y destinos falsos en puertos de loopback libres: cada destino recibe cada ítem con los mismos campos
(fuentes gRPC, http/protobuf y http/json), un destino que rechaza la conexión conserva sus ítems y no retrasa a los
demás, los ítems rechazados entran en su dead letter solo después del tiempo de dead letter, un replay los entrega cuando
el destino vuelve y un descarte no envía nada, y la cola y la dead letter sobreviven a un reinicio del servicio. Las
pruebas de las redes cargan `RELAY_ALLOWED_NETWORKS` (vacía, una lista, una entrada no válida, `0.0.0.0` con y sin ella,
la pantalla rechazada en `0.0.0.0` en ambos casos) y dan a cada receiver conexiones desde direcciones dadas: la de
`127.0.0.1` o de una red listada se atiende, la de fuera se cierra sin leer nada ni encolar nada, y el log la nombra. Las
pruebas de `RELAY_PLAINTEXT_NETWORKS` cargan destinos `http://` sin TLS: se aceptan una dirección IPv4 y una IPv6 dentro
de la lista, y sin lista, una dirección fuera de ella o un nombre de host se rechazan con el mensaje del paso 6; una
entrada no válida impide el arranque nombrando el ajuste, y la lista nunca abre los receivers. Las pruebas de
`RELAY_ENV_FILE` leen un archivo env con comentarios, comillas y una clave repetida hacia los ajustes y el `${VAR}` de
los headers, con el entorno prevaleciendo; un archivo ausente carga, y uno erróneo impide el arranque nombrando la
línea, nunca un valor.

Las pruebas de la pantalla la sirven en un puerto libre sobre un relay en ejecución: un destino que rechaza aparece como
refusing con su último error y su cuenta de fallos creciendo; replay, descarte y clear desde la pantalla, y un descarte o
un clear sin la confirmación rechazados sin cambiar nada; stop termina el servicio y desactivar el arranque al iniciar
sesión llama al control (un fake, nunca el systemd real), y la página muestra el comando de arranque que envía el
servicio; y cada rechazo del guard (otro origen, sin origen, otro nombre de host, otro content type, un `GET` sobre una
acción) responde 403 y no cambia nada. La prueba del launcher ejecuta el open script con `systemctl`, `xdg-open`,
`notify-send` y `gdbus` falsos y un archivo env temporal: en ejecución, abre la dirección de la pantalla; detenido,
muestra la notificación con el comando y no abre nada. La prueba del instalador ejecuta `install-relay.sh` y
`uninstall-relay.sh` con un home, carpetas XDG y workspace temporales, un binario falso y `systemctl` y
`update-desktop-database` falsos: la unit, el open script y el launcher reciben cada placeholder rellenado con las rutas
de ese workspace y la unit se habilita y reinicia; un archivo que no escribió se rechaza y se conserva, igual que una
ruta de workspace con un carácter prohibido o sin archivo de destinos, antes de escribir nada; el uninstall elimina lo
que escribió y conserva el resto.

El control de macOS se prueba con un runner falso en cualquier sistema: el arranque al iniciar sesión leído de
`launchctl print-disabled` en sus formas nueva y antigua (una label ausente es on), `enable` y `disable`, la detención que
descarga el LaunchAgent y luego termina el servicio incluso cuando `launchctl` falla, y la elección de los controles
según el sistema. La prueba del instalador de macOS (`macos/test-install.sh`) ejecuta `install-relay.sh` y
`uninstall-relay.sh` con un home y workspace temporales, un binario falso y `launchctl`, `codesign`, `osacompile`, `sips`,
`iconutil`, `plutil` y `lsregister` falsos que registran sus llamadas: el binario firmado con su identificador, el
LaunchAgent solo con las dos rutas en su entorno (nunca las credenciales del archivo env), escapado en XML, validado con
lint y cargado con `bootout`, `enable` y `bootstrap`; el script de la app con la dirección de la pantalla y el comando de
la notificación, su icono, firmada y registrada; un LaunchAgent o una app que no escribió rechazados y conservados, y
cada pieza ausente rechazada antes de escribir nada; el uninstall eliminando lo que escribió y conservando las colas, la
configuración y el log; y `make install` eligiendo `linux/` o `macos/` según el sistema, cualquier otro rechazado.

A mano, después de `make install`: `systemctl --user status telemetry-relay` lo muestra en ejecución, sin contenedor
(`docker ps` no lista nada suyo); tras reiniciar la máquina e iniciar sesión, está en ejecución de nuevo. El launcher del
menú de aplicaciones abre la pantalla; después de Stop the service en la pantalla, el launcher muestra la notificación, y
`systemctl --user start telemetry-relay` lo arranca de nuevo.

A mano en macOS, después de `make install`: `launchctl print gui/$(id -u)/com.aiworkspace.telemetry-relay` muestra
`state = running`, `codesign -dv ~/.local/bin/telemetry-relay` muestra `Identifier=com.aiworkspace.telemetry-relay`, y el
log se llena. "Telemetry Relay" está en Spotlight y Launchpad con el icono del relay y abre la pantalla; después de Stop
the service, muestra la notificación, y su comando arranca el servicio de nuevo.

## Cómo desinstalar

```bash
make uninstall
```

Detiene y deshabilita el servicio y elimina la unit, el binario y el launcher (el archivo desktop, su icono y el open
script); una unit, un launcher o un open script que no escribió se conserva y se nombra. Conserva las colas, las dead
letters y la configuración de la capa custom. En macOS descarga el LaunchAgent (`launchctl bootout`), elimina el registro
de la app y la borra, y elimina el LaunchAgent y el binario; un LaunchAgent o una app que no escribió se conserva y se
nombra, y el log `~/Library/Logs/telemetry-relay.log` también se queda.

## Cómo hacer el deploy

Solo local, en esta máquina: no hay nube, servidor ni costo. `make install` es el deployment.
