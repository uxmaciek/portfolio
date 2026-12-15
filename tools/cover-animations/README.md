# Animacje okładek

Okładki wideo są renderowane kodem (Python + cairo), z ekranów wyeksportowanych z Figmy (plik „Folio”, strony projektów).

- `engine.py` – silnik: urządzenia (okno przeglądarki, telefon, kafel logo), kamera, przewijanie, przejścia ekranów, kursor.
- `scenes.py` – jedna funkcja = jedna okładka. Każda scena zaczyna i kończy się na tym samym kadrze (= poster), więc pętla jest płynna.
- Ekrany źródłowe trzymaj w `src/` (PNG w 1×, nazwy jak w `scenes.py`).

Render i kodowanie:

```
pip install pycairo pillow numpy
python3 render_all.py                 # wszystkie sceny → master/*.mkv + master/*.png
python3 render_all.py caretailor      # jedna scena
./encode.sh caretailor                # → out/caretailor.mp4, out/caretailor-av1.mp4, out/caretailor.webp
```

Format wyjściowy: 1280×720, 60 fps, H.264 (CRF 17) + AV1 (CRF 26), poster WebP.

## PB Konferencje (tablets.py)
Photo mockup (two tablets) + two full-page SVG exports rendered to PNG with `svg2png.js` (Chromium).
`tablets.py` unwarps each tablet from the mockup, replaces the screen with the page, floats the tablets
(±30 px, ±1.4°, opposite directions) and scrolls the pages section by section (0.9 s ease-in-out, every 2 s,
bottom tablet 1 s later, sticky header). Output: master/pb-konferencje.mkv + poster, then `./encode.sh pb-konferencje`.

## Puls Biznesu (pb_grid.py)
Six screens laid out as on Cover.png; the homepage flies to the centre (camera zoom, other screens pushed out),
tilts in 3D (perspective projection, tilt reacts to scroll speed) and scrolls the full page section by section
(0.9 s ease-in-out, 0.6 s hold), then flattens, rewinds to the top and returns to the grid.
Sources: SVG exports rendered with svg2png.js into src/pb/. Output master/puls-biznesu.mkv, then `./encode.sh puls-biznesu`.

## BrandSnag (brandsnag.py)
Vector (cairo) logo card drawn from the SVG paths: dark emblem -> light theme -> card expands into the wordmark ->
card grows into the full website (logo lands in the header) -> fast smooth scroll to the footer -> camera zoom on the
footer logo -> dark wordmark card -> wordmark out -> emblem card (= cover). Website rendered at 2x with svg2png.js.

## CareTailor (caretailor_live.py)
Built from a GoFullPage capture of caretailor.co.uk (PDF -> stitched 2940 px PNG in src/ct/full.png).
Form interaction (typing, "I'm a" dropdown, JOIN), section-by-section scroll with lifted/highlighted cards,
toggle switch, Join Waitlist, back to top. Needs Manrope (fonts renamed to MR500/MR600/MR700 for cairo).
ct_cover.py (current CareTailor cover): starts from Cover.svg's three page columns, sides slide out, centre grows,
form interaction only, then section-by-section scroll to the bottom, then everything returns to the cover layout.
