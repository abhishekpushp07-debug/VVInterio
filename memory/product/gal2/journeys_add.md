# GAL2 journeys, addendum (Owner 20 Dec: gallery as immersive as the walkthrough)

- REQ-2355a [always] Your home shall show the gallery as a full-bleed stage filling the viewport below the chapter bar.
- REQ-2355b [event] When "Full screen" or F is pressed, the player shall enter browser fullscreen, and Esc shall exit it.
- JRN-1751a · steps: open Your home at 1024 and 1280 · expected: the stage is edge to edge (100vw) and ≥ 95% of the viewport height below the chapter bar; no card frame; the label and heart overlay the photo.
- JRN-1751b · steps: press Full screen, use ←/→ and swipe, tap a photo, save the heart, press Esc · expected: true fullscreen; the photos step; the heart sheet works inside fullscreen; Esc returns; 0 new tabs.
- JRN-1751c · steps: the embed fallback model · expected: the same full-bleed stage and the Full screen button; clicks never open a tab.
