# Moto e6s (fiji) device tree

Bring-up copy for LineageOS 22.2 / Android 15, based on the public tree at
https://github.com/refrigerador67/android_device_motorola_fiji and adapted for the
Motorola stock build POES29.288-60-6-1-15.

## Current status

- Product target is `lineage_fiji`, with stock Android 9 build identity and shipping API level.
- The product includes generated proprietary modules from `vendor/motorola/fiji/fiji-vendor.mk` when blobs are extracted locally.
- `proprietary-files.txt` contains 1,272 regular-file paths from the stock vendor and product images, with 160 file symlinks declared using `SYMLINK`. Seven vendor mount-point symlinks are added as `install_symlink` modules in `Android.bp`; the stock link map is kept in [stock-vendor-symlinks.txt](stock-vendor-symlinks.txt). The full extraction and boot behavior still need validation.
- Blob extraction uses the LineageOS Python extract-utils interface; `extract-files.sh` and `setup-makefiles.sh` remain compatibility wrappers. In the Android source checkout, run `python3 extract-files.py /path/to/stock-rom.zip`, then `python3 setup-makefiles.py`.
- VNDK 28 is requested for compatibility with the Android 9 stock vendor image.
- Kernel target is ARM64 with Motorola's `fiji_64_defconfig`.
- The stale prebuilt zImage-dtb was omitted; this repository has no kernel binary or proprietary vendor blobs.
- Recovery fstab follows stock slot selection, product, F2FS and AES-256-XTS settings.
- Stock scatter defines `dtbo_a` and `dtbo_b` as 8 MiB each; `BOARD_DTBOIMG_PARTITION_SIZE` matches that limit. DTBO generation and OTA integration remain unverified, so `dtbo` is not listed in `AB_OTA_PARTITIONS` yet.
- The GitHub Actions workflow is manual-dispatch and kernel-only; it does not build the ROM.
- The workflow applies the patches in `patches/kernel` to Motorola's source before building. The tunnel-name suffix uses the destination buffer size with `strlcat`, fixing the GCC `stringop-overflow` build failure without disabling that warning.
- Build diagnostics (`build.log` and `.config`, when available) are uploaded even on failure, separately from successful kernel outputs.
- The Motorola `fiji_64.dts` is a plugin overlay. The manual kernel workflow enables its Kconfig target and saves `fiji_64.dtb`; it does not package an Android `dtbo.img`.

This is an early bring-up tree, not a boot-tested Android 15 port. The stock is Android 9 with Linux 4.9.117; Android 15 kernel compatibility work, vendor interface validation, SELinux policy, and proprietary symlink/required-file validation remain. Do not treat a kernel workflow artifact as a flashable boot image.

## Android 15 build configuration

`BOARD_BUILD_SYSTEM_ROOT_IMAGE` is obsolete in Android 15 and must not be set.
`BOARD_SEPOLICY_VERS` is platform-owned and read-only; setting it to the stock
vendor's `28.0` policy version does not provide Android 15 policy compatibility.
The stock build description uses the current `BuildDesc` property override;
the legacy `PRIVATE_BUILD_DESC` key is rejected by LineageOS 22.2's property generator.

LineageOS 22.2 does not sync the VNDK 28 snapshot required by this product.
Copy `manifests/fiji-vndk.xml` into `.repo/local_manifests/` in your Android
checkout and run `repo sync prebuilts/vndk/v28`. The manifest pins AOSP's
Android 13 snapshot, and `Android.bp` declares the matching
`com.android.vndk.v28` APEX using the platform VNDK defaults. This restores
the dependency; it does not validate stock HAL compatibility with Android 15.

## Kernel source

Motorola source: https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/Pie-9-release-POES
The local manifest snippet in manifests/fiji-kernel.xml places it at kernel/motorola/fiji.

For a local ROM/kernel build, apply the same source fixes used by Actions from
the Android checkout root after syncing the kernel:

```sh
git -C kernel/motorola/fiji apply --check "$PWD"/device/motorola/fiji/patches/kernel/*.patch
git -C kernel/motorola/fiji apply "$PWD"/device/motorola/fiji/patches/kernel/*.patch
```

The workflow's Python 3 DCT conversion and host-compiler compatibility steps
are still specific to its Ubuntu build environment.


## Stock recovery layout

The stock scatter table lists `boot_a` and `boot_b` but no standalone `recovery` partition. The ROM package includes `ramdisk-recovery.img`. Keep `BOARD_USES_RECOVERY_AS_BOOT := true` for this A/B layout; the `/recovery` line in the vendor fstab is not evidence of a dedicated partition.

## Driver source review

See [the driver review](docs/driver-review.md) for the expanded scan, confirmed
fixes, reproducible host checks, and remaining validation limits.
