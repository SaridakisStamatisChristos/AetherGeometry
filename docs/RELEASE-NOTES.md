# v1.0.0rc1 — Initial release candidate

- Shared CPU geometry engine, typed scientific contracts and local workstation.
- Explicit precision/repair/welding semantics and conservative mesh volume policy.
- Original twelve-example gallery, portable source bundles and durable workspace revisions.
- Native Windows/Ubuntu hash-locked installers and installed-wheel qualification.
- MIT license, dependency notices and generated wheel SBOM evidence.

The executable candidate ae20e57b51901e10b37f6ae709221f8bb859942e passed all four installed Windows/Ubuntu × Python 3.11/3.12 lanes, scoped verification, and real Chromium inside an isolated Linux network namespace. The exact evidence and raw benchmark samples are in [qualification-ae20e57.json](evidence/qualification-ae20e57.json).

The medium workload correctness gates passed; 8/10 timing targets were met. 10k convex hull median 3.316 s versus 2 s target; 10k Delaunay median 6.827 s versus 3 s target. These are engineering targets, not claims of SOTA. Comprehensive visual review, additional adversarial cases and full stable-release evidence remain open in [ACCEPTANCE.md](ACCEPTANCE.md).

This is a release candidate, not full v1.0 certification. The version designation is owner-authorized; no publication to a package registry or GitHub Releases is implied. G–L remain preserved, not implemented.
