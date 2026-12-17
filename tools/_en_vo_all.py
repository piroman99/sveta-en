"""Voice the rest of the EN line unattended: ordinary_day + stayed, until nothing
is missing (or the PlusVibe balance gets too low).

    python3 tools/_en_vo_all.py            # run
    python3 tools/_en_vo_all.py dry        # report only

Every pass calls tools/_en_vo_gen.py with VO_CAP (ruble cap per pass) and logs to
_work/vo_all.log. Segments that failed on the platform side are retried by the
next pass — the generator is idempotent by sig = md5(text|role|voice|style).
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "_work")
LOG = os.path.join(WORK, "vo_all.log")
GEN = os.path.join(HERE, "_en_vo_gen.py")
PY = sys.executable or "python3"
STORIES = ("ordinary_day", "stayed")
CAP = os.environ.get("VO_CAP", "250")
MIN_BAL = 20.0
PASSES = 4

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(ROOT)), "novella",
                                "zaryanka", "tools"))
if not os.environ.get("PLUSVIBE_API_KEY"):
    kp = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "novella",
                      "zaryanka", ".pv_key")
    if os.path.exists(kp):
        os.environ["PLUSVIBE_API_KEY"] = open(kp, encoding="utf-8").read().strip()


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def missing(story):
    """How many segments of the story have no up-to-date mp3 yet."""
    out = subprocess.run([PY, GEN, story], cwd=ROOT,
                         capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "не хватает" in line or "missing" in line.lower():
            return line.strip()
    return out.strip().splitlines()[-1] if out.strip() else "?"


def balance():
    try:
        import pv
        b = pv.balance()
        return float(b.get("balance_rub", 0))
    except Exception as e:
        return -1.0


def main():
    dry = len(sys.argv) > 1 and sys.argv[1] == "dry"
    log("start: cap %s RUB per pass, stories %s" % (CAP, ", ".join(STORIES)))
    for p in range(1, PASSES + 1):
        left = False
        for st in STORIES:
            bal = balance()
            log("pass %d / %s: balance %.2f RUB" % (p, st, bal))
            if bal >= 0 and bal < MIN_BAL:
                log("balance too low, stop")
                return
            if dry:
                log("%s: %s" % (st, missing(st)))
                continue
            env = dict(os.environ, VO_CAP=CAP)
            r = subprocess.run([PY, GEN, st, "go"], cwd=ROOT,
                               capture_output=True, text=True, env=env)
            tail = [l for l in r.stdout.splitlines() if l.strip()][-6:]
            for l in tail:
                log("  " + l)
            if r.returncode:
                log("  exit %d" % r.returncode)
                for l in (r.stderr or "").splitlines()[-4:]:
                    log("  ERR " + l)
            if "не хватает" in r.stdout or "STOP" in r.stdout:
                left = True
        if dry:
            return
        if not left and p > 1:
            break
    log("done: balance %.2f RUB" % balance())


if __name__ == "__main__":
    main()
