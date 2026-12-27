# 2 · Design system

The platform uses Tailwind CSS with shadcn/ui primitives (Radix under the hood). The tokens are CSS variables in HSL, defined in `code/frontend/src/index.css` and mapped in `code/frontend/tailwind.config.js`. You can restyle by changing the tokens. Components only use semantic names (`bg-background`, `text-foreground`, `bg-primary`…).

## Colour tokens

| Token | Value | Use |
|---|---|---|
| `--background` | `48 33% 97%` (warm paper) | page |
| `--paper` | `#FCFBF8` | cards, viewer frame |
| `--foreground` | `213 28% 17%` (ink navy) | text |
| `--muted` / `--muted-foreground` | `176 52% 93%` / `213 14% 40%` | quiet surfaces, secondary text |
| `--primary` | `201 72% 62%` (sky) | main action, focus ring |
| `--accent` | `343 74% 94%` (blush) | hover, selected chips |
| `--brass` | `#1C6E9E` | links, small highlights |
| `--forest` | `#1F2A37` | TV / dark surfaces |
| `--destructive` | `4 62% 42%` | remove, errors |
| `--radius` | `0.9rem` | base corner radius |

The heart colour is the accent family. A hearted item shows a filled heart plus a small "Saved for ‹space›" chip, so the state never depends on colour alone.

## Type

| Role | Family (fallbacks) | Notes |
|---|---|---|
| Display / headings | Cormorant Garamond (Georgia, serif) | chapter titles, room names, book |
| UI / body | Manrope (system-ui, sans-serif) | everything interactive |
| Figures | JetBrains Mono | measurements in staff tables |

Fonts are **not shipped**. Load them yourself (web) and place the TTFs for the PDF renderer (see `run.md`). Scale: H1 `text-4xl → lg:text-6xl`, section headings `text-base → md:text-lg`, body `text-sm → text-base`. Devanagari text (Hindi titles) uses a serif fallback that has those glyphs.

## Layout rules

- **Meeting (tablet first):** one chapter at a time. Spaces run as vertical sections, and the items in a space scroll sideways. Spaces with nothing to show are hidden, never shown empty.
- **Viewer:** the image is shown whole (`object-fit: contain`), never cropped, on a paper frame. Tools: heart, note, previous / next within the space, zoom, full screen, back. Hide a tool if its data is missing. Do not show it disabled or empty.
- **TV:** full bleed, dark surface, large type, no controls. It mirrors what the meeting shows.
- **Staff setup:** dense tables and cards with counters (for example `n / 20`) and clear limits.

## Motion

Short (150–250 ms) opacity / transform transitions. Chapters cross-fade. A heart gives a small scale "pop". Toasts slide up with **Undo**. Never animate layout properties. Respect `prefers-reduced-motion`.

## Components (shadcn/ui)

Button, Sheet (side panels for details), Dialog, Tabs (chapter tabs such as "Home ♥ / World of Vibes"), Switch (Studio settings), Toast (sonner, always with Undo for destructive or heart actions), Tooltip, ScrollArea, Skeleton. Every interactive element has a `data-testid` in kebab case. Keep that habit; the platform's tests rely on it.

## Accessibility

- Tap targets are at least 44 px.
- Focus rings use `--ring`.
- Every image has alt text made from the item name and space.
- Toasts must stay reachable when a side panel is open, so the panel closes when its action fires.
