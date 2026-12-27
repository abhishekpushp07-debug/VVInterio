# 7 · Meeting flow & TV

Code entry points: `pages/p5/Present.jsx` (meeting shell, chapter bar, Leave the meeting, notes scope), `present2/*` (chapters, viewers, hearts, Heart hub, Summary) and `pages/p5/Tv.jsx` with `pages/p5/Stage.jsx` and `present2/Tv*.jsx` (TV). Each chapter is described in detail in `09-chapters.md`.

## A meeting from start to end

```mermaid
sequenceDiagram
  participant S as Staff (tablet)
  participant API as Backend
  participant TV as Showroom TV
  S->>API: open family → Present (session created or resumed)
  S->>API: ⋯ Show on TV → 6-digit code (10 min)
  TV->>API: /tv + code → read-only token
  loop every navigation
    S->>API: PATCH /present/{sid} {chapter, sub, focus}
    TV->>API: GET /public/tv/state (≈ every 0.5 s)
  end
  S->>API: hearts / notes / Keep switches (card1, note2, roomplan)
  S->>API: Confirm (Heart) or Final confirmation (Summary)
  API-->>S: Confirmed · version N
  S->>API: End meeting → minutes + chapters visited; TV token revoked
```

### 1. Start

- Staff open a family's profile and tap **Present**. A meeting (`present_sessions`) is created, or the open one resumes on its saved chapter, sub-tab and space.
- A meeting without a flat still opens. Chapters that need the flat show "This chapter builds on the family's flat" with **Link flat**, and everything chosen so far stays.

### 2. Chapters

```mermaid
stateDiagram-v2
  [*] --> Welcome
  Welcome --> YourHome: Your home
  YourHome --> InDesign
  InDesign --> Inspiration
  Inspiration --> HomeJewels: when approved jewels exist and the switch is on
  Inspiration --> Heart: otherwise
  HomeJewels --> Heart
  Heart --> Summary
  Summary --> [*]: Final confirmation → version N
  note right of InDesign
    Home ♥ (custom boards, only when the flat has some, default then)
    World of Vibes (vibe boards: Use this vibe → room look)
  end note
  note right of Inspiration
    Pattern · Specific · Inspirational · World of Aesthetics
  end note
```

- Staff can jump to any chapter. The chapter bar is the only navigation the family needs.
- Chapter keys stay fixed even when labels change. "Heart" is the key `customise` and "Summary" is the key `review`.
- Older families (on a flat type rather than a VV model) see the same bar. Heart for them has an "Items & swaps" sub-tab, and they also get a Colours chapter (`09-chapters.md` §9.8–9.9).

### 3. Reacting

- Heart anything (♥). The rules are in `10-business-rules.md` §C.
- Add notes (Notes · N, or "Add note" on a hearted item).
- In the Summary, keep or reject products that came with a vibe.
- Every action shows a toast with Undo for 10 s and is mirrored on the TV.

### 4. Confirming

- **Confirm** (Heart) and **Final confirmation** (Summary) freeze version N.
- No PDF is made in the meeting. The book is made afterwards on the family profile.

### 5. Ending

- **End meeting** shows the minutes and chapters visited, logs them on the family and revokes the TV.
- **Back** at the top of a chapter asks "Leave the meeting?" instead.

## The TV

- **Pairing.** ⋯ → Show on TV creates a 6-digit code valid for 10 minutes (`POST /present/{sid}/tv`). Creating a new code revokes any unclaimed one.
- **Claim.** The TV opens `/tv`, enters the code and receives a read-only token scoped to this one meeting (`POST /public/tv/claim`).
- **Follow.** The TV polls `GET /public/tv/state?token=…` about twice a second and renders the same chapter, sub-tab, space, open card, board or viewer within 2 s.
  - Its media comes through `GET /public/tv/media/{asset_id}/{variant}?token=…`, so files are never public.
- **What it never shows:** staff controls, notes or remarks, amounts or budget bands, phone numbers, other families, internal fields.
- **Moments.**
  - The ♥ just saved appears as a chip ("♥ Living room").
  - "<Room> is complete" shows for 4 s once per room per meeting (Home Jewels switch).
  - The welcome film plays in sync.
- **Never blank.** With nothing to mirror the TV shows "<Family> · Waiting for the presentation".
- **End.** "End TV session" (`POST /present/{sid}/tv/end`) or "End meeting" revokes the token, and the TV returns to its pairing screen.

```
TV (1920 × 1080, read-only)
┌────────────────────────────────────────────────────────────────────┐
│ [VV] Project · Tower                              ♥ Living room    │
│                                                                    │
│   Home ♥ · Living room · 2 of 5                                    │
│   ┌──────────────────────────────────────────────────────────┐     │
│   │                board shown whole (contain)               │     │
│   └──────────────────────────────────────────────────────────┘     │
└────────────────────────────────────────────────────────────────────┘
```

## Phone and tablet

- **Tablet first:** cards are at least 286 px wide (Pattern 460 px) at 1280 px.
- **Phone:** Pattern shows 1 column and the other grids 2 columns. The meeting bar is at most 56 px tall.
- Touch targets are at least 44 px. Layouts are verified at 390, 768, 1024 and 1440 px and on the TV.
