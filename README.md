# Moto e6s (fiji) device tree

Bring-up copy for LineageOS 22.2 / Android 15, based on the public tree at
https://github.com/refrigerador67/android_device_motorola_fiji and adapted for the
Motorola stock build POES29.288-60-6-1-15.

## Current status

- Product target is `lineage_fiji`, with stock Android 9 build identity and shipping API level.
- The product includes generated proprietary modules from `vendor/motorola/fiji/fiji-vendor.mk` when blobs are extracted locally.
- `proprietary-files.txt` contains 1,199 paths from the stock vendor and product images. Files that the Android 15 build installs itself (shell tools, SELinux policy, passwd/group, AOSP default HAL modules) are left out to avoid duplicate rules. Seven vendor mount-point symlinks are added as `install_symlink` modules in `Android.bp`; the stock link map is kept in [stock-vendor-symlinks.txt](stock-vendor-symlinks.txt).
- Blob extraction uses the LineageOS Python extract-utils interface; `extract-files.sh` and `setup-makefiles.sh` remain compatibility wrappers. In the Android source checkout, run `python3 extract-files.py /path/to/stock-rom.zip`, then `python3 setup-makefiles.py`.
- VNDK 28 is requested for compatibility with the Android 9 stock vendor image. LineageOS 22.2 does not sync it: copy `manifests/fiji-vndk.xml` to `.repo/local_manifests/` and run `repo sync prebuilts/vndk/v28`.
- Blobs are copied without ELF dependency checks (`check_elf=False`). Their runtime library dependencies are not validated.
- The stock VINTF manifest declares target level 3, which LineageOS 22.2 has no matrix for. The full `droid`/OTA VINTF check is expected to fail until this is addressed.
- Kernel target is ARM64 with Motorola's `fiji_64_defconfig`.
- The stale prebuilt zImage-dtb was omitted; this repository has no kernel binary or proprietary vendor blobs.
- Recovery fstab follows stock slot selection, product, F2FS and AES-256-XTS settings.
- Stock scatter defines `dtbo_a` and `dtbo_b` as 8 MiB each; `BOARD_DTBOIMG_PARTITION_SIZE` matches that limit. DTBO generation and OTA integration remain unverified, so `dtbo` is not listed in `AB_OTA_PARTITIONS` yet.
- The GitHub Actions workflow is manual-dispatch and kernel-only; it does not build the ROM.
- The Motorola `fiji_64.dts` is a plugin overlay. The manual kernel workflow enables its Kconfig target and saves `fiji_64.dtb`; it does not package an Android `dtbo.img`.

This is an early bring-up tree, not a boot-tested Android 15 port. The stock is Android 9 with Linux 4.9.117; Android 15 kernel compatibility work, vendor interface validation, SELinux policy, and proprietary symlink/required-file validation remain. Do not treat a kernel workflow artifact as a flashable boot image.

## Kernel source

Motorola source: https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/Pie-9-release-POES
The local manifest snippet in manifests/fiji-kernel.xml places it at kernel/motorola/fiji.


## Stock recovery layout

The stock scatter table lists `boot_a` and `boot_b` but no standalone `recovery` partition. The ROM package includes `ramdisk-recovery.img`. Keep `BOARD_USES_RECOVERY_AS_BOOT := true` for this A/B layout; the `/recovery` line in the vendor fstab is not evidence of a dedicated partition.
