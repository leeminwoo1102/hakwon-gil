# Hakwon-gil: the walk to the academy an AI recommended

Ask an AI assistant for a good art academy near home and it gives you names. It rarely says anything about the walk there, and almost never where the child has to cross the road. In the week of 2026-12-27, six AI services answered 175 "recommend an academy in this district" questions (measured by GenRank.com). Of those 1,049 answers, 2 mention a crosswalk, a traffic signal or a school zone.

Hakwon-gil (학원 가는 길, "the way to the academy") takes the names from those answers and shows the walk a primary-school child would make from the school gate to each one: where it crosses the riskiest blocks, and how many extra steps a detour around them costs. It is a static site on GitHub Pages, rebuilt by GitHub Actions when a new weekly measurement comes out.

![The first screen asks which of two ways is less risky. Picking one makes the risk cells rise on the map; scrolling walks the child down the street while a dot on the map keeps pace.](map.gif)

[Live site](https://leeminwoo1102.github.io/hakwon-gil/) · [29-second demo video](https://youtu.be/900wDhfNBiU) · [README in Korean](../README.md)

The site is in Korean. This page is for developers who want to see how it is built or reuse a part of it.

## Try it without reading Korean

1. Open the [home page](https://leeminwoo1102.github.io/hakwon-gil/). It asks which way is less risky. Click sign 1 or 2, on the map or on the street strip. The risk cells rise: red is the top 3% of the country, orange the top 7%.
2. Scroll. The child walks down the strip, the dot on the map follows, and the board under the strip counts down to the next risky stretch.
3. Open a school page, for example [Oma Elementary in Goyang](https://leeminwoo1102.github.io/hakwon-gil/s/S090001016/). Every dot is an academy within walking distance. A bigger dot was named by more of the six AI services this week. Click one.
4. Follow the same walk in [3D](https://leeminwoo1102.github.io/hakwon-gil/3d/?p=ec0ca847ac&s=S090001016). A desktop browser is best for this one.

Academy pages follow the weekly measurement. If an academy drops out of next week's answers, its page goes away and the address shows a notice instead.

![A school page: the gate, every academy an AI named within walking distance, the routes to them, and the stretches of each route that cross top-3% cells.](school-map.jpg)

## Parts you can lift

The code is MIT. These five pieces are the ones most likely to be useful somewhere else.

### 1. An asphalt-dark basemap for OpenFreeMap

[`docs/asphalt-style.json`](asphalt-style.json) is a MapLibre style with 8 layers and no sprite. The ground is asphalt grey, carriageways are one step lighter and widen with road class, buildings are outlines, and labels are the off-white of road paint. Anything you draw on top in signal yellow or red is the loudest thing on the map.

```js
const map = new maplibregl.Map({
  container: 'map',
  style: 'https://raw.githubusercontent.com/leeminwoo1102/hakwon-gil/main/docs/asphalt-style.json',
  center: [126.7653, 37.6792],
  zoom: 15.6
});
```

Copy the file into your project if you depend on it. Labels prefer `name:ko` and fall back to `name`; change the two `text-field` expressions for another language. The tiles are OpenFreeMap's (© OpenMapTiles, data © OpenStreetMap contributors), so keep the attribution control on.

The site does not read this file. The style is defined once, in `style()` in [`site/assets/app.js`](../site/assets/app.js), and `python tools/map_style.py` writes this copy from it (`--check` tells you if the copy is stale).

### 2. Grid cells that rise, a route, and a dot that walks it

Section 5 of [`site/assets/app.js`](../site/assets/app.js), exported as `HG.mapkit`. No framework and no build step.

- `cells()` turns 50 m grid cells into GeoJSON squares with a height and a colour per grade. They are stored as integer offsets from the academy's own cell, so the whole first-screen map fits in a 2 KB `data-` attribute and needs no data request.
- The `fill-extrusion` layer starts at height 0 and opacity 0, because the page is asking a question and the cells would give the answer away. When the reader answers, `setPaintProperty` eases the height up over 700 ms. Readers who ask for reduced motion get the final state at once.
- `along(pts, f)` returns the point a fraction `f` of the way along a route. The street strip emits an `hg:walk` event with that fraction as the reader scrolls, and the map moves one GeoJSON point.
- `cooperativeGestures: true`, so a phone still scrolls the page when a finger lands on the map.
- MapLibre GL JS is not committed. `vendor_map()` in [`site/render.py`](../site/render.py) downloads the pinned npm tarball at build time, checks its sha512 and ships it with the site. If that copy fails to load in the browser, the page falls back to a CDN. If the map cannot start at all, its box says so and the strip and tables keep working.
- On phones the map loads only when its box is about to scroll into view (home) or on the first touch or scroll (school page). The four screens measured by `tests/lighthouse_check.py` under phone conditions score 98 or 99 ([report](lighthouse-report.md)).

### 3. A route unrolled into a to-scale street strip

`paint(place, route)` in [`site/roadpaint.py`](../site/roadpaint.py) returns one route as a vertical SVG, plus the positions the page needs to move a marker along it. Standard library only.

It draws pavement joints every 5 m, red anti-skid surfacing over top-3% stretches, crosswalks, yellow footprints before crossings with no signal, and the fork where the detour really leaves the shortest way and rejoins it. One metre is 1.1 to 2 px. It would work for any route whose condition changes with distance: gradient on a trail, surface on a bike path.

### 4. A weekly API refresh with no server

The [`starter` branch](https://github.com/leeminwoo1102/hakwon-gil/tree/starter) holds four standard-library Python files and one workflow, cut loose from this service. Once a day it asks one question to learn the current measurement week. It re-reads everything only when the week has changed. If a read fails partway, it keeps last week's data and the page says so until the next run succeeds. A fake API and 15 checks come with it, so you can run it without a key.

It is written against the GenRank.com API and its README is in Korean, but the pattern (probe, compare, re-read, keep the old data on failure, wait for the new build to be live before checking it) fits any API that publishes on a schedule.

### 5. Phone-width checks that block a deploy

[`tests/mobile_check.py`](../tests/mobile_check.py) opens the built pages in Chromium at 390, 360 and 320 px. It exits non-zero, and the workflow does not deploy, if anything overflows sideways, a tap target is under 44 px, body text is under 16 px or any text under 13 px, or a character on screen is missing from the subset font.

More detail on 3 to 5, in Korean: [`docs/reuse.md`](reuse.md).

## How the numbers are made

| What | From | How it is used |
|---|---|---|
| Academy names | GenRank.com API v2, weekly: what Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-6 Luna, Google AI Overviews, Naver AI Tab and Naver AI Briefing answer to 175 questions across 56 districts | Only "how many of the six named this academy this week" and counts of words in the answers. Answer texts are not kept, apart from at most three short quoted sentences shown on the page. Each figure links back to its GenRank.com page |
| Where the academies are | Public store registry (Small Enterprise and Market Service) | A name is placed only if it matches one business in the district of the question. Ambiguous names are left out |
| Walking network | OpenStreetMap (ODbL) | Two routes per school gate and academy, up to 1.2 km: the shortest, and one that treats top-3% cells as 3× their length, top-7% cells as 2×, a crossing with no signal as 40 m, and a main road with no sidewalk as 2× |
| Risk grade | GROV, the author's research: a 50 m grid over South Korea, 3,098,375 cells, estimating how likely a cell is to be a pedestrian-crash hotspot | Only the grade (top 3%, 7%, 20%) is in this repository. A route is measured by sampling it every 12.5 m |

A detour is offered only when it is worth it (`worth()` in `pipeline/routes.py`): the top-3% stretch gets at least 10 m shorter or disappears without adding a crossing that has no signal; or the detour has fewer such crossings and its top-3% stretch is not 10 m longer; or, with those two about equal, it cuts at least 30 m of top-7% stretch.

What the week of 2026-12-27 showed:

- 2,970 of 4,581 walks (64.8%) cross a top-3% stretch. For half of those, 1,479 walks, a detour of 30 m (median) takes 85 m (median) off that stretch.
- The more AI services name the same academy, the more often its door is within 75 m of a top-3% cell: 41.0% when one service names it, 59.6% when four or more do. Across all 129,176 academies in the same districts and subjects it is 40.6%.
- 292 of the 1,049 answers mention a shuttle or vehicle. 2 mention a crosswalk, a signal or a school zone.

## Run it

```bash
pip install -r requirements.txt
SITE_URL=http://localhost:8000 python site/render.py && python view3d/assemble.py   # builds dist/ from the stored week; no API key needed
python -m http.server -d dist 8000
```

Reading a new week needs a GenRank.com API key in `.env` (`python pipeline/weekly.py`). The key is read from the environment only and never reaches the browser.

## Limits

- A risk grade is a model's estimate of relative rank, not a count of crashes. "Top 3%" means crashes were frequent in places like this one, not that one happened here.
- How often AI services name an academy is not a quality or popularity ranking. GenRank.com does not recommend or endorse any academy shown.
- The GROV model's raw scores, inputs and coefficients are not in this repository, and the 3D engine is shipped as a built bundle without its source.
- Time of day, weather, roadworks and parked cars are not in the data.

## Who made what

- Lee Minwoo (이민우), Hanbat National University: the idea, the GROV risk model and the GROV-3D engine, and collecting and checking the source data.
- The service code and copy, the demo video and this page were made with Claude (Anthropic), to the author's requirements.
- Basemap tiles: OpenFreeMap. Map library: MapLibre GL JS. Font: Gothic A1 (SIL OFL 1.1). School gates: Ministry of the Interior and Safety location database.
- Entry in the GenRank.com Dev and Video Contest 2027, dev track.

If a piece of this saved you time, a ★ on the repository helps the next person find it. Issues are welcome in English or Korean.
