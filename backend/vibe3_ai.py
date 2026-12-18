"""VIBE3 (REQ-1546): AI-made photos for Home vibe rows under the AI-only rule (REQ-1545). Own Owner switch "vibe3" (default OFF, OFF after each batch),
own ledger kind "vibe3_image", own hard cap ₹1,500. Same guard as VIBE2: never under tests, switch on, next call stays under the cap."""
import vibe2_ai as _A

KIND, SWITCH, CAP_INR = "vibe3_image", "vibe3", 1500.0
SOURCE, CREDIT, LICENCE, per_image = _A.SOURCE, _A.CREDIT, _A.LICENCE, _A.per_image


async def spend():
    return await _A.spend(KIND, CAP_INR)


async def switch(on):
    await _A.switch(on, SWITCH)


async def guard():
    await _A.guard(KIND, SWITCH, CAP_INR)


async def gen(prompt, tag):
    return await _A.gen(prompt, tag, KIND, SWITCH, CAP_INR)
