"""Replay the public evidence. Run with --live for a read-only web record check."""
import argparse
import csv
import json
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = "https://poidh.xyz/base/bounty/1614"
ARB = "https://poidh.xyz/arbitrum/bounty/351"


def require(condition, text):
    if not condition:
        raise ValueError(text)


def seconds(start, end):
    def utc(s):
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (utc(end) - utc(start)).total_seconds()


def classify(chain_event, web_matches):
    """Decide what to check next. This function never submits anything."""
    if web_matches > 1:
        return "AMBIGUOUS"
    if chain_event and web_matches == 1:
        return "LISTED"
    if chain_event:
        return "WAIT_FOR_INDEX"
    if web_matches:
        return "VERIFY_EVENT"
    return "CHECK_RECEIPT"


def check_sample(data):
    with (ROOT / "feed.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 100, "expected one hundred listings")
    ids = {(x["network"], x["onchain_id"]) for x in rows}
    require(len(ids) == len(rows), "duplicate listing")
    require(all(x["deadline"] == "null" and x["in_progress"] == "1" for x in rows), "sample changed")
    require(sum(int(x["time_phrase"]) for x in rows) == 25, "changed phrase tally")
    target = next(x for x in rows if x["web_id"] == "1614" and x["network"] == "8453")
    due = datetime.fromtimestamp(int(target["created_unix"]) + 7 * 86400, timezone.utc)
    require(due.isoformat() == "2026-12-24T21:52:47+00:00", "relative close time")
    print("100 unique listings • 100 null deadlines • 25 language flags")
    print("Base web 1614 • seven days after creation •", due.isoformat())
    t = data["case"]["chainTime"]
    samples = data["samples"]
    require([seconds(t, x["observedUTC"]) for x in samples] == [41, 72], "sample times")
    require([x["entries"] for x in samples] == [52, 53], "sample sizes")
    decisions = [classify(True, x["matches"]) for x in samples]
    require(decisions == ["WAIT_FOR_INDEX", "LISTED"], "incorrect classification")
    require(classify(False, 1) == "VERIFY_EVENT", "missing event")
    require(classify(True, 2) == "AMBIGUOUS", "ambiguous web match")
    require(classify(False, 0) == "CHECK_RECEIPT", "missing receipt")
    print("Historical observations • +41s", decisions[0], "• +72s", decisions[1])


def inspect_trace(row, live):
    path = row["url"]
    require(path in {BASE, ARB}, "unexpected destination")
    require(row["weiBefore"] == row["weiAfter"] == "0", "check balances")
    require(row["share"] == path + "?claim=" + str(row["claimOnWeb"]), "check share link")
    print("Chain", row["network"], "• claim", row["claimOnChain"], "• web", row["claimOnWeb"])
    if not live:
        return
    req = Request(path + "/data", headers={"User-Agent": "Cedarloop-Receipt-Reader/1.0"})
    with urlopen(req, timeout=20) as response:
        require(response.geturl() == req.full_url, "unexpected redirect")
        current = json.loads(response.read(4_000_000))
    require(current["chainId"] == row["network"], "unexpected network")
    require(current["onChainId"] == row["bountyOnChain"], "different bounty")
    matches = [c for c in current["claims"]
               if c["title"] == row["title"] and c["uri"] == row["uri"]
               and sha256(c["description"].encode()).hexdigest() == row["descriptionSHA256"]]
    require(len(matches) == 1, "expected one matching public record, check the explorer link")
    require(matches[0]["claimId"] == row["claimOnWeb"], "web ID changed")
    print("One public title, description and proof match •", row["share"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="also check each public poidh /data listing once")
    options = parser.parse_args()
    trace = json.loads((ROOT / "trace.json").read_text(encoding="utf-8"))
    check_sample(trace)
    for record in (trace["case"], trace["report"]):
        if record:
            inspect_trace(record, options.live)

