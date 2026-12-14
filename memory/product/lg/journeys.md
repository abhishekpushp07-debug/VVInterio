# LG — journeys

Requirement: [requirement.md](requirement.md).

- id: JRN-497
  steps: Owner opens /studio/design-kit.
  expected: Every LG component (toggle, segmented tabs, buttons, inputs, cards, nav, dialog, toast, loaders, viewer chrome) is shown live next to the 4 reference pictures; a non-Owner gets the normal "not allowed" screen.
- id: JRN-498
  steps: Flip a liquid toggle (e.g. Show prices) and switch Minimal / Modern / Luxe tabs.
  expected: The knob/pill stretches, passes through a round lens and settles with a small overshoot; the state actually changes as before (prices show/hide, level list changes).
- id: JRN-499
  steps: Turn on the OS "reduce motion" setting and repeat JRN-498.
  expected: State changes instantly with no stretch animation.
- id: JRN-500
  steps: Turn on "reduce transparency" (or open in a browser without refraction support, e.g. Safari / Firefox).
  expected: Controls show solid frosted glass with rim and the same contrast; nothing is invisible or unreadable.
- id: JRN-501
  steps: Visit Today, Families, Leads, InDesign, Library, Mood boards, Societies, Studio setup, Data, Present, paired TV and the public home, /designs/minimal-06, /homes/green-meadows/C/1102, calculator, book-visit.
  expected: Each page uses the glass kit with its area's silk tint (per plan_liquid_glass.md table); selected items use the baby-pink hint; nothing is green; nothing is dark mode.
- id: JRN-502
  steps: Open picture cards, the full-screen viewer, posters and PDFs.
  expected: Every photo is crisp and untinted; glass never covers the photo itself; viewer chrome is light glass (no dark backdrop).
- id: JRN-503
  steps: Check text over glass on 20 screens with a contrast checker.
  expected: Every text ≥4.5:1; focus ring visible on every control with the keyboard.
- id: JRN-504
  steps: Load 5 key pages before and after LG with Lighthouse; animate a toggle under 4× CPU throttle.
  expected: First contentful paint grows ≤150 ms; animation ≥45 fps.
- id: JRN-505
  steps: Open the same pages at 360, 768, 1024, 1440 px on Chrome, Safari, Firefox.
  expected: No overlapping, cut-off or unreadable layout.
- id: JRN-506
  steps: Run the full regression: login, Families, Present → InDesign → choose Minimal 06, Customise, Selection PDF, TV pairing, leads, visit booking, public pages.
  expected: All prior journeys still pass with the same copy; all frozen Selection PDFs byte-identical; 0 paid AI calls.
