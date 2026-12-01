# SPDX-License-Identifier: Apache-2.0
# Based on twrpdtgen fiji_64, audited against POES29.288-60-6-1-29.
DEVICE_PATH := device/motorola/fiji_64

TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := cortex-a53
TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv7-a-neon
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := cortex-a53
TARGET_BOARD_PLATFORM := mt6765
TARGET_BOOTLOADER_BOARD_NAME := fiji_64
TARGET_NO_BOOTLOADER := true
TARGET_SCREEN_DENSITY := 280

AB_OTA_UPDATER := true
AB_OTA_PARTITIONS := boot dtbo dtb vbmeta system vendor product
BOARD_USES_RECOVERY_AS_BOOT := true
BOARD_BUILD_SYSTEM_ROOT_IMAGE := true
BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 33554432
BOARD_FLASH_BLOCK_SIZE := 131072
BOARD_HAS_LARGE_FILESYSTEM := true
BOARD_USERDATAIMAGE_FILE_SYSTEM_TYPE := f2fs
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
TARGET_COPY_OUT_VENDOR := vendor

# Preserve the complete stock gzip kernel + appended DTB byte for byte.
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/kernel
BOARD_KERNEL_IMAGE_NAME := Image.gz-dtb
BOARD_BOOTIMG_HEADER_VERSION := 1
BOARD_KERNEL_BASE := 0x40000000
BOARD_KERNEL_PAGESIZE := 2048
# The build system adds buildvariant; do not duplicate it here.
BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2
BOARD_MKBOOTIMG_ARGS := --header_version 1 --kernel_offset 0x00080000 --ramdisk_offset 0x11b00000 --second_offset 0x00f00000 --tags_offset 0x07880000
BOARD_MKBOOTIMG_ARGS += --os_version 9.0.0 --os_patch_level 2022-01-01
# Logical DTBO only, for embedding in the recovery boot header v1.
# This is not a replacement image for flashing the dtbo partition.
BOARD_INCLUDE_RECOVERY_DTBO := true
BOARD_PREBUILT_DTBOIMAGE := $(DEVICE_PATH)/prebuilt/recovery-dtbo.img

TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab
TARGET_RECOVERY_DEVICE_DIRS += $(DEVICE_PATH)
BOARD_AVB_ENABLE := false
# No Motorola signing keys; resulting image is an unsigned experiment.
# Boot metadata above matches stock; the recovery userspace is built separately.

TW_THEME := portrait_hdpi
TW_EXTRA_LANGUAGES := true
TW_SCREEN_BLANK_ON_BOOT := true
TW_INPUT_BLACKLIST := "hbtp_vm"
TW_USE_TOOLBOX := false
TW_INCLUDE_REPACKTOOLS := true
# FBE is not needed for exporting pstore to removable storage.
TW_INCLUDE_CRYPTO := false
