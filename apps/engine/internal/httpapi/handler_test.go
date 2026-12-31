package httpapi

import (
	"net/http/httptest"
	"strings"
	"testing"
)

func TestEndpoints(t *testing.T) {
	for path, want := range map[string]string{"add": `{"value":100000}`, "multiply": `{"value":2500000000}`} {
		w := httptest.NewRecorder()
		req := httptest.NewRequestWithContext(t.Context(), "POST", "/v1/"+path, strings.NewReader(`{"a":50000,"b":50000}`))
		Router().ServeHTTP(w, req)
		if w.Code != 200 || strings.TrimSpace(w.Body.String()) != want {
			t.Fatal(path, w.Code, w.Body.String())
		}
	}
}

func TestOperands(t *testing.T) {
	for body, status := range map[string]int{
		`{"a":0,"b":0}`:          200,
		`{"a":0}`:                400,
		`{"a":null,"b":0}`:       400,
		`{"a":2147483648,"b":1}`: 400,
		`{`:                      400,
	} {
		for _, op := range []string{"add", "multiply"} {
			w := httptest.NewRecorder()
			req := httptest.NewRequestWithContext(t.Context(), "POST", "/v1/"+op, strings.NewReader(body))
			Router().ServeHTTP(w, req)
			if w.Code != status {
				t.Errorf("%s %s: got %d, want %d", op, body, w.Code, status)
			}
		}
	}
}
