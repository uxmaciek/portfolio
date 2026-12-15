# Portfolio — Maciek Błazucki

Statyczna strona (HTML + CSS + JS, bez builda). Vercel publikuje ją bez żadnej konfiguracji.

## Co jest w środku

```
index.html               strona główna
assets/css/style.css     style (desktop + mobile ≤ 900 px)
assets/js/projects.js    LISTA PROJEKTÓW — kolejność, podpisy, linki, okładki
assets/js/main.js        karuzela (desktop w dół, telefon w bok, najechanie / stuknięcie)
assets/js/intro.js       wejście strony (pisany tekst)
covers/                  okładki: <slug>.webp (kadr startowy), <slug>.mp4 + <slug>-av1.mp4 (animacja 16:9),
                         <slug>-m.webp / -m.mp4 / -m-av1.mp4 (wersja pionowa na telefon)
vercel.json              czyste adresy, cache okładek
.vercelignore            tools/ i README nie są publikowane
tools/                   skrypty, którymi powstały animacje (tylko archiwum, nie trafia na stronę)
```

## Dodanie lub zmiana projektu

1. Wrzuć pliki okładki do `covers/` (nazwy jak wyżej, np. `nowy-projekt.webp`, `nowy-projekt.mp4`,
   `nowy-projekt-av1.mp4`, `nowy-projekt-m.webp`, `nowy-projekt-m.mp4`, `nowy-projekt-m-av1.mp4`).
2. W `assets/js/projects.js` dopisz wpis (kolejność w pliku = kolejność na stronie):

```js
{ title: "Nowy projekt", role: "Product Designer", url: "https://example.com/",
  poster: "covers/nowy-projekt.webp", m: "covers/nowy-projekt-m",
  video: { mp4: "covers/nowy-projekt.mp4", av1: "covers/nowy-projekt-av1.mp4" } },
```

- bez `video` kafelek pokazuje tylko statyczną okładkę,
- bez `m` telefon używa okładki 16:9 (przyciętej do środka),
- usunięcie projektu = usunięcie jego wpisu (pliki w `covers/` można skasować).

3. Zapisz zmiany w repozytorium (commit + push) — Vercel sam opublikuje nową wersję w ~1 minutę.
