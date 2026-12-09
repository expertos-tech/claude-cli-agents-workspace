package receiver

import (
	"log/slog"
	"net"
	"net/netip"
)

// Restrict wraps the listener of a receiver so that it hands on only the connections from this machine (a loopback
// address) or from an address inside one of the allowed networks. Any other is closed as soon as it is accepted,
// before a byte of it is read, and the log names the receiver and the refused address, never data. A refusal
// never ends the server's Serve: Accept waits for the next allowed connection.
func Restrict(listener net.Listener, receiver string, allowed []netip.Prefix, logger *slog.Logger) net.Listener {
	return &restrictedListener{Listener: listener, receiver: receiver, allowed: allowed, logger: logger}
}

type restrictedListener struct {
	net.Listener
	receiver string
	allowed  []netip.Prefix
	logger   *slog.Logger
}

// Accept returns the next allowed connection, or the error of the listener.
func (l *restrictedListener) Accept() (net.Conn, error) {
	for {
		conn, err := l.Listener.Accept()
		if err != nil {
			return nil, err
		}
		if l.allows(conn.RemoteAddr()) {
			return conn, nil
		}
		_ = conn.Close()
		l.logger.Warn("connection refused: address not in RELAY_ALLOWED_NETWORKS", "receiver", l.receiver,
			"remote", addressText(conn.RemoteAddr()))
	}
}

// allows reports whether the remote address is a loopback one or inside an allowed network; an address that
// cannot be read is refused.
func (l *restrictedListener) allows(remote net.Addr) bool {
	addr, ok := remoteIP(remote)
	if !ok {
		return false
	}
	if addr.IsLoopback() {
		return true
	}
	for _, network := range l.allowed {
		if network.Contains(addr) {
			return true
		}
	}
	return false
}

// remoteIP reads the IP of a remote address, an IPv4-mapped IPv6 one as IPv4, with no zone.
func remoteIP(remote net.Addr) (netip.Addr, bool) {
	if remote == nil {
		return netip.Addr{}, false
	}
	var addr netip.Addr
	if tcp, ok := remote.(*net.TCPAddr); ok {
		addr = tcp.AddrPort().Addr()
	} else {
		addrPort, err := netip.ParseAddrPort(remote.String())
		if err != nil {
			return netip.Addr{}, false
		}
		addr = addrPort.Addr()
	}
	if !addr.IsValid() {
		return netip.Addr{}, false
	}
	return addr.Unmap().WithZone(""), true
}

// addressText is the remote address for the log.
func addressText(remote net.Addr) string {
	if remote == nil {
		return "unknown"
	}
	return remote.String()
}
