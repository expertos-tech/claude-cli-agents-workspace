# The binary is built outside this folder, which is read-only in an installed workspace.
GO ?= go
CACHE_HOME := $(or $(XDG_CACHE_HOME),$(HOME)/.cache)
BINARY ?= $(CACHE_HOME)/telemetry-relay/bin/telemetry-relay
# The installer of the system: linux/ (systemd --user) or macos/ (launchd); overridable, so the tests choose it.
UNAME_S ?= $(shell uname -s)
PLATFORM := $(if $(filter Linux,$(UNAME_S)),linux,$(if $(filter Darwin,$(UNAME_S)),macos))

.PHONY: build test check install uninstall platform

## build: compile the service
build:
	$(GO) build -trimpath -o $(BINARY) ./cmd/telemetry-relay

## test: run the tests of the service
test:
	$(GO) test -count=1 ./...

## check: format, vet, compile and test, then parse the scripts and test the launcher and the installers of Linux and macOS
check:
	@unformatted="$$(gofmt -l cmd internal)"; \
	if [ -n "$$unformatted" ]; then echo "gofmt: $$unformatted"; exit 1; fi
	$(GO) vet ./...
	$(GO) build ./...
	$(GO) test -count=1 ./...
	for script in linux/*.sh macos/*.sh; do bash -n "$$script" || exit 1; done
	bash linux/test-launcher.sh
	bash linux/test-install.sh
	bash macos/test-install.sh

# platform: stops on a system with no installer, before any build.
platform:
	$(if $(PLATFORM),,$(error no installer for $(UNAME_S): Linux and macOS (Darwin) only))

## install: build and install the binary and the service (systemd --user on Linux, a LaunchAgent on macOS) with the launcher of the screen, then start it
install: platform build
	RELAY_BINARY="$(BINARY)" bash $(PLATFORM)/install-relay.sh

## uninstall: stop the service and remove what install wrote, the launcher included; the queues and the configuration stay
uninstall: platform
	bash $(PLATFORM)/uninstall-relay.sh
