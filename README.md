# Lora's Mobile Dog Grooming

A standalone one-page site for Lora's Mobile Dog Grooming — a women-owned mobile dog and cat grooming service based in Cape Coral, Florida, serving Cape Coral, Fort Myers and Punta Gorda.

Static HTML, CSS and one small JavaScript file. No framework, no build step, no runtime dependencies.

## Layout

| Path | What it is |
| --- | --- |
| `index.html` | The whole page: hero, about, services, reviews, hours, service area, contact |
| `assets/css/site.css` | All styling, including the reveal and parallax hooks |
| `assets/js/site.js` | Hero film, reveal, transform-only parallax, live open/closed status |
| `assets/media/hero-key-art.jpg` | The generated key art the hero film is built from |
| `assets/media/hero.mp4` | 1920×1080 seamless hero loop (generated) |
| `assets/media/hero-720.mp4` | 1280×720 mobile variant (generated) |
| `assets/media/hero-poster.jpg` | First frame / reduced-motion fallback (generated) |
| `assets/media/about-dog.jpg` | Portrait crop for the about section (generated) |
| `og.html` | 1200×630 share card, screenshotted to `assets/og-image.png` |
| `assets/favicon.svg` | The dog-and-sun mark, also used for the app icon |
| `build/make_film.py` | Renders the hero film, poster and about crop |
| `.github/workflows/deploy.yml` | Renders media, commits it back, publishes to GitHub Pages |

## The hero film

`assets/media/hero-key-art.jpg` is an AI-generated golden-hour portrait of a freshly groomed golden retriever beside a mobile grooming trailer in Cape Coral. The corner generator mark is cropped away before the film is rendered.

`build/make_film.py` films that key art as a 12-second, 24 fps, 1920×1080 loop:

1. A breathing camera push, pan and tiny tilt — every motion is a whole-period sine or cosine of loop position, so frame 239 runs straight back into frame 0.
2. Warm/cool light leaks and a soft halo pulse.
3. Independent drifting bubbles on their own layer.
4. A vignette and fine film grain.

The same frames are encoded to 1080p and a 720p mobile variant. The poster is frame 0. The video is `autoplay muted loop playsinline`; JavaScript also starts it, pauses it when the hero leaves the viewport or the tab is hidden, and never starts it under `prefers-reduced-motion: reduce` (the poster stays visible).

## Motion and accessibility

- `[data-reveal]` elements fade and rise once on first entry.
- `[data-parallax]` and `[data-depth]` layers move with a clamped `translate3d` on a `requestAnimationFrame` tick: hero media, hero bubbles, about portrait, about badge and map card. Nothing animates layout properties.
- `prefers-reduced-motion: reduce` removes the film, the ticker, the cue line, every reveal and every parallax transform.
- All phone links are `tel:`; the address opens Google Maps directions.
- The page has a skip link, visible focus rings and semantic landmarks.

## Content notes

The supplied listing gave the owner, service area, services, hours, reviews, women-owned status and 18+ years of experience. No prices, awards or founding dates were supplied, so none are invented. The phone number and home-base address come from the business's public Google listing. Reviews are verbatim. The hours table reflects the listing; Christmas Eve and Christmas are marked as possibly different.

## Live

https://kauanvilela2011-svg.github.io/loras-mobile-dog-grooming/

GitHub Pages serves the site from the `main` branch via Actions. Every push that changes the key art or build script re-renders the film and share card, commits the generated files back to `main`, and deploys the site.
