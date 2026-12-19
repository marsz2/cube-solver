# Cube Solver - photos to solution video

Upload 3 photos of a 3x3 Rubik's Cube. The app reads the stickers with a Claude vision model,
verifies the cube is valid (Kociemba solver), lets the user fix any misread sticker, then
animates the solution in 3D and records it to a downloadable video (in the browser).

## How it works
- `vision.py` - sends each photo to Claude (vision) and gets sticker colors as JSON.
- `cube.py` - works out each face's orientation (tries rotations until the cube is valid), validates and solves (`kociemba`).
- `app.py` - Flask API: `/api/read`, `/api/assemble`, `/api/solve`.
- `public/cubecore.js` - cube model for the animation. `public/app.js` - UI, three.js player, video recorder.
- Video is recorded client-side (canvas + MediaRecorder), so the server needs no ffmpeg and stays light.

Photo protocol (standard color scheme: white/yellow, green/blue, red/orange opposite):
1. White center on top, top-front-right corner: three faces visible.
2. Turn the cube 180 degrees (white still on top), same corner view.
3. Yellow-center face straight on.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # Windows: set ANTHROPIC_API_KEY=...
python app.py                            # http://127.0.0.1:5000
```

## Deploy
Push to GitHub first:
```bash
git init && git add . && git commit -m "Cube solver" && git branch -M main
git remote add origin https://github.com/<you>/<repo>.git && git push -u origin main
```
### Render (recommended)
New > Blueprint > pick the repo (uses `render.yaml`). Add env var `ANTHROPIC_API_KEY`. 
The build step pre-generates the solver tables. Free plan sleeps when idle (first request is slow).

### Vercel
Import the repo (Flask is detected from `app.py`), add `ANTHROPIC_API_KEY` in Project Settings > Environment Variables.
Notes: the kociemba package builds a C extension and writes lookup tables on first use into a read-only
filesystem on serverless, which may fail or be slow; if the first `/api/solve` errors, use Render.
Each photo is read in its own request (small, fast) to stay within serverless time limits.

## Production notes
- Your API key pays for every photo read. The built-in rate limit is per-instance and in-memory; add a real one (e.g. Upstash/Redis) or a passcode before sharing publicly.
- Set `ANTHROPIC_MODEL` to change the vision model.
