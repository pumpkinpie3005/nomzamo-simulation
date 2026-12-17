# Demo guide

How to run the tool on your own computer and show it in about five minutes. All numbers below were measured on 17 December 2026 on a 2-core cloud machine; your laptop may be faster or slower.

## 1. Set up tonight (once)
1. `git checkout main && git pull`
2. `uv sync`
3. `cd frontend && npm install`

## 2. Start it (two terminals)
- Terminal 1, in the repo folder: `uv run uvicorn backend.app.api.server:create_default_app --factory --port 8000`
- Terminal 2: `cd frontend && npm run dev`
- Open http://localhost:5173 (use `localhost`, not `127.0.0.1`: the server only allows that address).
- Quick check: http://localhost:8000/health should show `{"status":"ok"...}`.
- Do not restart the server while a study runs. Running jobs live in memory and are lost.
- The map needs the internet for its background tiles. Without it the houses still show as dots.

## 3. Live demo (about 5 minutes, each run takes about 5 seconds)
Type these in; everything else stays at its starting value.

| Step | What to enter |
|---|---|
| 1 Community | Number of households **40**, days to simulate **30** |
| 2 Households | Name **Fridge and TV**, fridge **100**%, TV **100**%, move both sliders fully left (everyone alike) |
| 3 Network | Click "Use a sample village of 40 houses", tick **star**, **chain** and **tree** (not cluster) |
| 4 Prices | Network group, Bus voltage **12** |
| 5 Run | Name "Demo 12 V", Start the study, then "See the answer" |

Expected answer at 12 V: "None of the layouts you gave can be built with the cables in the catalogue." Each layout shows why (voltage collapses, cable too lossy). Upgrading each house on its own costs about R22,031 a year for the village.

Now go back to step 4, set Bus voltage **48**, run again as "Demo 48 V". Expected:
- "Linking does not pay: the best layout (star, copper 4 mm2 cable) costs R32,726 a year against R22,031 for upgrading each house on its own."
- Chain and tree still cannot be built. Each house needs about 153 W of panel and 515 Wh of battery.
- Hour-by-hour check: 40 of 40 houses meet the target (5.0% unmet), 0 houses worse off.
- "Make the Excel report" (about 6 s) and "Make the zip of every house" (about 4 s) both work for this size.

What to say: with placeholder prices, linking costs more because the cable (R10,696 a year) is worth more than the sharing saves. All houses here are the same kind, so there is little to share. The point is that the tool shows this, and shows that bus voltage decides whether a network can be built at all.

## 4. Prepared example (run it once tonight so it is in "Past runs")
Same settings as above but **400** households, **365** days, bus voltage **48**, name "Prepared: 400 houses, full year, 48 V". It took 48 s. Expected: star with aluminium 16 mm2, R811,385 a year linked against R387,392 each house alone; 400 of 400 houses meet the target; each house needs about 415 W of panel and 589 Wh of battery (winter decides the size).

Do not make the Excel report or the zip for this one live: the Excel took about 114 s (51 MB) and the zip about 133 s (73 MB).

Timings for the engine alone (a whole year, 8,760 hours, with trading): 400 houses 17 s and 49 MB, 2,000 houses 31 s and 61 MB, 10,000 houses 102 s and 114 MB.

## 5. Things that will go wrong if you try them live
- **The starting household kind** (15% fridge, 40% TV, sliders in the middle) is sized on the average house, so the hour-by-hour check reports that many houses miss the target (about 39% unmet in a 30-day test). The tool says so in its warnings. Use the settings above for the demo, or explain it: sizing uses the average house of each kind, the check uses every real house.
- **Two kinds of household with linking** (for example lights-only and fridge-and-TV): the linked sizing lets the lights-only houses shrink their panels to almost nothing because the pool should supply them, but in the hour-by-hour simulation no energy was traded, and the check reported up to 88% unmet. The linked sizing is too optimistic about trading. This is a real open problem (see PROGRESS, Open questions). Do not show it live unless you want to discuss it.
- **Cluster layout** needs a kind of household on every house; the sample village has none, so the run fails with a plain message.
- **12 V with 40 or more houses 30 m apart** cannot be built. That is a result, not a fault.
- The Network step shows blank map tiles without internet.
- Prices, cable table, converters and demand routines are placeholders. Say so before someone asks.

## 6. If it fails on the day
1. Refresh the page and run again (the server keeps saved runs in `data/history.db`, so "Past runs" still opens earlier answers).
2. If the server will not start, show the saved screenshots and the two slides.
3. The same steps can be done against a running server with `uv run python -m backend.app.api.smoke_check http://localhost:8000 http://localhost:5173`, which says in words what is wrong.
