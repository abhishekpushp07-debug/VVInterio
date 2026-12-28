# Book fonts

These fonts ship with the code. The design books embed them in their PDFs. Nothing is read from the system's fonts.

| File | Family | Licence |
|---|---|---|
| `Cormorant_Garamond_*.ttf`, `CormorantGaramond-*.ttf` | Cormorant Garamond | SIL Open Font License 1.1 |
| `Manrope_*.ttf`, `Manrope-VF.ttf` | Manrope | SIL Open Font License 1.1 |
| `DejaVuSans*.ttf`, `DejaVuSerif.ttf` | DejaVu | Bitstream Vera / DejaVu free licence |
| `FreeSerif.ttf`, `FreeSerifItalic.ttf` | GNU FreeFont (Latin + Devanagari) | GPLv3 with the font exception (embedding in documents is allowed) |

If a file can't be loaded, `bookfonts.py` falls back to DejaVu, and then to a built-in face. Book health shows what each font resolved to.
