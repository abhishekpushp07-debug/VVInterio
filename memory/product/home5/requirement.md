# HOME · Phase H5 — Phone app parity (Expo)

Phase version: home5-v1 · Programme: [../plan_home.md](../plan_home.md) (H5 pockets 1–25) · Web delivered H1–H4 (iterations 184, 185, 100, 186 all passed). Web behaviour is the reference: [../hlink1/requirement.md](../hlink1/requirement.md), [../home2/requirement.md](../home2/requirement.md), [../home3/requirement.md](../home3/requirement.md), [../home4/requirement.md](../home4/requirement.md).

## Goal
The phone app's meeting gets the same Home as the web. The backend APIs are already built and shared, so H5 is mostly app work.
- InDesign is hidden by the same Owner switch.
- "Your home" becomes "Staged".
- The Home chapter shows the model's site inside our chrome, with ♥ capture, Zoom, Notes and room tabs when the site supports them.
- Home designs appear on the Heart page and in the Summary, and the TV follows.

## Key technical rule
In a WebView the site would be the top page, so VV Connect's "framed" behaviour would not trigger. The app shall load a tiny host page in the WebView that frames the site in an iframe. That host page:
- listens for VV Connect messages from the site's origin only;
- forwards them to the app with `window.ReactNativeWebView.postMessage`;
- passes the app's `capture`, `open` and `theme` messages into the iframe.

## Requirements
- REQ-3129 [state] While "InDesign in meeting" is OFF, the app shall hide the InDesign chapter; ON shows it after Home. Same setting as the web.
- REQ-3130 [always] The app shall label the "Your home" chapter "Staged" (key unchanged).
- REQ-3131 [state] While the meeting's flat resolves a Home link (flat → model → tower), the app shall show a Home chapter in the web order: Welcome · Staged · Home · … Otherwise it hides it.
- REQ-3132 [always] The app shall show Home inside the normal meeting chrome, with the site filling the rest of the screen edge to edge through the host-page WebView.
- REQ-3133 [always] The app shall accept VV Connect messages only from the saved link's origin, with the schema checked.
- REQ-3134 [state] While the site reports `open-space`, the app shall show our horizontal, sideways-scrolling room tabs on their own row. It also sends `theme` with the app's tokens when the site reports `theme`.
- REQ-3135 [always] The app shall show a compact action row: Notes, Zoom, ♥ ("Heart" / "Saved") and Full screen. ♥ never covers the site.
- REQ-3136 [event] When ♥ is tapped, the app shall capture and save through the same backend endpoint as the web. The web rules apply:
  - 6 s timeout message + Retry
  - "Which space is this for?" once per model
  - filled ♥ "Saved for <space>"
  - Remove with Undo, Add note
  - a double tap saves one
  - server failure shows a Ref
- REQ-3137 [state] While the site is not connected, the app shall make ♥ open "Add screenshot of the final design" with the phone's image picker (JPG/PNG/WebP ≤25 MB, HEIC refused or converted) and hide Zoom.
- REQ-3138 [event] When Zoom is tapped, the app shall capture without saving and open the app's existing zoom viewer (pinch, double tap, pan, up to 4×). It returns to the same design on close, and mirrors open/close to the TV.
- REQ-3139 [always] The app shall show Home designs on the Heart page (picture → zoom, look name, colour chips, "Finishes (N)", Open in Home) and in the Summary, the same as the web.
- REQ-3140 [always] The app shall send Home state to the paired TV over the same channel as the web, so the TV follows the phone presenter.
- REQ-3141 [always] The app shall keep the Home WebView alive across chapter switches, so the design stays.
- REQ-3142 [unwanted] If the site doesn't load within 15 s, or the phone is offline, then the app shall show the web's messages with Retry, and other chapters keep working.
- REQ-3143 [always] The app shall keep Confirm working with Home designs: hearting, removing or noting enables "Confirm · version N+1", using the same backend.
- REQ-3144 [always] The app shall avoid nested-Modal problems on iOS: Zoom and sheets open from the chapter screen, not inside another Modal. Android back closes the top sheet/viewer first.
- REQ-3145 [always] Staff on the phone see the Home link status read-only on the model page. Editing stays on the web. (interpreted)

## Quality
- Q-3040 Tag: App.Speed.Heart · Scale: seconds from ♥ to "Saved for <space>" in Expo web preview · Must: 6 · Plan: 3
- Q-3041 Tag: App.Look.Fit · Scale: overlaps, cut edges or double scroll at 390×844 and 768×1024 · Must: 0 · Plan: 0
- Q-3042 Tag: App.Device · Scale: real iPhone/Android check of Home, ♥, Zoom and sheets · Meter: human (Owner) · Must: works
