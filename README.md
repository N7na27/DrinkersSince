# Drinkers Since

ACAD 174: Innovators Forum group project.

## What's here

- **`deck-source/`**: the source of the pitch deck, exported from the Claude Slides artifact.
  - `deck.json` holds the slide order.
  - `deck.css` holds the shared styles and animations.
  - `slides/*.html` holds one slide per file.
  - Images and videos in the slides are referenced as `/_blob/<id>`. Those files live in the artifact's asset store, not in this repo. Most of them have a local copy in `deck-assets/`.
- **`deck-assets/`**: the images and videos used in the deck.
  - Layers cut from the Figma "Pando Water" board for the animated slides: `transition-*`, `ty-*`, `frame7-caps/`.
  - `magazine-flip.mp4`: the rendered magazine flip-through, made from the pages in `Magazine/`.
- **`Magazine/`**: the magazine pages (cover, spreads, back cover).
- Brand files: wordmark, cap and shell artwork, renders, character sheets.
- **`fossil-water-bottle-v3-*.stl`**: 3D print files.
  - `fossil-water-bottle-v3-caps-x7.stl` (107 MB) is **not** in the repo, because GitHub rejects files over 100 MB. Ask Nina for it.

## Editing the deck

The live deck is a Claude Slides artifact. To edit it in Claude, ask Nina to share it with you from claude.ai.

The files in `deck-source/` are a snapshot of it, for reading, reviewing, and proposing changes. If you change one here, it will not update the live deck by itself: someone with the artifact has to apply the change in Claude.

## Web version

`docs/` is a standalone copy of the deck that plays in any browser (arrow keys or click to advance, F for full screen).
Rebuild it after changing `deck-source/` with `python3 docs/build.py`.
Once GitHub Pages is on (Settings → Pages → branch `main`, folder `/docs`) it is at https://n7na27.github.io/DrinkersSince/.
Slide 3's film (`deck-assets/film-1.mp4` and `film-1-still.jpg`) is not in the repo yet: add those two files and rebuild.
