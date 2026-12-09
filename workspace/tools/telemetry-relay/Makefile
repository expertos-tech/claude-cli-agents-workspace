# The binary is built outside this folder, which is read-only in an installed workspace.
GO ?= go
CACHE_HOME := $(or $(XDG_CACHE_HOME),$(HOME)/.cache)
BINARY ?= $(CACHE_HOME)/telemetry-relay/bin/telemetry-relay

.PHONY: build test check install uninstall

## build: compile the service
build:
	$(GO) build -trimpath -o $(BINARY) ./cmd/telemetry-relay

## test: run the tests of the service
test:
	$(GO) test -count=1 ./...

## check: format, vet, compile and test, then parse the scripts and test the launcher and the installer
check:
	@unformatted="$$(gofmt -l cmd internal)"; \
	if [ -n "$$unformatted" ]; then echo "gofmt: $$unformatted"; exit 1; fi
	$(GO) vet ./...
	$(GO) build ./...
	$(GO) test -count=1 ./...
	for script in linux/*.sh; do bash -n "$$script" || exit 1; done
	bash linux/test-launcher.sh
	bash linux/test-install.sh

## install: build and install the binary, the systemd --user unit and the launcher, then start the service
install: build
	RELAY_BINARY="$(BINARY)" bash linux/install-relay.sh

## uninstall: stop the service and remove what install wrote, the launcher included; the queues and the configuration stay
uninstall:
	bash linux/uninstall-relay.sh
