package httpapi

import (
	"context"
	"net/http"

	"pipeline/engine/internal/domain"
	api "pipeline/engine/internal/httpapi/generated"
)

type handler struct{}

func (handler) Add(_ context.Context, req api.AddRequestObject) (api.AddResponseObject, error) {
	if req.Body.A == nil || req.Body.B == nil {
		return api.Add400Response{}, nil
	}
	return api.Add200JSONResponse{Value: domain.Add(*req.Body.A, *req.Body.B)}, nil
}

func (handler) Multiply(_ context.Context, req api.MultiplyRequestObject) (api.MultiplyResponseObject, error) {
	if req.Body.A == nil || req.Body.B == nil {
		return api.Multiply400Response{}, nil
	}
	return api.Multiply200JSONResponse{Value: domain.Multiply(*req.Body.A, *req.Body.B)}, nil
}

func Router() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusNoContent) })
	mux.Handle("/", http.MaxBytesHandler(api.Handler(api.NewStrictHandler(handler{}, nil)), 4096))
	return mux
}
