# NoteCraft for Android (unofficial community build)

Android arm64-v8a APK of **[NoteCraft](https://github.com/AlienTechSoftware/notecraft)** —
an open-source, clean-room recreation of the OneNote notebook experience, written in pure Rust
(`egui`/`eframe`). Notes, sections, pages and attachments are stored as ordinary folders and files
on the device; there is no NoteCraft server or account.

This repository does **not** patch or fork NoteCraft. It only pins an upstream release tag and
builds the APK from upstream's own official Android crate and scripts.

## How the port is built

Upstream already ships the Android port in its own tree:

- `android/Cargo.toml` — crate `notecraft-android`, `cdylib` `libnotecraft_android.so` (NativeActivity + small Java bridge in `android/java/com/alientechsoftware/notecraft/`)
- `android/AndroidManifest.xml`, `android/res/` — manifest, theme, launcher icon (from `assets/brand/notecraft-256.png`)
- `android/ci-setup.sh` — GitHub `ubuntu-latest` runner setup (NDK 27.2.12479018, SDK platform android-35, build-tools 35.0.0, Rust target `aarch64-linux-android` for the pinned toolchain in `rust-toolchain.toml`, `cargo-ndk` 4.1.2)
- `android/build.sh` — `cargo ndk build --release --locked -p notecraft-android`, stages licences and the Welcome notebook, compiles resources with `aapt2`, Java with `javac`/`d8`, strips and packs the `.so`, aligns with `zipalign -P 16` and signs with `apksigner`

The workflow [`.github/workflows/build-android.yml`](.github/workflows/build-android.yml) is
`workflow_dispatch`-only. It checks out this repo and upstream `AlienTechSoftware/notecraft` at the
requested `upstream_tag` (default `v0.0.42`), runs `android/ci-setup.sh` and `android/build.sh`
unchanged inside the upstream checkout, verifies the resulting APK (`aapt2 dump badging`,
`apksigner verify --print-certs`, `zipalign -c -P 16 4`, `llvm-readelf` on the native library),
then:

1. publishes a standalone GitHub Release on this repo (tag `v<version>`, default `v0.0.42`) with
   `notecraft-<version>-android-arm64.apk` and `SHA256SUMS.txt`;
2. uploads the same APK as `notecraft-<version>-android-arm64.apk` into the shared ArtCraft suite
   feed release `v2026.12.22` on `tzhazuma/artcraft-android` via
   [`scripts/publish-suite-asset.py`](scripts/publish-suite-asset.py), which also refreshes that
   release's `SHA256SUMS.txt` from GitHub's asset digests.

No Gradle is involved; the build uses only the Android SDK command-line tools.

## App identity

| Field | Value |
|---|---|
| Package | `com.alientechsoftware.notecraft` |
| Version / versionName | `0.0.42` (matches upstream workspace version) |
| versionCode | `42` (`MAJOR*1000000 + MINOR*1000 + PATCH`, per upstream `android/build.sh`) |
| ABI | `arm64-v8a` only |
| minSdk / targetSdk | 26 / 35 |
| Native library | `lib/arm64-v8a/libnotecraft_android.so` |

The APK is signed in release mode with v1, v2 and v3 signatures.

## Signing and updates

Every build is signed with one persistent release key (PKCS#12, RSA 3072, alias `notecraft`) so
that future upstream versions can be installed as in-place updates over an earlier install without
losing notebooks. The keystore is never committed to this repository: it is stored base64-encoded
in the repository's `NOTECRAFT_KEYSTORE_B64` Actions secret, with its password in
`NOTECRAFT_KEYSTORE_PASSWORD`. The certificate SHA-256 fingerprint is:

```
9F:2F:5C:D8:7E:D0:C6:E6:98:78:AB:B1:7E:73:48:95:BD:60:D4:DD:33:5A:77:BD:31:1A:BF:63:F2:C4:00:65
```

Cross-repo publishing to the suite feed uses a separate `SUITE_FEED_TOKEN` Actions secret.

## Downloading

- Latest standalone release: <https://github.com/tzhazuma/notecraft-android/releases/latest>
- Shared suite feed: <https://github.com/tzhazuma/artcraft-android/releases/tag/v2026.12.22>

## Verification status

CI verifies package metadata, signing certificates, alignment and ELF architecture of every APK.
The APK has **not** been tested on a physical Android device.

## Licence and attribution

NoteCraft is developed by [AlienTechSoftware](https://github.com/AlienTechSoftware/notecraft) and
licensed under MIT OR Apache-2.0. This repository contains only build automation and documentation;
the app itself is built unmodified from upstream sources. This is an unofficial community build,
not affiliated with or endorsed by the NoteCraft authors or ArtCraft.
