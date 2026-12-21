"""Preserve trial 01 and independently build or check the expanded exclusion set."""

import argparse

from scripts.dfm16_v13.expansion import exclude, readback, trial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "check"))
    args = parser.parse_args()
    trial.OUT = trial.ROOT.parent / "sampled_dfm16_v13_trial02"
    trial.AUDIT = trial.ROOT / "trial-02"
    trial.EXCLUSIONS = exclude.OUT / "exclusions-02.jsonl"
    trial.EXCLUSION_PIN = (
        "b4122bd709b907fd667942f22a5f855247b7c72c26797aac97fc4c82c52637a1"
    )
    exclude.main(exclude.expanded, "exclusions-02")
    if args.action == "build":
        trial.main()
    readback.main()


if __name__ == "__main__":
    main()
