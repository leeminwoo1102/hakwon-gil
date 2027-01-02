# Hakwon-gil: the safer walk to the academy an AI recommended

In Korea many primary-school children walk from school to a private academy (hakwon) in the afternoon, while both parents are still at work. Ask an AI assistant for a good art academy near home and it gives you names. It says almost nothing about the walk. In the week of 2026-12-27, six AI services answered 175 "recommend an academy in this district" questions (measured by GenRank.com). Of those 1,049 answers, 2 mention a crosswalk, a traffic signal or a school zone.

Hakwon-gil (학원 가는 길, "the way to the academy") takes the names from those answers and compares two routes from the school gate to each one: the shortest, and a safer one that stays off the blocks where pedestrian crashes are most likely. A few more metres are often enough. In the example on the first screen the shortest route is 431 m and runs 103 m through high-risk blocks. The safer route is 441 m and runs through none.

Maps show a street from above. Here, at a crossing with no signal, the phone becomes the child's eyes. From an adult's eye height (150 cm) you can see a van coming over the roof of a parked car. Lower the phone to a first-grader's eye height (110 cm) and the van is gone. It is still coming. A child of 122 cm sees it only when it is 10 m away, which at 30 km/h leaves 1.2 seconds. You can measure this on yourself: the van drives at you at 30 km/h, you tap the screen the moment you see it, once from each height.

It is a static site on GitHub Pages, rebuilt by GitHub Actions when a new weekly measurement comes out.

![The first screen on a desktop: a search box and the two routes compared on the left, and on the right a Blender model of the real neighbourhood. 50 m risk cells stand on it in red and orange. The shortest route runs through the red cells; the safer one goes around them.](desk.jpg)

