/*
 * Copyright (C) 2026 The LineageOS Project
 *
 * SPDX-License-Identifier: Apache-2.0
 */

// libmulticam_video_optical_zoom from this image exports
// ARC_MCVOZ_EnableDistortionCorrection and not this entry point.
// libarcmulticamsat passes a handle and a 16-byte config, logs the
// result, and continues, so a success return keeps the library loadable.
// Rotation correction itself does not run.

extern "C" int ARC_MCVOZ_EnableRotationCorrection(void* /*handle*/,
                                                  const void* /*config*/) {
    return 0;
}
