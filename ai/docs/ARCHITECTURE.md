# Architecture

## Design goal

The model is a language layer over trusted local tools and sources. It does not replace retrieval, routing, hazard modeling, or source verification.

## Answer path

1. nginx accepts a same-origin browser request at `/api/chat`.
2. The Python service searches the local SQLite FTS5 index.
3. It optionally asks the local Kiwix service for relevant archived articles.
4. It assigns stable source labels to the retrieved passages.
5. It sends the question, passages, recent conversation, active incident metadata, and any deterministic route output to Hailo's Ollama-compatible endpoint.
6. It returns the model answer, the source list, warnings, and optional route geometry.

The first alpha uses lexical FTS5 retrieval because it is transparent, deterministic, compact, and cheap to build on a Pi. A future hybrid index can add precomputed dense vectors, but it must preserve source citations and fit the storage/thermal budget.

## Content tiers

### Indexed documents

PDF, EPUB, HTML, Markdown, and plain-text files are fully extracted, chunked, and indexed in SQLite. Re-indexing uses a SHA-256 digest so unchanged documents are skipped.

### Kiwix archives

ZIM files keep their native Kiwix indexes. At question time, the local Kiwix bridge searches those archives, reads a small number of matching articles, and supplies selected text as model context. This avoids creating a second full-text copy of very large archives.

## Route path

Valhalla owns route computation. The model never fabricates road geometry.

- Coordinates come from map taps or explicit latitude/longitude pairs.
- Incident circles are geodesic polygons based on a user-supplied radius plus uncertainty buffer.
- The polygons are passed through Valhalla's `exclude_polygons` option.
- Road preferences use Valhalla costing options and response flags.
- Route geometry is drawn in MapLibre and the model may explain the returned maneuvers.

## Local service boundaries

- nginx: port 80 on the hotspot
- Python API: `127.0.0.1:8090`
- Hailo Ollama: `127.0.0.1:8000`
- Kiwix: `127.0.0.1:8080`
- Valhalla: `127.0.0.1:8002`

Only nginx should listen on the hotspot interface.
