#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../tools/extract-utils")),
)

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.main import ExtractUtils, ExtractUtilsModule

# host_init_verifier rejects HIDL interfaces that are not built from source.
# The services still start through their class.
MTK_INTERFACE_RCS = (
    "vendor/etc/init/atcid.rc",
    "vendor/etc/init/em_hidl_user.rc",
    "vendor/etc/init/loghidlvendorservice.rc",
    "vendor/etc/init/vendor.mediatek.hardware.keymaster_attestation@1.1-service.rc",
    "vendor/etc/init/vendor.mediatek.hardware.log@1.0-service.rc",
    "vendor/etc/init/vendor.mediatek.hardware.mms@1.1-service.rc",
)

blob_fixups: blob_fixups_user_type = {
    # assemble_vintf refuses to override the stock sepolicy version (28.0).
    "vendor/etc/vintf/manifest.xml": blob_fixup().regex_replace(
        r"(?s)[ \t]*<sepolicy>.*?</sepolicy>\r?\n?", ""
    ),
    MTK_INTERFACE_RCS: blob_fixup().regex_replace(
        r"(?m)^[ \t]*interface vendor\.mediatek\..*\n?", ""
    ),
}

module = ExtractUtilsModule(
    "fiji",
    "motorola",
    blob_fixups=blob_fixups,
    # Android 9 blobs do not link against the Android 15 libraries, so copy them
    # as they are instead of turning them into checked Soong modules.
    check_elf=False,
)

if __name__ == "__main__":
    utils = ExtractUtils.device(module)
    utils.run()
