# Target wheel locks

The 12 lockfiles were resolved from binary wheels in actual Windows and Ubuntu Python 3.11/3.12 jobs, [run 47520972382](https://github.com/SaridakisStamatisChristos/AetherGeometry/actions/runs/47520972382). Each line pins the distribution version and SHA-256 of the wheel downloaded in that lane. No source-distribution fallback is permitted. Core, studio and test/build dependency sets are separate.

These are x86-64 target locks; other architectures are not qualified. The Linux locks were resolved on Ubuntu 22.04. Platform compatibility and actual offline installs must still be verified independently. The project wheel is built separately and verified against its generated SHA-256 manifest. The local manifest protects against accidental corruption, not an attacker controlling both manifest and wheel.
