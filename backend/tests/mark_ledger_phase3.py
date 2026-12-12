"""One-off: record Phase-3 (price calculator) ledger evidence for pockets actually met and tested (iteration 4 + main-agent tests)."""
from smoke_api import call, login

E = "Phase 3 calculator test 2026-12-12 (testing agent iteration 4, test_vv_phase3_calculator.py 16/16, test_pricing.py): "
VERIFIED = {
    "P13.16": "calculator 'Book a free consultation' needs only name + one 10-digit Indian mobile + city; enquiry created and linked to the estimate.",
    "P13.19": "calculator enquiry re-submitted within 10 minutes returns the same enquiry reference (duplicate=true); one enquiry kept.",
    "P27.11": "calculator estimates store their rate-book version; after a publish the share link keeps original totals and version, new estimates use the new version.",
    "P27.15": "calculator GST %, city factors, contingency limits and rounding live in the versioned rate book; Owner/Estimator publish, Owner marks reviewed (starter banner removed).",
}

if __name__ == "__main__":
    T = login("owner@vvinterio.test")
    for pid, note in VERIFIED.items():
        s, d = call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": E + note}, T)
        print(pid, s, d.get("status"))
    print(call("GET", "/ledger", token=T)[1]["counts"])
