package screen

import (
	"mime"
	"net"
	"net/http"
	"slices"
	"strconv"
	"strings"
)

// maxBodyBytes bounds the body of an action: the largest one is {"enabled": false}.
const maxBodyBytes = 4096

// contentSecurityPolicy allows only what the screen serves itself, with no inline script or style.
var contentSecurityPolicy = strings.Join([]string{
	"default-src 'self'",
	"script-src 'self'",
	"style-src 'self'",
	"img-src 'self'",
	"connect-src 'self'",
	"frame-ancestors 'none'",
	"base-uri 'none'",
	"form-action 'none'",
}, "; ")

// allowed returns the only Host values the screen answers, and the only Origin values it acts for.
func allowed(port int) (hosts, origins []string) {
	text := strconv.Itoa(port)
	hosts = []string{net.JoinHostPort("127.0.0.1", text), net.JoinHostPort("localhost", text)}
	for _, host := range hosts {
		origins = append(origins, "http://"+host)
	}
	return hosts, origins
}

// guard wraps every route with the browser defenses. The screen has no login: a page of any site reaches this
// port through the person's browser, so these checks are what stop DNS rebinding (the exact Host) and a request
// of another page (the exact Origin, which every action must carry, and a JSON body no HTML form can send).
// A refusal answers 403, changes nothing and logs the route pattern and the reason, never the body.
func (s *server) guard(mux *http.ServeMux) http.Handler {
	protection := http.NewCrossOriginProtection()
	protection.SetDenyHandler(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		s.refuse(w, mux, r, "cross_origin")
	}))
	inner := protection.Handler(mux)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		header := w.Header()
		header.Set("Content-Security-Policy", contentSecurityPolicy)
		header.Set("X-Content-Type-Options", "nosniff")
		header.Set("Referrer-Policy", "no-referrer")
		header.Set("X-Frame-Options", "DENY")
		header.Set("Cross-Origin-Resource-Policy", "same-origin")
		if !slices.Contains(s.hosts, r.Host) {
			s.refuse(w, mux, r, "host")
			return
		}
		if !isSafeMethod(r.Method) {
			if !slices.Contains(s.origins, r.Header.Get("Origin")) {
				s.refuse(w, mux, r, "origin")
				return
			}
			mediaType, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
			if err != nil || mediaType != "application/json" {
				s.refuse(w, mux, r, "content_type")
				return
			}
			r.Body = http.MaxBytesReader(w, r.Body, maxBodyBytes)
		}
		inner.ServeHTTP(w, r)
	})
}

// postOnly refuses every method but POST on an action, so a link or an image can never run it.
func (s *server) postOnly(next http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			s.Logger.Warn("screen request refused", "route", r.Pattern, "reason", "method")
			writeError(w, http.StatusForbidden, "forbidden")
			return
		}
		next(w, r)
	}
}

// refuse logs the route pattern and the reason, then answers 403.
func (s *server) refuse(w http.ResponseWriter, mux *http.ServeMux, r *http.Request, reason string) {
	_, pattern := mux.Handler(r)
	s.Logger.Warn("screen request refused", "route", pattern, "reason", reason)
	writeError(w, http.StatusForbidden, "forbidden")
}

// isSafeMethod tells the methods that never change state.
func isSafeMethod(method string) bool {
	return method == http.MethodGet || method == http.MethodHead || method == http.MethodOptions
}
