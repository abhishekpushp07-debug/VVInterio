# 7 · Meeting flow & TV

Code entry points: `pages/p5/Present.jsx` (meeting shell) and `present2/*` (chapters, viewer, hearts, Summary); `pages/p5/Tv.jsx` with `present2/Tv*.jsx` (TV).

## Chapters

```mermaid
stateDiagram-v2
  [*] --> Welcome
  Welcome --> Home: their flat, spaces, plan
  Home --> InDesign
  InDesign --> Inspiration
  Inspiration --> Jewels
  Jewels --> Plans
  Plans --> Summary
  Summary --> Confirm
  Confirm --> [*]
  note right of InDesign
    Tabs: "Home ♥" (custom boards for this flat's model,
    default when any exist; tab absent when none)
    and "World of Vibes" (general boards)
  end note
```

- Staff can jump to any chapter. A back stack (`present2/backstack.jsx`) makes **Back** return to the previous view, not just the previous chapter.
- **Home ♥:** spaces in model order, each a horizontal row of boards. Empty spaces are hidden. A board opens in the shared viewer (`present2/vibe/BoardDetail.jsx`): image shown whole, with heart, note, previous / next within the space, zoom, full screen and back.
- **Hearting a board** saves it straight away to the board's own space, with no picker. Tapping again offers "Saved for ‹space›", Remove and Add note.
- **Hearting anything else** asks which space it is for, defaulting to the current one, or "Whole home".
- A **toast with Undo** follows every heart and removal.

## The TV

```mermaid
sequenceDiagram
  participant M as Meeting (tablet)
  participant API as Backend
  participant T as TV browser
  M->>API: create TV link → short code
  T->>API: open /tv with code
  loop while meeting is open
    M->>API: cursor (chapter, item) on every navigation
    T->>API: poll cursor (≈0.5 s)
    API-->>T: current view payload (no prices, no other families)
  end
  M->>API: end / revoke → TV shows a neutral screen
```

The TV is read-only and follows the meeting. It shows the current chapter, board or picture full screen, with the family's hearts marked. Codes expire and can be revoked.
