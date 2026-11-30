# Driver review for fiji

Source reviewed: Motorola `kernel-mtk`, `Pie-9-release-POES`, commit
`4bd209ba525039bf48dab156dddbb736da1551df`, with this device tree's kernel patches.
This is a source review and host simulation of selected helpers, not hardware
validation or a certification that every driver is correct.

## Scope and tools

A pattern inventory traversed all 26,489 C/header files under `drivers/` and
`sound/` (24,612 under `drivers/`). It looks for overlapping formatting,
`PAGE_SIZE` used after a destination offset, and destination `sizeof` expressions
that need a type check. The last category includes legitimate fixed arrays;
a match is a review candidate, not a confirmed defect.

Cppcheck 2.17.1 is also used across `drivers/` and `sound/`, with warning and
portability checks, one preprocessor configuration per translation unit, and
reduced branch-analysis limits. This is exploratory analysis without a complete
kernel compilation database: kernel-specific macros can prevent parsing and
GNU C extensions produce portability warnings. Findings require manual review;
files/configurations the tool cannot parse are not validated. The individual
analyses of `drivers/misc/mediatek/base/power/spm/mt6761/mtk_spm_fs.c` and its
`mt6765` counterpart were stopped after several minutes without completing;
these power-management files remain inconclusive. They are excluded from the
repeatable broad command below, and still included in the pattern inventory.

Priorities for manual review were the fiji defconfig, the compiler failure logs,
and matching touchscreen, input, sensor, and memory-boundary code. Platform
power, camera, networking, USB, and unrelated architectures are included in the
automated sweep; their hardware behavior has not been tested.

## Confirmed fixes added by the expanded review

| Area | Confirmed issue | Change |
| --- | --- | --- |
| Ilitek test ordering | `memset` clears 50 bytes of 50 integers; capacity checks accept the first invalid index | Clear the full array and reject capacity-sized indices |
| Ilitek INI sections | Half of `seq_item` remains stale; section/key capacities permit a one-past-end access; debug message reads the next section | Clear the whole table, tighten bounds, and log the inserted section |
| Ilitek CSV names | A 1 MiB CSV-data capacity is used for 128-byte filename/frame buffers | Use each destination's actual size |
| Ilitek result/proc output | `snprintf` counts beyond actual writes; delta output starts at the user's read-size offset; copies ignore the requested read length | Count actual output and use `simple_read_from_buffer` for the affected proc readers |
| Three Focaltech variants | Diagnostic appends pass a full page after a buffer offset; reset commands stage unbounded input in smaller arrays | Append with remaining capacity and compare the fixed reset command directly within received input |
| Focaltech filenames | Firmware stores use page-sized string copies into smaller names; the factory-test store lacks length validation | Copy the validated byte count and validate the test filename before indexing/copying, and reject joined paths that exceed their buffers |
| Virtual-key setup | Unchecked signed key count controls fixed-array copies | Reject invalid counts/pointers and use element sizes |
| Step-sign sensor sysfs | Output buffer is read without first being initialized, with overlapping formatting | Return `-EOPNOTSUPP` for this unimplemented read instead of producing undefined data |
| MSG28xx notch table | Loop bound uses 40 bytes for a 10-element integer array | Use `ARRAY_SIZE` |

The changes are in patches 0006–0009. Earlier patches cover the tunnel append,
Focaltech fingerprint version string, conntrack marker, keypad indentation,
virtual-key formatter, and Focaltech INI string comparator.

## Validation and repeatable checks

After applying all patches to the kernel checkout:

```sh
python3 tests/test-driver-fixes.py /path/to/kernel
python3 scripts/scan-driver-patterns.py /path/to/kernel > driver-patterns.json
cppcheck --check-level=reduced --enable=warning,portability --max-configs=1 --library=posix \
    --template=gcc --quiet -j3 \
    -i /path/to/kernel/drivers/misc/mediatek/base/power/spm/mt6761/mtk_spm_fs.c \
    -i /path/to/kernel/drivers/misc/mediatek/base/power/spm/mt6765/mtk_spm_fs.c \
    /path/to/kernel/drivers /path/to/kernel/sound \
    2> driver-cppcheck.log
```

The host tests extract the patched functions instead of copying their
implementations. Eight cases cover Ilitek index/reset/page boundaries,
Focaltech read/write diagnostic truncation in three variants, invalid key counts,
Ilitek proc reads with small caller buffers, the MSG28xx notch lookup, and long Focaltech INI/result paths.
The entire nine-patch series was also applied together to clean Motorola source,
and all eight tests passed against that reconstructed tree.
They compile with warnings as errors, AddressSanitizer, and UBSan. Hardware I/O
and kernel locks are stubbed. They do not replace an ARM64 kernel build.

The workflow runs these tests before compiling and uses `make -k` to expose
independent errors in a single build while still failing when compilation fails.
It saves diagnostics on failure. Full kernel/ROM compilation and device boot,
interrupts, suspend/resume, sensor, camera, audio, modem, and peripheral testing
are still required.

## Interpreting remaining alerts

Do not automatically patch every Cppcheck warning. For example, the reported
`nPattern` use in MSG28xx is initialized in the first loop iteration; the ACCDET
`err` report overlooks a nonempty static attribute array; AEE and LKDTM contain
intentional fault-injection code. GNU `void *` arithmetic is also accepted by
the kernel compiler. Other alerts in drivers unrelated to fiji remain review
candidates, not verified fiji defects. The sweep does not prove the absence of
further bugs or cover every preprocessor branch.
