# Build ClashMeta-T for Android 2.11.38

Use the archives in `docs/releases/v1.0.0/android/source/` with their published SHA-256 checksums. The Android application sources, the scanner patch, the shared-core overlays, the dependency locks and the build entry point are in `candidate-source-inputs.zip`. The app sources derive from CM-TFA's locked 2.11.37 release. `mihomo-pinned-source.zip` is the exact shared Mihomo input. The rules archive contains the licensed data used by the build and its verification manifest.

1. Extract `candidate-source-inputs.zip` into a fresh directory. Keep the `overlay/` directory intact. Populate `<handoff>/references/android/SOURCE-LOCK.json` from `android/SOURCE-LOCK.json` and `<handoff>/references/android/downloads/` with the three named assets from that lock. Their checksums are checked before staging.
2. Obtain local Git objects for the locked Mihomo commit and the locked CM-TFA release tag. Put the Mihomo checkout at `<build-cache>/JZH/MT-Core/cache/sources/<mihomo-commit>/pristine`. The Android source pack includes the old corresponding sources, and the build verifies them against Git objects.
3. Prepare a Windows Android build cache with the pinned dependencies. The `tools/cmtfa/windows_toolchain.py` in the Android corresponding source gives the SDK, NDK, JDK and Gradle tool versions. This release uses Go 1.26.11, Gradle 8.10.2 and the pinned SDK toolchain. Populate the Gradle and Go dependency caches using the repositories and module locks in the sources before starting the offline build.
4. Extract `android-rule-data.zip` into a fresh directory. Keep `windows-core-lock/manifest.json`, `candidate.mod` and `candidate.sum` together. Put the Windows release's [core source inputs](../../windows/source/candidate-source-inputs.zip) in that directory as `candidate-source-inputs.zip`. The Android build checks the module files and the shared runtime source against the Windows lock.
5. Build the production package name without a signing key. From the unpacked overlay, run the command below using your local paths.

```powershell
python scripts/build_all.py --pinned --platform android --offline --android-unsigned-release 2.11.38 --handoff <handoff> --local-app-data <build-cache> --android-cache <android-cache> --android-tag-repo <cmtfa-tag-repo> --windows-release-core <windows-core-lock>/manifest.json --android-rule-data <rule-data>
```

The build produces a manifest, the unsigned ARM64 APK, pinned sources and a resolved dependency graph. Anyone can sign their local APK for local installation. A compatible in-place update for an existing release requires the existing app's signing identity. The original release signing key and credentials are held separately.

The published manifest records the exact signed release bytes. Toolchain metadata and signing can affect the archive's digest. Use the published SHA-256 to verify downloaded release files.
