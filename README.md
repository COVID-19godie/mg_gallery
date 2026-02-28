# Cyber Gallery V1

Cyber Gallery V1 prototype with:
- Next.js web UI (ceremony-driven gallery interactions)
- FastAPI backend (albums, uploads, layout, recommendations)
- RQ worker (async AI tagging + filter pipeline)
- Ollama runtime for VL classification
- MinIO + local filesystem dual-write storage
- MCP server exposing intelligent image tools
- Bookshelf-first UI with drag-to-import, context-menu management, and standalone darkroom page

## Quick Start

1. Copy env file:
```bash
cp .env.example .env
```

2. Start the stack:
```bash
docker compose up --build
```

3. (Optional) Pull vision models in Ollama container:
```bash
docker compose exec ollama ollama pull "$VL_PRIMARY_MODEL"   # default: qwen3-vl:4b
docker compose exec ollama ollama pull "$VL_FALLBACK_MODEL"
```

4. Open web app:
- http://localhost:3000

## Services
- `web`: Next.js 15 UI
- `api`: FastAPI HTTP API at `:8000`
- `worker`: RQ background processing
- `mcp-server`: MCP stdio server for image tools
- `redis`: job queue backend
- `minio`: object storage (console at `:9001`)
- `ollama`: local model runtime

## API Surface (V1)
- `POST /v1/albums`
- `PATCH /v1/albums/{albumId}`
- `GET /v1/albums/{albumId}`
- `POST /v1/albums/{albumId}/images:upload`
- `POST /v1/albums/{albumId}/layout:randomize`
- `GET /v1/albums/{albumId}/images`
- `GET /v1/images`
- `POST /v1/images:batch-move`
- `POST /v1/images:batch-favorite`
- `DELETE /v1/images:batch`
- `POST /v1/images:restore`
- `GET /v1/albums/{albumId}/recommendations`
- `POST /v1/images/{imageId}/frame`
- `POST /v1/albums/{albumId}/style:relock`
- `GET /v1/darkroom/queue`
- `POST /v1/darkroom/apply`
- `GET /v1/preferences/medium`
- `POST /v1/preferences/medium`
- `GET /v1/health/ai`

## MCP Tools
- `classify_image`
- `group_images`
- `suggest_album_style`
- `apply_consistent_filter`

## Notes
- V1 is single-user and local-first.
- AI failures are degraded but non-blocking.
- Object storage write failures are marked `degraded=true` and can be retried.
