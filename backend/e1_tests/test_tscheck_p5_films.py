LINKS = ["https://www.youtube.com/watch?v=dQw4w9WgXcQ", "https://youtu.be/jNQXAC9IVRw", "https://www.youtube.com/shorts/9bZkp7q19f0"]


def test_films_links_play_roles(owner, consultant):
    made = []
    vids = {"dQw4w9WgXcQ", "jNQXAC9IVRw", "9bZkp7q19f0"}
    for f in owner.get("/films").json()["films"]:  # QA1 (isolation): another suite's leftover copy of these test links blocks the add (409)
        if f.get("video_id") in vids and not f.get("archived"):
            owner.patch(f"/films/{f['id']}", json={"archived": True})
    try:
        for u in LINKS:
            r = owner.post("/films", json={"url": u, "tags": {"category": "tscheck-p5"}})
            assert r.status_code == 200, r.text
            j = r.json(); made.append(j["id"])
            assert j["title"] and j["thumbnail"] and "youtube-nocookie.com" in j["embed"]
        bad = owner.post("/films", json={"url": "https://vimeo.com/123456"})
        assert bad.status_code == 400
        priv = owner.post("/films", json={"url": "https://www.youtube.com/watch?v=aaaaaaaaaaa"})
        assert priv.status_code == 400 and "can't be played here" in priv.text, priv.text
        fid = made[0]
        before = next(f for f in owner.get("/films").json()["films"] if f["id"] == fid)["plays"]
        owner.post(f"/films/{fid}/play"); owner.post(f"/films/{fid}/play")
        after = next(f for f in owner.get("/films").json()["films"] if f["id"] == fid)["plays"]
        assert after == before + 2
        assert consultant.post("/films", json={"url": "https://youtu.be/M7lc1UVf-VE"}).status_code == 403
        assert consultant.patch(f"/films/{fid}", json={"archived": True}).status_code == 403
        st = owner.get("/films/youtube/status").json()
        assert st["configured"] is False and "needs the owner's Google login setup" in st["message"]
    finally:
        for i in made:
            owner.patch(f"/films/{i}", json={"archived": True})
