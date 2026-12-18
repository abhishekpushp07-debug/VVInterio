"""MBR6 (REQ-1584): AI-made photos for room boards' truth needs (mbr6/needs.json) and the held boards. Own Owner switch "mbr6" (default OFF, OFF after each batch),
own ledger kind "mbr6_image", own hard cap ₹800. Same guard as VIBE2/VIBE3: never under tests, switch on, next call stays under the cap."""
import vibe2_ai as _A

KIND, SWITCH, CAP_INR = "mbr6_image", "mbr6", 800.0
SOURCE, CREDIT, LICENCE, per_image = _A.SOURCE, _A.CREDIT, _A.LICENCE, _A.per_image


async def spend():
    return await _A.spend(KIND, CAP_INR)


async def switch(on):
    await _A.switch(on, SWITCH)


async def guard():
    await _A.guard(KIND, SWITCH, CAP_INR)


async def gen(prompt, tag):
    return await _A.gen(prompt, tag, KIND, SWITCH, CAP_INR)
