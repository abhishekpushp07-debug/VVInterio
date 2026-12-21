# After deploy (production, b2bpe.com): checks for the Owner

## Live order (5 minutes)
1. **Sign in** as Manishankar (`mani@vvinterio.com`, your Owner password).
2. **Live setup opens by itself.** It lists each step and ticks it when it's done. You can reopen it from Studio → Live setup.
3. **Import, one card at a time** (Studio setup → Import library from preview). On each card press **Dry run**, check the counts, type **IMPORT**, then press Import:
   - **Import library**: the card shows "Working… %" and the stage, then **Done**.
   - **Import Home Jewels**: **Done**.
   - **Import Vibe boards**: **Done**.
   If a card says **"Stopped at … · Ref …"**, press **Retry**, or send us the Ref.
4. **Check the two counts on Live setup**. Both should be ticked: **"Vibe Board shows 504 vibes"** and **"Home Jewels shows 372"**.
5. **Open a meeting** with a Veena Vatika family. The Vibe Board header says 504 vibes, and the Home Jewels chapter shows the jewels.

The detailed steps follow below, if you need them.

1. **Sign in as Manishankar** with `mani@vvinterio.com` and the Owner password you saved. The greeting says "Manishankar". The old `owner@vvinterio.test` login no longer works on the live site.
2. **Studio setup → Asset sync.** The top line says **"New uploads are going to Supabase ✓"**. If it says "going to Emergent", stop and tell us the reason shown.
3. **Upload one picture** anywhere (for example a family's "Upload your dream", or Gallery). Go back to Asset sync: it shows under **"Last 10 real uploads"**.
4. **Studio setup → Import library from preview.** This brings in the picture tags, decisions, crops, seen products and look-alikes that preview already read, so the live site never pays to read them again.
   - Press **Dry run**. You see counts (pictures, ones already on live, decisions to copy, boards, crops). Nothing has changed yet.
   - If the counts look right, type **IMPORT** and press **Import**.
   - Changed your mind? Press **Undo this import** on the same card. It puts everything back exactly as it was.
   - (In preview, the button "Publish this library" makes the newest copy. We publish it just before deploy.)
4b. **Home Jewels (same page, lower card "Home Jewels").** Press **Dry run**. It should say **372 jewels in the bundle, 372 to add** (fewer if some are already on live; those are kept exactly as they are). Type **IMPORT** and press **Import Home Jewels**. **Undo this import** takes them out again. Then open a meeting: the **Home Jewels** chapter shows the 372 approved jewels by category, each with its photo and credit.
4c. **Vibe boards (VBL1; same page, card "Vibe boards").**
   - Press **Dry run**. You should see, as "to add": Home Vibe boards **423**, Design boards **57**, Posters **235**, Pictures **1041**. Boards already on live count as "to skip" and are never changed; source boards are usually all "to skip".
   - Type **IMPORT** and press **Import vibe boards**. The card then shows "Quality check is looking at the new pictures…", which changes to "Quality check done" after 1–3 minutes.
   - Open **Studio → Vibe Board sources**. Home Vibe should show 347 included and Designs 56.
   - Open a meeting → **InDesign → Vibe Board**. The header should say **504 vibes**, and Show All should list 504.
   - **Undo this import** removes exactly what it added. If it says "Couldn't read the vibe boards bundle · Ref …" or "Couldn't reach … sample pictures", nothing was imported; send us the Ref.

5. **The live reader switch** (Studio → AI → "LIB1 live"). It stays **Off** on the live site until the import in step 4 is done. After the import, it turns on and reads only pictures added after the first start of the live site, up to ₹200 a month. Turn it Off at any time.
6. **Fresh start** (Studio setup → Fresh start, Owner only), only when you want production to begin from zero customers:
   - Tick: Customers & families, Demo / test entries, and every test or demo society. Veena Vatika (the real one) stays locked as Kept, along with all libraries and staff accounts.
   - Type **FRESH START** and press Start fresh. A restore point is saved first.
   - If needed within 30 days, type **RESTORE** on the last run card to bring the old entries back.
7. **Quick look at the new parts** with one Veena Vatika family:
   - **Gallery full screen:** open any picture and swipe through. It is sharp and has no prices.
   - **Vibe Board:** open a board. The items and the "seen in this picture" names show, and hearts stick.
   - **Notes:** in a meeting, add a numbered note to a room and one to Remarks. Leave the chapter and come back: it is still there. Amounts you type are printed as "(amount discussed)" in the book and never show on the TV.
   - **Upload your dream:** upload a product picture with a caption. It shows in the room and in World of Aesthetics, and opening it shows the caption and tags. Upload a vibe picture: it shows in Vibe Board → "From our meetings". On the TV it shows with no prices and no notes.
8. **/api/health** returns 200. Nothing paid runs at start-up. Every paid switch in Studio → AI is Off unless you turned it on.

## For us (engineering), once the Owner says "deployed"
- Resume the paused preview jobs: `db.settings.deleteOne({id: "jobs_pause"})` in preview (this resumes the LIB1 worker; HJ2 collect and trash archiving are run by hand with their scripts and honour the same note).
- HJ (Home Jewels) bundle moves later, with REL3, and is not part of this import.
