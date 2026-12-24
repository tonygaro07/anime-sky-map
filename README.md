# Anime sky map

A [Music-Map](https://www.music-map.com/) for anime. Type a title and similar anime float around it: the closer the name, the more alike they are.

Live page: https://tonygaro07.github.io/anime-sky-map/

A small personal, non-commercial project.

```mermaid
flowchart LR
  A[AniList API<br>4,000 titles] --> B[Merge sequels<br>2,415 series]
  B --> C[Themes<br>tag vectors, TF-IDF]
  B --> D[Story<br>synopsis embeddings]
  B --> E[Viewers<br>recommendation votes]
  C --> F[Weighted score<br>in the browser]
  D --> F
  E --> F
  F --> G[Map layout<br>labels never overlap]
```

## Run it

```bash
cd docs && python3 -m http.server 8000   # then open http://localhost:8000
```

Opening `index.html` by double-clicking won't work: the page fetches its data, so it needs a web server.

## Refresh the data

```bash
pip install numpy fastembed
python3 scripts/pull.py    # about 5 minutes, AniList limits the request rate
python3 scripts/build.py   # first run 10+ minutes (embeddings), then cached
```

Run both from the repo root. They write `docs/anime.json` and `docs/tags.json`.

| File | What it does |
|---|---|
| `scripts/pull.py` | Downloads titles, tags, synopses and recommendations from AniList |
| `scripts/build.py` | Merges franchises and computes the similarity vectors |
| `docs/index.html` | The whole app: search, scoring, layout, sliders |

Data: [AniList](https://anilist.co). Synopses are used to compute vectors only and are not stored in this repo.