[Live site](https://leeminwoo1102.github.io/hakwon-gil/) · [30-second demo video](https://youtu.be/7ePaJnXef9U) · [44-second film of every feature](https://youtu.be/J6qZOIcI5HY) · [README in Korean](../README.md)

The site is in Korean. This page is for developers who want to see how it is built or reuse a part of it.

## Try it without reading Korean

1. Open the [home page](https://leeminwoo1102.github.io/hakwon-gil/). The model is a real neighbourhood in Ilsan, built in Blender from OpenStreetMap. Red cells are the top 3% of the country for pedestrian-crash risk, orange the top 7%. Two routes run from the school gate to an academy the AIs recommended: the shortest (431 m, grey and red) and the safer one (441 m, green). Click a route in the comparison on the left and the model follows.
2. Press the small picture on the model or the green button ("아이 눈높이로 걸어 보기", walk it at your child's eye height). You are now standing at the school gate with your eyes at a first-grader's height, 110 cm. The slider on the start screen changes it to your own child's height. The roads, signals and building shapes are the real ones from OpenStreetMap; façades, trees and cars are made in Blender and are not real, and the start screen says so. Red translucent walls stand around the top-3% cells, so you can see a high-risk stretch before you reach it. On a phone, walk on the spot to move, and turn your body or swipe sideways to look around. The phone vibrates when the route enters a high-risk stretch. The small map switches to a view from above. At a crossing with no signal you have to stop. Look left: over the parked car you can see a van coming. Lower the phone and it disappears behind the car. "이 장면 공유하기" (share this view) turns that moment into a picture, the adult's view above the child's, ready to send to the family. School and academy names are left off the picture. Take one step out, wait until it has stopped, look right, and cross. On a desktop, the space bar walks, the left and right arrow keys look, and the down arrow lowers your eyes.
3. Close it and scroll. The same model goes through four steps and shows where the safer route comes from: the academies an AI named (GenRank.com API), their real locations and the walking network (public data and OpenStreetMap), the risk grade of every 50 m cell, and the two routes. Each step starts with the source of its data.
4. Keep scrolling. Next comes the crossing from step 2: as you scroll, your eye height goes down from 150 cm to 110 cm. Set your child's height with the slider, then press "직접 확인하기" (try it yourself) and tap or press the space bar as soon as you see the van. The page shows the two times side by side. "운전자 눈" (the driver's eyes) puts you in the van instead: drive toward the same crossing at 30 km/h and tap as soon as you can see the child, who has been standing there all along ([open it directly](https://leeminwoo1102.github.io/hakwon-gil/#driver)). "10m 비우면" (if the last 10 m were kept clear) slides the parked cars back to the legal distance, and the van that was hidden comes into view: 3.8 seconds before it reaches a first-grader instead of 1.2 ([open it directly](https://leeminwoo1102.github.io/hakwon-gil/#10m)). Every academy page has the same view ("아이 눈으로 보기") for each crossing with no signal on that child's own route, with the real buildings around it. Below the scene are the reasons for picking the safer route (when children are hit, where, and how rarely an AI mentions the walk), and all 4,581 shortest routes of the week drawn from one school gate. The red parts are the top-3% stretches.
5. Open a school page, for example [Oma Elementary in Goyang](https://leeminwoo1102.github.io/hakwon-gil/s/S090001016/). Every dot is an academy within walking distance. A bigger dot was named by more of the six AI services this week. Click one.
6. Follow the same walk in [3D](https://leeminwoo1102.github.io/hakwon-gil/3d/?p=41d23179eb&s=S090001016). A desktop browser is best for this one.

Academy pages follow the weekly measurement. If an academy drops out of next week's answers, its page goes away and the address shows a notice instead.

![A school page: the gate, every academy an AI named within walking distance, the routes to them, and the stretches of each route that cross top-3% cells.](school-map.jpg)

## Parts you can lift

The code is MIT. These nine pieces are the ones most likely to be useful somewhere else.

### 1. A light paper-model style for OpenFreeMap

![The same style file in four places: Ilsan and Seoul in Korea, Manhattan, and Paris](light-model-style.jpg)

[`docs/light-model-style.json`](light-model-style.json) is a MapLibre style with no sprite. The ground is a light grey, carriageways are white and widen with road class, parks are green, and buildings stand up in white like an architect's model. Anything you draw on it in a strong colour is the loudest thing on the map.

```js
const map = new maplibregl.Map({
  container: 'map',
  style: 'https://raw.githubusercontent.com/leeminwoo1102/hakwon-gil/main/docs/light-model-style.json',
  center: [126.7653, 37.6792],
  zoom: 15.7,
  pitch: 52,
  bearing: 20
});
```

- Buildings stand at 0.4 of `render_height`. At full height, apartment blocks hide the streets between them. The factor is in two places, `fill-extrusion-height` and `fill-extrusion-base`.
- The shadows are not lighting. They are the same building layer drawn once more as a flat fill, shifted with `fill-translate`.
- [`docs/light-style.json`](light-style.json) is the flat version, with buildings as outlines.
- The older dark pair, a white model on asphalt, is still here: [`docs/asphalt-model-style.json`](asphalt-model-style.json) and [`docs/asphalt-style.json`](asphalt-style.json).

Copy the file into your project if you depend on it. Labels prefer `name:ko` and fall back to `name`; change the two `text-field` expressions for another language. The tiles are OpenFreeMap's (© OpenMapTiles, data © OpenStreetMap contributors), so keep the attribution control on.

The site does not read these files. The light style is defined once, in `style()` in [`site/assets/app.js`](../site/assets/app.js), and `python tools/map_style.py` writes the copies from it (`--check` tells you if they are stale).

### 2. Standing risk cells, two routes, and a camera that fits the labels

Section 5 of [`site/assets/app.js`](../site/assets/app.js), exported as `HG.mapkit`. No framework and no build step.

- `cellsOf()` turns 50 m grid cells into GeoJSON squares with a height and a colour per grade. They are drawn twice, as a flat fill under the buildings and as a translucent `fill-extrusion`, so a cell reads as a box standing in the street.
- The route you pick gets wider and moves to the front; the other one thins out. Top-3% stretches are a second red line on top.
- `enclose(el, pts, els, pad, bearing, pitch, max)` finds the closest camera that keeps every point and every HTML label inside the padding, with perspective taken into account. `cameraForBounds` knows nothing about the size of your markers.
- `mapOf()` is the only place a map is created. A mouse wheel over the map scrolls the page and never zooms the map. `cooperativeGestures` is on for touch screens only; with a mouse it dims the map and shows a hint every time someone scrolls past.
- MapLibre GL JS is not committed. `vendor_map()` in [`site/render.py`](../site/render.py) downloads the pinned npm tarball at build time, checks its sha512 and ships it with the site. If that copy fails to load in the browser, the page falls back to a CDN. If the map cannot start at all, its box says so and the bars and tables keep working.
- The screens measured by `tests/lighthouse_check.py` under phone conditions are in the [report](lighthouse-report.md).

### 3. Two routes as bars on one scale

[`site/compare.py`](../site/compare.py) unrolls two routes into two horizontal bars. Standard library only. A bar is as long as the walk. Inside it, the high-risk stretches, the crossings with no signal and the main roads that still need checking sit where they are on the street. Stretches are `flex-grow`, crossings are `left: n%`, so the bars scale with the column. `verdict(route)` writes the one-line result above them: how much further, and what gets shorter.

It would work for any pair of routes whose condition changes with distance: gradient on a trail, surface on a bike path.

### 4. A weekly API refresh with no server

The [`starter` branch](https://github.com/leeminwoo1102/hakwon-gil/tree/starter) holds four standard-library Python files and one workflow, cut loose from this service. Once a day it asks one question to learn the current measurement week. It re-reads everything only when the week has changed. If a read fails partway, it keeps last week's data and the page says so until the next run succeeds. A fake API and 15 checks come with it, so you can run it without a key.

It is written against the GenRank.com API and its README is in Korean, but the pattern (probe, compare, re-read, keep the old data on failure, wait for the new build to be live before checking it) fits any API that publishes on a schedule.

### 5. Phone-width checks that block a deploy

[`tests/mobile_check.py`](../tests/mobile_check.py) opens the built pages in Chromium at 390, 360 and 320 px. It exits non-zero, and the workflow does not deploy, if anything overflows sideways, a tap target is under 44 px, body text is under 16 px or any text under 13 px, or a character on screen is missing from the subset font. It also reads the computed style of every element it draws and fails on a purple or blue gradient, a glass blur, a box with a coloured band on one side, a grid of identical cards or an emoji, because the house style has none.

### 6. Counting steps, looking both ways and lowering the phone

Section 9 of [`site/assets/app.js`](../site/assets/app.js) turns two sensors into three inputs, with no library.

- Steps: `devicemotion`, projected on the direction of gravity and smoothed. A step is a crossing of a threshold that follows how hard this person walks, and a second crossing within 0.3 s counts as the same step.
- Looking left and right: `deviceorientation`, turned into a compass heading. More than 38° away from where the phone pointed when the child stopped counts as a look to that side.
- Lowering the phone: the vertical part of `devicemotion` summed twice, both sums leaking back to zero so that errors do not pile up. The 3 to 5 cm bounce of walking on the spot does not trigger it.
- iOS asks for permission first. If there is no sensor or the answer is no, tapping, the space bar and the arrow keys do the same job. Nothing the sensors read is stored or sent.

`tests/go_check.py` walks it end to end with a fake clock and synthetic sensor events, and once more with the map tiles blocked.

### 7. A street seen from a given eye height

Section 10 of [`site/assets/app.js`](../site/assets/app.js), exported as `HG.eye(cx, w, h, S)`. Canvas 2D, no library, about 700 polygons a frame. It draws the road, the crossing, the buildings around it, a row of parked cars and an oncoming van in perspective for whatever eye position, height and heading you pass in, all in metres. `HG.eye.seen(S)` returns the share of the oncoming van that is not hidden by the parked car, by testing straight lines from the eye: 33% from 150 cm, 0% from 110 cm. `HG.eye.far(z)` returns the distance at which the van first comes into view for an eye height `z`: 9.8 m from 110 cm, more than 60 m from 127 cm and up. `HG.eye.seat.far(h)` is the other way round: the distance at which a driver first sees a point `h` above the spot where the child waits, 9.6 m for a 122 cm child.

`HG.town(routes, d, box, done)` and `HG.stroll(cx, w, h, T, S)` do the same for a whole route: every building and road within 200 m, read once from the vector tiles, with the 50 m risk cells and the route painted over the ground. A phone-sized frame takes about 5 ms to draw. `HG.plan` draws the small map from the same data.

The crossing and the buildings are real (OpenStreetMap). In the browser they come from the vector tiles; for the home page [`site/streetview.py`](../site/streetview.py) reads them at build time with a small vector-tile decoder that uses only the standard library. The cars are props, and the page says so. [`tests/eye_check.py`](../tests/eye_check.py) compares the numbers printed on the page with the calculation.

### 8. Korean line breaks in Safari

Korean pages use `word-break: keep-all` so that lines break only at spaces. WebKit still breaks after punctuation inside a word, so “64.8%” can end one line with “64.” and start the next with “8%”. Section 11 of [`site/assets/app.js`](../site/assets/app.js) finds short words with punctuation in them and wraps each in `<nobr>`, also for text that changes later. It runs only in WebKit, depends on nothing else in the file and can be copied as is. [`tests/safari_check.py`](../tests/safari_check.py) opens the built pages in WebKit, reads the position of every character and lists every word that was split.

### 9. The same street in 3D

[`street3d/street.js`](../street3d/street.js) takes the street that `HG.town` built and draws it with three.js, using parts made in Blender ([`blender/`](../blender/README.md), sources included). The projection is the same as in 7, so labels and outlines drawn on a 2D canvas line up on top of it. Random choices (which tree, which façade) are seeded by position, so a street looks the same every time. About 3 MB of parts, loaded only when the simulation opens or the crossing scene is near. Shaders are compiled before the first frame is shown, and the speed of the device is measured at the same time: slow devices draw fewer pixels while moving and one sharp frame when they stop, so the 3D never has to be switched off. Failed files and map tiles are fetched again, the example on the home page carries its own map tiles (`inputs/omt`), and a lost WebGL context is rebuilt ([`tests/street_check.py`](../tests/street_check.py)). Only browsers without WebGL 2, or computers too slow even at the lowest resolution, get the canvas version.

More detail on 2 to 9, in Korean: [`docs/reuse.md`](reuse.md).

## How the numbers are made

| What | From | How it is used |
|---|---|---|
| Academy names | GenRank.com API v2, weekly: what Claude Haiku 5.5, Gemini 3.5 Flash-Lite, GPT-6 Luna, Google AI Overviews, Naver AI Tab and Naver AI Briefing answer to 175 questions across 56 districts | Only "how many of the six named this academy this week" and counts of words in the answers. Answer texts are not kept, apart from at most three short quoted sentences shown on the page. Each figure links back to its GenRank.com page |
| Where the academies are | Public store registry (Small Enterprise and Market Service) | A name is placed only if it matches one business in the district of the question. Ambiguous names are left out |
| Walking network | OpenStreetMap (ODbL) | Two routes per school gate and academy, up to 1.2 km: the shortest, and one that treats top-3% cells as 3× their length, top-7% cells as 2×, a crossing with no signal as 40 m, a main road with no mapped crosswalk as 80 m, and a main road with no sidewalk as 2× |
| Crosswalks and signals | OpenStreetMap, plus two national open datasets of crosswalks (57,524) and signals (97,656) | Checked against each other: of 2,996 crosswalks present in both, 76.1% agree on whether there is a signal; 607 that were missing their signal on the map were corrected |
| Risk grade | GROV, the author's research: a 50 m grid over South Korea, 3,098,375 cells, estimating how likely a cell is to be a pedestrian-crash hotspot | Only the grade (top 3%, 7%, 20%) is in this repository. A route is measured by sampling it every 12.5 m |

The safer route is offered only when it is worth it (`worth()` in `pipeline/routes.py`): the top-3% stretch gets at least 10 m shorter or disappears without adding a crossing that has no signal; or there are fewer such crossings and the top-3% stretch is not 10 m longer; or there are fewer main roads whose crosswalk or signal is unknown and the first two do not get worse; or, with those equal, it cuts at least 30 m of top-7% stretch.

What the week of 2026-12-27 showed:

- 3,506 of the 5,477 shortest routes (64%) cross a top-3% stretch. For 43.8% of those, 1,534 routes, walking 35 m more (median) takes 77 m (median) off that stretch.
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

- "Safer" means a lower estimated risk on the same trip, not a route where nothing can happen. A risk grade is a model's estimate of relative rank, not a count of crashes. "Top 3%" means crashes were frequent in places like this one, not that one happened here.
- How often AI services name an academy is not a quality or popularity ranking. GenRank.com does not recommend or endorse any academy shown.
- The GROV model's raw scores, inputs and coefficients are not in this repository, and the 3D engine is shipped as a built bundle without its source.
- Time of day, weather, roadworks and parked cars are not in the data.

## Who made what

- Lee Minwoo (이민우), Hanbat National University: the idea, the GROV risk model and the GROV-3D engine, and collecting and checking the source data.
- The service code and copy, the Blender models, the demo video and this page were made with Claude (Anthropic), to the author's requirements. The videos were filmed before the redesign of 2 January 2027 and show the earlier look.
- Basemap tiles: OpenFreeMap. Map library: MapLibre GL JS. Font: Pretendard (SIL OFL 1.1). Icons: Phosphor (MIT). Road textures and sky: Poly Haven (CC0). 3D: three.js (MIT). School gates: Ministry of the Interior and Safety location database.
- Entry in the GenRank.com Dev and Video Contest 2027, dev track.

If a piece of this saved you time, a ★ on the repository helps the next person find it. Issues are welcome in English or Korean.
