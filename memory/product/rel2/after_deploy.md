# After deploy: one page for the Owner (vvinterio.com, about 10 minutes)

Sign in at **vvinterio.com** as **Manishankar** (`mani@vvinterio.com`, your Owner password). The old `owner@vvinterio.test` login does not work on the live site.

## 1. Live setup
It opens by itself after sign-in. If it doesn't, go to **Studio → Live setup**. Each line below ticks itself when it is done. Work from the top down.

## 2. Domain check
The line **"This address reaches the app, so sign-in stays"** must be ticked.
If it isn't, stop here and send us what it says. Don't go on until it is ticked.

## 3. Logo
On **"Brand logo · Use the VV Interio logo"**, press **Use the VV Interio logo**. The logo then shows on the site, the staff app, meetings, the TV, share pages and new PDFs.

## 4. Library
Go to **Studio → Import library from preview**, then the **Import library** card:
1. Press **Dry run** and check the counts. Nothing changes yet.
2. Type **IMPORT** and press **Import**.
3. Wait for **Done**.

## 5. Home Jewels
Go to **Import Home Jewels**, on the same page:
1. Press **Dry run**. It says **"395 jewels in the bundle, N to add"**. N counts only the jewels live doesn't have yet. If live already has the earlier 372, N is the **23 new Pinterest jewels**. The import only adds; it never changes or removes a live jewel. Each import can be undone exactly.
2. Type **IMPORT** and press **Import Home Jewels**.
3. Wait for **Done**.
4. In **Studio → Home Jewels**, **"Show Pinterest jewels"** is ON by default. Turning it OFF hides all Pinterest jewels from meetings at once.

## 6. Vibe boards
Go to **Import Vibe boards**, on the same page:
1. Press **Dry run**.
2. Type **IMPORT** and press **Import vibe boards**.
3. Wait for **Done**. It then says "Quality check done" after 1–3 minutes.

If any card in steps 4–6 says **"Stopped at … · Ref …"**, press **Retry**, or send us the Ref. **Undo this import** on the same card puts everything back exactly as it was.

## 7. Checks (back on Live setup)
Both lines must be ticked:
- **"The Vibe Board shows 504 vibes"**
- **"Home Jewels shows N"**, where N is the number of jewels in the bundle (395 now)

Also check:
- **"New uploads go to Supabase"** is ticked.
- **The live reader is ON** (Studio → AI → LIB1 live, up to ₹200 a month). Every other paid switch stays Off.

## 8. Meeting walk (one Veena Vatika family)
Do these in order:
1. Open the family and press **Present**.
2. Go through every chapter. The Vibe Board header says **504 vibes**, and **Home Jewels** shows the jewels with their photos.
3. Heart two pictures, then go to **Summary**, press **Keep**, and do **Final confirmation**.
4. Back on the profile, press **Create PDF** and then **Download**. The logo is on the cover.
5. The browser or phone **Back** button closes one level at a time. **Leave the meeting** goes to the family profile.
6. Sign out.

If anything shows an error, send us the **Ref** it shows. Done.

---
For us (engineering), once the Owner says "deployed": in preview, delete the pause note with `db.settings.deleteOne({id: "jobs_pause"})` so the preview jobs resume. The checks we accepted stay as they are: the OCR packages, and `.env` in `.gitignore`.
