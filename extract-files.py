#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import os
import subprocess
import tempfile
from os import path

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import (
    lib_fixups,
)
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.tools import (
    patchelf_version_path_map,
)
from extract_utils.utils import (
    run_cmd,
)


def _llvm_nm():
    clang_root = path.abspath(path.join(
        path.dirname(__file__), '..', '..', '..',
        'prebuilts', 'clang', 'host', 'linux-x86'))
    candidates = sorted(
        path.join(clang_root, entry, 'bin', 'llvm-nm')
        for entry in os.listdir(clang_root)
        if entry.startswith('clang-r')
    )
    for candidate in reversed(candidates):
        if path.isfile(candidate):
            return candidate
    raise RuntimeError('llvm-nm not found')


def rename_libcxx_ndk_namespace(ctx, file, file_path, *args, **kwargs):
    # __ndk1 mangles as 6__ndk1. The libc++ this tree ships uses __1.
    # A zdl symbol is defined by another blob in this image and keeps
    # the token that blob exports.
    out = subprocess.check_output(
        [_llvm_nm(), '-D', '--undefined-only', file_path],
        text=True,
    )
    pairs = []
    for line in out.splitlines():
        parts = line.split()
        if not parts:
            continue
        name = parts[-1].split('@')[0]
        if '6__ndk1' not in name or 'zdl' in name:
            continue
        new = name.replace('6__ndk1', '3__1')
        if new != name:
            pairs.append((name, new))
    if not pairs:
        return

    map_file = tempfile.NamedTemporaryFile('w', delete=False)
    try:
        for old, new in pairs:
            map_file.write(f'{old} {new}\n')
        map_file.close()
        run_cmd([
            patchelf_version_path_map['0_18'],
            '--rename-dynamic-symbols', map_file.name,
            file_path,
        ])
    finally:
        os.unlink(map_file.name)

blob_fixups: blob_fixups_user_type = {
    'vendor/lib64/vendor.qti.hardware.camera.postproc@1.0-service-impl.so': blob_fixup()
        .binary_regex_replace(b'\x9A\x0A\x00\x94', b'\x1F\x20\x03\xD5'),
    'vendor/lib64/camera/components/com.mi.node.watermark.so': blob_fixup()
        .add_needed('libpiex_shim.so'),
    'vendor/lib64/libarcmulticamsat.so': blob_fixup()
        .add_needed('libarcmulticamsat_shim.so'),
    'vendor/lib/libaudioroute_ext.so': blob_fixup()
        .replace_needed('libaudioroute.so', 'libaudioroute-v34.so'),
    'vendor/lib/libmmcamera_faceproc.so': blob_fixup()
        .clear_symbol_version('__aeabi_memcpy')
        .clear_symbol_version('__aeabi_memset')
        .clear_symbol_version('__gnu_Unwind_Find_exidx'),
    (
        'vendor/lib64/libalAILDC.so',
        'vendor/lib64/libalLDC.so',
        'vendor/lib64/libalhLDC.so',
    ): blob_fixup()
        .clear_symbol_version('AHardwareBuffer_allocate')
        .clear_symbol_version('AHardwareBuffer_describe')
        .clear_symbol_version('AHardwareBuffer_lock')
        .clear_symbol_version('AHardwareBuffer_release')
        .clear_symbol_version('AHardwareBuffer_unlock'),
    (
        'vendor/lib64/libMIAIHDRhvx_interface.so',
        'vendor/lib64/libarcsoft_hdrplus_hvx_stub.so',
        'vendor/lib64/libarcsoft_super_night_raw.so',
        'vendor/lib64/libmialgo_rfs.so',
    ): blob_fixup()
        .clear_symbol_version('remote_handle_close')
        .clear_symbol_version('remote_handle_invoke')
        .clear_symbol_version('remote_handle_open')
        .clear_symbol_version('remote_register_buf')
        .clear_symbol_version('remote_register_buf_attr'),
    (
        'vendor/lib/camera/components/com.qti.stats.aec.so',
        'vendor/lib/camera/components/com.qti.stats.afd.so',
        'vendor/lib/camera/components/com.qti.stats.pdlib.so',
        'vendor/lib/libcamxfdengine.so',
        'vendor/lib/libcamxifestriping.so',
    ): blob_fixup()
        .add_needed('libcompiler_rt.so'),
    (
        'vendor/lib64/libHalSuperSensorServer.so',
        'vendor/lib64/libSNPE.so',
        'vendor/lib64/libalAILDC.so',
        'vendor/lib64/libarcsoft_beautyshot.so',
        'vendor/lib64/libbeauty_face_interface.so',
        'vendor/lib64/libfocus.so',
        'vendor/lib64/libmiai_portraitsupernight.so',
        'vendor/lib64/libmialgo_ie_capture.so',
        'vendor/lib64/libmialgo_utils.so',
        'vendor/lib64/libst_soft_isp_shared.so',
        'vendor/lib64/libsymphony-cpu.so',
        'vendor/lib64/libvideofilter_only.so',
    ): blob_fixup()
        .call(rename_libcxx_ndk_namespace, need_tmp_dir=False),
}  # fmt: skip

namespace_imports = [
    'hardware/qcom-caf/common/libqti-perfd-client',
    'hardware/qcom-caf/sm8250',
    'hardware/xiaomi',
    'vendor/qcom/opensource/display',
    'vendor/xiaomi/sm7250-common',
    'device/xiaomi/vangogh',
]

module = ExtractUtilsModule(
    'vangogh',
    'xiaomi',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device_with_common(
        module, 'sm7250-common', module.vendor
    )
    utils.run()
