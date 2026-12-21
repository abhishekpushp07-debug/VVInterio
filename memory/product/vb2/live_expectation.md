# VB2: what live (b2bpe.com) will show after the Owner republishes

We can't see live, so this is based on preview's counts (21 Dec). VB2 builds the Vibe Board from whatever boards the environment holds, every time, and changes no board record.

## Preview today: 504 vibes (VB1 showed 101; live shows about 25)
| Source | In preview | Shown | Not shown, and why |
|---|---|---|---|
| Home Vibe (`vibe_boards`) | 423 (163 approved, 141 source_held, 119 needs_more_rooms) | 347 | 50 duplicate picture, 24 no picture, 2 picture under 800 px |
| Designs (type design, approved) | 57 | 56 | 1 no picture (no current poster render) |
| Inspirational (vibe cards) | 41 | 41 | — |
| Colour palettes | 60 | 60 | — |

## What live will show
- **Live shows about 25 today** because live's boards differ from preview's, and VB1 only read the Inspirational vibes and palettes there.
- **After the republish, live shows every board live holds that passes the same check:**
  - a cover picture that loads on live's storage;
  - at least 800 px on its short side;
  - not a test board, not rejected, and not a repeat of a picture already shown.
- **The checks run on live's own data.** If live holds the same Home Vibe and Design boards as preview, it will show about 500.
- **Pictures must open on live.** Home Vibe and Design pictures are files in Supabase. They only show if live can read them (the same Supabase project) and the board records exist in live's database.
- **Missing records mean no boards.** If live's database never had the `vibe_boards` records or the Design boards, those boards cannot appear. VB2 never invents a board.
- **The first minute after start-up:** the picture check runs in the background. Boards join as their pictures are checked, which takes about a minute for around 500 covers.

## How the Owner checks it on live (Studio → Vibe Board sources)
1. Open **Studio → Vibe Board sources** (Owner or Designer).
2. The four cards say, per source, **"N of M shown"** and why the rest are not shown.
3. **Read the cards like this:**
   - **Home Vibe "0 of 0"** or **Designs "0 of 0":** live's database doesn't have those boards. They need to be brought over from preview (a separate data move, not part of VB2).
   - **Many "Picture doesn't load":** live can't read those files. Check Studio → Asset sync, and that live uses the same Supabase project.
   - **"Being checked":** wait a minute, then press **Re-check pictures**.
4. **Find LUX-22:** in the meeting's Vibe Board, type **burgundy** in the search box. LUX-22 "Burgundy Club" should appear if live has the Designs.
