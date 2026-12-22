# Run Atlas on your own computer

One command takes a fresh clone to a cited answer. It is tested on every
change (the `quickstart` job in `.github/workflows/ci.yml`), and has to finish
in 15 minutes or less there.

## What you need

- **Docker** with Compose v2 ([Docker Desktop](https://docs.docker.com/get-docker/)
  on a Mac or Windows), running, with about 4 GB of memory and 6 GB of disk.
- **git, python3 and curl.** A Mac with git already has the other two.
- **A Gemini API key.** A free one is at
  [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Atlas
  sends your questions and documents to Gemini with it, and nowhere else.

## Start

```bash
git clone https://github.com/hulagerushikesh/atlas.git
cd atlas
scripts/quickstart.sh
```

It asks for your key once, keeps it in `.env` (readable only by you, never
committed), and then:

1. builds and starts Atlas, a local search database (Qdrant) and a cache
   (Redis) in Docker — the first build takes a few minutes;
2. downloads the DuckDB 2.0 manual (MIT licence, 226 pages, 1.4 MB);
3. indexes it with your key — a few rupees on a paid key, nothing on the free
   tier;
4. asks one question and prints the answer with its citations.

Then open **http://localhost:8000/app** and ask your own questions. Running
the command again skips whatever is already done.

## Cost and limits

Each question makes four to six model calls, about ₹0.20 on Gemini's paid
prices. `.env` sets `BUDGET_DAILY_USD=1`, so questions pause for the rest of
the day once Atlas estimates a dollar spent. Raise or remove it there.

## Your own documents

The DuckDB sheet is read-only. In the console, make a new sheet with **+**
and upload files there, or index a folder from the command line:

```bash
docker compose run --rm --no-deps \
  -v "$PWD/scripts:/app/scripts:ro" -v "$PWD/my-docs:/app/data/mine:ro" \
  atlas_api python scripts/ingest.py data/mine --namespace mine
```

Then pick the `mine` sheet in the console.

## Stop and remove

```bash
docker compose stop        # stop, keep the index
docker compose down -v     # remove the containers and the index
```

## When something goes wrong

- **"Docker is installed but not running"**: start Docker Desktop, wait for it
  to say it is running, run the command again.
- **The question fails**: check the key in `.env`, then read
  `docker compose logs atlas_api`.
- **Port 8000, 6333 or 6379 is taken**: stop whatever uses it, or set
  `API_PORT=8080` for Atlas's own port.

## What is not included

Sign-in, organisations, the Google Drive connector and the hosted site's spend
pools are off locally: everyone who can reach port 8000 is the owner. Do not
expose it to the internet as it is; [docs/deploy.md](deploy.md) covers the
hosted set-up.
