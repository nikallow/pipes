ARG GO_VERSION=1.27.5
FROM golang:${GO_VERSION}-alpine3.25 AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod go mod download
COPY cmd ./cmd
COPY internal ./internal
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 go build -mod=readonly -trimpath -ldflags="-s -w" -o /engine ./cmd/engine

FROM alpine:3.25.1
# Upgrade vulnerable BusyBox packages until the base image includes the security fix
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client \
    && apk add --no-cache ca-certificates=20261020-r0 tzdata=2026f-r0
COPY --from=build /engine /usr/local/bin/engine
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=5s --timeout=3s --retries=6 CMD ["wget","-q","-O","/dev/null","http://127.0.0.1:8080/health"]
ENTRYPOINT ["/usr/local/bin/engine"]
