# syntax=docker/dockerfile:1.7
# Candidate builder/runtime tags are versioned; digest pinning is a release gate.
FROM --platform=$BUILDPLATFORM golang:1.26.11-alpine AS build
ARG TARGETOS
ARG TARGETARCH
WORKDIR /src
COPY go.mod ./
COPY . .
RUN mkdir -p /out && CGO_ENABLED=0 GOOS=${TARGETOS:-linux} GOARCH=${TARGETARCH:-amd64} go build -trimpath -buildvcs=false -ldflags="-s -w -buildid=" -o /out/cda-gateway ./cmd/cda-gateway

FROM gcr.io/distroless/base-debian12:nonroot
COPY --from=build /out/cda-gateway /cda-gateway
USER 65532:65532
EXPOSE 8443
ENTRYPOINT ["/cda-gateway"]
