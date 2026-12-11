#!/usr/bin/env python3
"""Apply diagnostics, D3D11/DXGI, and D3DCompile patches to the recovered AC3 snapshot."""

import sys
from pathlib import Path


root = Path(sys.argv[1])


def replace_once(relative: str, old: str, new: str, marker: str) -> None:
    path = root / relative
    content = path.read_text()
    if marker in content:
        return
    if content.count(old) != 1:
        raise SystemExit(f"unexpected source in {path}: expected one patch anchor for {marker!r}")
    path.write_text(content.replace(old, new, 1))


def replace_variant_once(relative: str, old_variants: tuple[str, ...], new: str, marker: str) -> None:
    path = root / relative
    content = path.read_text()
    if marker in content:
        return
    matches = [old for old in old_variants if content.count(old) == 1]
    if len(matches) != 1:
        raise SystemExit(f"unexpected source in {path}: expected one patch variant")
    path.write_text(content.replace(matches[0], new, 1))


def remove_if_present(relative: str, old: str, marker: str) -> None:
    path = root / relative
    content = path.read_text()
    if marker in content or old not in content:
        return
    if content.count(old) != 1:
        raise SystemExit(f"unexpected source in {path}: expected one legacy patch")
    path.write_text(content.replace(old, "", 1))


native = "android/native/jni_main.c"
replace_once(
    native,
    "#include <unistd.h>\n",
    "#include <unistd.h>\n#include <ucontext.h>\n",
    "#include <ucontext.h>",
)
replace_once(
    native,
    "static char g_diag_path[1100];\nstatic char g_diag_tmp_path[1120];",
    "static char g_diag_path[1100];\n"
    "static char g_diag_previous_path[1120];\n"
    "static char g_diag_tmp_path[1120];",
    "g_diag_previous_path",
)
replace_once(
    native,
    '        int path_len = snprintf(g_diag_path, sizeof g_diag_path, "%s/last_session_diag.txt", files);\n'
    '        int tmp_len = snprintf(g_diag_tmp_path, sizeof g_diag_tmp_path, "%s/last_session_diag.txt.tmp", files);',
    '        int path_len = snprintf(g_diag_path, sizeof g_diag_path, "%s/last_session_diag.txt", files);\n'
    '        int previous_len = snprintf(g_diag_previous_path, sizeof g_diag_previous_path, "%s/previous_session_diag.txt", files);\n'
    '        int tmp_len = snprintf(g_diag_tmp_path, sizeof g_diag_tmp_path, "%s/last_session_diag.txt.tmp", files);',
    "previous_len = snprintf",
)
replace_once(
    native,
    "static char g_diag_previous_path[1120];\nstatic char g_diag_tmp_path[1120];",
    "static char g_diag_previous_path[1120];\n"
    "static char g_crash_path[1100];\n"
    "static char g_crash_previous_path[1120];\n"
    "static char g_diag_tmp_path[1120];",
    "g_crash_previous_path",
)
replace_once(
    native,
    '        int previous_len = snprintf(g_diag_previous_path, sizeof g_diag_previous_path, "%s/previous_session_diag.txt", files);\n'
    '        int tmp_len = snprintf(g_diag_tmp_path, sizeof g_diag_tmp_path, "%s/last_session_diag.txt.tmp", files);',
    '        int previous_len = snprintf(g_diag_previous_path, sizeof g_diag_previous_path, "%s/previous_session_diag.txt", files);\n'
    '        int crash_len = snprintf(g_crash_path, sizeof g_crash_path, "%s/latest_crash_context.txt", files);\n'
    '        int crash_previous_len = snprintf(g_crash_previous_path, sizeof g_crash_previous_path, "%s/previous_crash_context.txt", files);\n'
    '        int tmp_len = snprintf(g_diag_tmp_path, sizeof g_diag_tmp_path, "%s/last_session_diag.txt.tmp", files);',
    "crash_previous_len = snprintf",
)
replace_variant_once(
    native,
    (
        "            path_len < 0 || (size_t)path_len >= sizeof g_diag_path ||\n"
        "            tmp_len < 0 || (size_t)tmp_len >= sizeof g_diag_tmp_path) {",
        "            path_len < 0 || (size_t)path_len >= sizeof g_diag_path ||\n"
        "            previous_len < 0 || (size_t)previous_len >= sizeof g_diag_previous_path ||\n"
        "            tmp_len < 0 || (size_t)tmp_len >= sizeof g_diag_tmp_path) {",
    ),
    "            path_len < 0 || (size_t)path_len >= sizeof g_diag_path ||\n"
    "            previous_len < 0 || (size_t)previous_len >= sizeof g_diag_previous_path ||\n"
    "            crash_len < 0 || (size_t)crash_len >= sizeof g_crash_path ||\n"
    "            crash_previous_len < 0 || (size_t)crash_previous_len >= sizeof g_crash_previous_path ||\n"
    "            tmp_len < 0 || (size_t)tmp_len >= sizeof g_diag_tmp_path) {",
    "crash_previous_len >= sizeof g_crash_previous_path",
)
replace_variant_once(
    native,
    (
        "        } else {\n"
        "            tm_diag_flush_hook = flush_diagnostics_hook;",
        "        } else {\n"
        "            if (rename(g_diag_path, g_diag_previous_path) != 0 && errno != ENOENT)\n"
        '                __android_log_print(ANDROID_LOG_ERROR, "AC2Recomp", "cannot preserve prior diagnostics: %s", strerror(errno));\n'
        "            tm_diag_flush_hook = flush_diagnostics_hook;",
    ),
    "        } else {\n"
    "            if (rename(g_diag_path, g_diag_previous_path) != 0 && errno != ENOENT)\n"
    '                __android_log_print(ANDROID_LOG_ERROR, "AC2Recomp", "cannot preserve prior diagnostics: %s", strerror(errno));\n'
    "            if (rename(g_crash_path, g_crash_previous_path) != 0 && errno != ENOENT)\n"
    '                __android_log_print(ANDROID_LOG_ERROR, "AC2Recomp", "cannot preserve prior crash context: %s", strerror(errno));\n'
    "            tm_diag_flush_hook = flush_diagnostics_hook;",
    "cannot preserve prior crash context",
)
replace_once(
    native,
    "            g_diag_path[0] = 0;\n"
    '            __android_log_print(ANDROID_LOG_ERROR, "AC2Recomp", "filesDir path too long; diagnostics sampler disabled");',
    "            g_diag_path[0] = 0;\n"
    "            g_crash_path[0] = 0;\n"
    '            __android_log_print(ANDROID_LOG_ERROR, "AC2Recomp", "filesDir path too long; diagnostics sampler disabled");',
    "g_crash_path[0] = 0;",
)
replace_once(
    native,
    "    if (!is_ac2_steam)\n"
    '        TM_WARN("executable %s SHA-256 %s does not match AC2 Steam; generic probe mode selected",\n'
    '                exe_name, exe_hash[0] ? exe_hash : "(unavailable)");',
    "    if (!is_ac2_steam)\n"
    '        TM_WARN("executable %s SHA-256 %s does not match AC2 Steam; generic probe mode selected",\n'
    '                exe_name, exe_hash[0] ? exe_hash : "(unavailable)");\n'
    "    (void)persist_diagnostics_now();",
    "(void)persist_diagnostics_now();",
)
legacy_reappend = (
    "    /* The atomic snapshot flush replaces the file, so append the signal line again. */\n"
    "    if (signal_line_len > 0 && (size_t)signal_line_len < sizeof signal_line) {\n"
    '        int signal_fd = open(g_diag_path, O_WRONLY | O_CREAT | O_APPEND, 0644);\n'
    "        if (signal_fd >= 0) {\n"
    "            (void)write(signal_fd, signal_line, (size_t)signal_line_len);\n"
    "            (void)fsync(signal_fd);\n"
    "            (void)close(signal_fd);\n"
    "        }\n"
    "    }\n"
)
remove_if_present(native, legacy_reappend, "persist_crash_context(sig, si, uc);")
crash_context_helper = r'''static char *crash_append_text(char *dst, const char *text) {
    while (*text) *dst++ = *text++;
    return dst;
}

static char *crash_append_hex(char *dst, uint64_t value) {
    static const char digits[] = "0123456789abcdef";
    for (int shift = 60; shift >= 0; shift -= 4)
        *dst++ = digits[(value >> shift) & 0x0f];
    return dst;
}

static char *crash_append_decimal(char *dst, unsigned value) {
    char digits[10];
    unsigned count = 0;
    do {
        digits[count++] = (char)('0' + value % 10);
        value /= 10;
    } while (value && count < sizeof digits);
    while (count) *dst++ = digits[--count];
    return dst;
}

static void persist_crash_context(int sig, siginfo_t *si, void *raw_context) {
    int fd = open(g_crash_path, O_WRONLY | O_CREAT | O_APPEND, 0644);
    if (fd < 0) return;

    char line[1536];
    char *out = line;
    uintptr_t fault = (uintptr_t)(si ? si->si_addr : NULL);
    uintptr_t guest_base = (uintptr_t)g_mem_base;
    const ucontext_t *context = (const ucontext_t *)raw_context;
    out = crash_append_text(out, "signal=");
    out = crash_append_decimal(out, (unsigned)sig);
    out = crash_append_text(out, " fault=0x");
    out = crash_append_hex(out, fault);
    out = crash_append_text(out, " guest_base=0x");
    out = crash_append_hex(out, guest_base);
    out = crash_append_text(out, " guest_va=0x");
    out = crash_append_hex(out, fault >= guest_base && fault - guest_base < 0x100000000ull
            ? fault - guest_base : ~(uint64_t)0);
    out = crash_append_text(out, " guest_func=0x");
    out = crash_append_hex(out, g_cur_func);
#if defined(__aarch64__)
    out = crash_append_text(out, " host_pc=0x");
    out = crash_append_hex(out, context ? context->uc_mcontext.pc : 0);
    out = crash_append_text(out, " host_sp=0x");
    out = crash_append_hex(out, context ? context->uc_mcontext.sp : 0);
    if (context) {
        for (unsigned i = 0; i < 31; i++) {
            out = crash_append_text(out, " x");
            out = crash_append_decimal(out, i);
            out = crash_append_text(out, "=0x");
            out = crash_append_hex(out, context->uc_mcontext.regs[i]);
        }
    }
#else
    (void)context;
#endif
    *out++ = '\n';

    size_t length = (size_t)(out - line);
    size_t written = 0;
    while (written < length) {
        ssize_t count = write(fd, line + written, length - written);
        if (count > 0) written += (size_t)count;
        else if (count < 0 && errno == EINTR) continue;
        else break;
    }
    (void)fsync(fd);
    (void)close(fd);
}

'''
replace_once(
    native,
    "static void on_signal(int sig, siginfo_t *si, void *uc) {\n",
    crash_context_helper + "static void on_signal(int sig, siginfo_t *si, void *uc) {\n",
    "static void persist_crash_context",
)
replace_once(
    native,
    '    out = crash_append_text(out, " guest_func=0x");\n'
    "    out = crash_append_hex(out, g_cur_func);\n"
    "#if defined(__aarch64__)\n"
    '    out = crash_append_text(out, " host_pc=0x");',
    '    out = crash_append_text(out, " guest_func=0x");\n'
    "    out = crash_append_hex(out, g_cur_func);\n"
    "    if (tm_cpu_bound()) {\n"
    '        out = crash_append_text(out, " guest_eax=0x"); out = crash_append_hex(out, g_eax);\n'
    '        out = crash_append_text(out, " guest_ebx=0x"); out = crash_append_hex(out, g_ebx);\n'
    '        out = crash_append_text(out, " guest_ecx=0x"); out = crash_append_hex(out, g_ecx);\n'
    '        out = crash_append_text(out, " guest_edx=0x"); out = crash_append_hex(out, g_edx);\n'
    '        out = crash_append_text(out, " guest_esi=0x"); out = crash_append_hex(out, g_esi);\n'
    '        out = crash_append_text(out, " guest_edi=0x"); out = crash_append_hex(out, g_edi);\n'
    '        out = crash_append_text(out, " guest_ebp=0x"); out = crash_append_hex(out, g_ebp);\n'
    '        out = crash_append_text(out, " guest_esp=0x"); out = crash_append_hex(out, g_esp);\n'
    "    }\n"
    "#if defined(__aarch64__)\n"
    '    out = crash_append_text(out, " host_pc=0x");',
    "guest_esp",
)
replace_once(
    native,
    '    out = crash_append_text(out, " host_pc=0x");\n'
    "    out = crash_append_hex(out, context ? context->uc_mcontext.pc : 0);\n"
    '    out = crash_append_text(out, " host_sp=0x");',
    '    out = crash_append_text(out, " host_pc=0x");\n'
    "    uintptr_t host_pc = context ? context->uc_mcontext.pc : 0;\n"
    "    out = crash_append_hex(out, host_pc);\n"
    "    if (host_pc) {\n"
    "        uint32_t host_insn = *(const volatile uint32_t *)host_pc;\n"
    '        out = crash_append_text(out, " host_insn=0x");\n'
    "        out = crash_append_hex(out, host_insn);\n"
    "    }\n"
    '    out = crash_append_text(out, " host_sp=0x");',
    "host_insn",
)
replace_variant_once(
    native,
    (
        "    (void)uc;\n"
        "    uintptr_t a = (uintptr_t)si->si_addr, b = (uintptr_t)g_mem_base;",
        "    (void)uc;\n"
        "    int signal_fd = open(g_diag_path, O_WRONLY | O_CREAT | O_APPEND, 0644);\n"
        "    char signal_line[128];\n"
        '    int signal_line_len = snprintf(signal_line, sizeof signal_line,\n'
        '            "signal=%d address=%p guest_func=%08X\\n", sig,\n'
        "            si ? si->si_addr : NULL, (unsigned)g_cur_func);\n"
        "    if (signal_fd >= 0) {\n"
        "        if (signal_line_len > 0 && (size_t)signal_line_len < sizeof signal_line) {\n"
        "            (void)write(signal_fd, signal_line, (size_t)signal_line_len);\n"
        "            (void)fsync(signal_fd);\n"
        "        }\n"
        "        (void)close(signal_fd);\n"
        "    }\n"
        "    uintptr_t a = (uintptr_t)(si ? si->si_addr : NULL), b = (uintptr_t)g_mem_base;",
    ),
    "    (void)uc;\n"
    "    persist_crash_context(sig, si, uc);\n"
    "    uintptr_t a = (uintptr_t)(si ? si->si_addr : NULL), b = (uintptr_t)g_mem_base;",
    "persist_crash_context(sig, si, uc);",
)
replace_once(
    native,
    "    sa.sa_sigaction = on_signal; sa.sa_flags = SA_SIGINFO;",
    "    sa.sa_sigaction = on_signal; sa.sa_flags = SA_SIGINFO | SA_ONSTACK;",
    "sa.sa_flags = SA_SIGINFO | SA_ONSTACK;",
)

jit = "jit/src/lib.rs"
jit_path = root / jit
jit_content = jit_path.read_text()
if "ac3_probe_jit_map_all" not in jit_content:
    scoped_map = (
        "        if (0x008CAE00..0x008CB200).contains(&target) {\n"
        "            eprintln!(\"ac3_probe_jit_map target=0x{target:08x} host=0x{:x} bytes={}\",\n"
        "                      ptr as usize, patched.len());\n"
        "        }\n"
        "        let func: AcJitFn = unsafe { core::mem::transmute(ptr) };\n"
    )
    plain_func = "        let func: AcJitFn = unsafe { core::mem::transmute(ptr) };\n"
    mapping = (
        "        eprintln!(\"ac3_probe_jit_map_all target=0x{target:08x} host=0x{:x} bytes={}\",\n"
        "                  ptr as usize, patched.len());\n"
        + plain_func
    )
    if jit_content.count(scoped_map) == 1:
        jit_content = jit_content.replace(scoped_map, mapping, 1)
    elif jit_content.count(plain_func) == 1:
        jit_content = jit_content.replace(plain_func, mapping, 1)
    else:
        raise SystemExit(f"unexpected source in {jit_path}: expected one JIT function insertion point")
    jit_path.write_text(jit_content)

bridge_header = "gfx/d3d11/d3d11_bridge.h"
replace_once(
    bridge_header,
    "    AC_DXGI_SWAPCHAIN,\n"
    "    AC_D3D11_DEVICE,\n",
    "    AC_DXGI_SWAPCHAIN,\n"
    "    AC_DXGI_DEVICE1,\n"
    "    AC_D3D11_DEVICE,\n",
    "AC_DXGI_DEVICE1",
)

bridge = "gfx/d3d11/d3d11_bridge.cpp"
replace_once(
    bridge,
    "#include <vector>\n",
    "#include <vector>\n"
    "#include \"../d3d9/dxt_decode.h\"\n",
    '#include "../d3d9/dxt_decode.h"',
)
replace_once(
    bridge,
    "    uint32_t exception_mode;\n};\n",
    "    uint32_t exception_mode;\n"
    "    D3D11_TEXTURE2D_DESC original_texture2d_desc{};\n"
    "    bool has_original_texture2d_desc = false;\n"
    "};\n",
    "bool has_original_texture2d_desc = false;",
)

misc = "runtime/src/misc.c"
replace_variant_once(
    misc,
    (
        "static void shim_UPLAY_ACH_GetAchievements(void) {\n"
        "    if (ARG(2)) wr32(ARG(2), 0);\n"
        "    if (ARG(3)) { wr32(ARG(3), 0); wr32(ARG(3) + 4, 0); }\n"
        "    TM_INFO(\"UPLAY_ACH_GetAchievements(filter=%d, account=%08X, list=%08X, overlapped=%08X) -> empty list\",\n"
        "            (int32_t)ARG(0), ARG(1), ARG(2), ARG(3));\n"
        "    RETC(1);\n"
        "}\n"
        "static void shim_UPLAY_ACH_EarnAchievement(void) {\n"
        "    if (ARG(1)) { wr32(ARG(1), 0); wr32(ARG(1) + 4, 0); }\n"
        "    TM_INFO(\"UPLAY_ACH_EarnAchievement(id=%d) -> complete\", (int32_t)ARG(0));\n"
        "    RETC(1);\n"
        "}\n",
        "static void shim_UPLAY_ACH_GetAchievements(void) {\n"
        "    TM_INFO(\"UPLAY_ACH_GetAchievements(filter=%d, account=%08X) -> offline success\",\n"
        "            (int32_t)ARG(0), ARG(1));\n"
        "    RETC(1);\n"
        "}\n"
        "static void shim_UPLAY_ACH_EarnAchievement(void) {\n"
        "    uint32_t overlapped_out = ARG(1);\n"
        "    if (overlapped_out) wr32(overlapped_out, 0);\n"
        "    TM_INFO(\"UPLAY_ACH_EarnAchievement(id=%d, overlapped_out=%08X) -> complete\",\n"
        "            (int32_t)ARG(0), overlapped_out);\n"
        "    RETC(1);\n"
        "}\n",
    ),
    "static uint32_t uplay_empty_achievement_list;\n"
    "static void shim_UPLAY_ACH_GetAchievements(void) {\n"
    "    uint32_t list_out = ARG(2);\n"
    "    if (!list_out || !tm_mem_readable(list_out, 4)) {\n"
    "        TM_ERR(\"UPLAY_ACH_GetAchievements: invalid list output %08X\", list_out);\n"
    "        RETC(0);\n"
    "    }\n"
    "    if (!uplay_empty_achievement_list) {\n"
    "        uplay_empty_achievement_list = tm_galloc(8);\n"
    "        if (uplay_empty_achievement_list) {\n"
    "            wr32(uplay_empty_achievement_list, 0);\n"
    "            wr32(uplay_empty_achievement_list + 4, 0);\n"
    "        }\n"
    "    }\n"
    "    if (!uplay_empty_achievement_list) {\n"
    "        TM_ERR(\"UPLAY_ACH_GetAchievements: empty-list allocation failed\");\n"
    "        RETC(0);\n"
    "    }\n"
    "    wr32(list_out, uplay_empty_achievement_list);\n"
    "    if (ARG(3)) { wr32(ARG(3), 0); wr32(ARG(3) + 4, 0); }\n"
    "    TM_INFO(\"UPLAY_ACH_GetAchievements(filter=%d, account=%08X, list_out=%08X, list=%08X, overlapped=%08X) -> empty list\",\n"
    "            (int32_t)ARG(0), ARG(1), list_out, uplay_empty_achievement_list, ARG(3));\n"
    "    RETC(1);\n"
    "}\n"
    "static void shim_UPLAY_ACH_EarnAchievement(void) {\n"
    "    if (ARG(1)) { wr32(ARG(1), 0); wr32(ARG(1) + 4, 0); }\n"
    "    TM_INFO(\"UPLAY_ACH_EarnAchievement(id=%d) -> complete\", (int32_t)ARG(0));\n"
    "    RETC(1);\n"
    "}\n",
    "static uint32_t uplay_empty_achievement_list;",
)
replace_once(
    misc,
    "    TM_INFO(\"UPLAY_ACH_GetAchievements(filter=%d, account=%08X, list=%08X, overlapped=%08X) -> empty list\",\n"
    "            (int32_t)ARG(0), ARG(1), list_out, ARG(3));\n",
    "    TM_INFO(\"UPLAY_ACH_GetAchievements(filter=%d, account=%08X, list_out=%08X, list=%08X, overlapped=%08X) -> empty list\",\n"
    "            (int32_t)ARG(0), ARG(1), list_out, uplay_empty_achievement_list, ARG(3));\n",
    "list_out=%08X, list=%08X",
)
replace_once(
    misc,
    "    if (!list_out || !tm_mem_readable(list_out, 4)) {\n",
    "    if (!list_out) {\n",
    "if (!list_out) {\n        TM_ERR(\"UPLAY_ACH_GetAchievements",
)

replace_once(
    bridge,
    "std::map<PrivateDataKey, PrivateDataValue> g_device_private_data;\n",
    "std::map<PrivateDataKey, PrivateDataValue> g_device_private_data;\n"
    "struct GuestMapping {\n"
    "    uint32_t context_guest;\n"
    "    uint32_t resource_guest;\n"
    "    uint32_t subresource;\n"
    "    uint32_t guest_data;\n"
    "    uint32_t size;\n"
    "    D3D11_MAP map_type;\n"
    "    ID3D11DeviceContext *context;\n"
    "    ID3D11Resource *resource;\n"
    "    void *native_data;\n"
    "};\n"
    "std::vector<GuestMapping> g_mapped_resources;\n",
    "std::vector<GuestMapping> g_mapped_resources;",
)
replace_once(
    bridge,
    "    3, 14, 11, 19, 18, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "    3, 14, 11, 19, 18, 14, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "3, 14, 11, 19, 18, 14, 43",
)
replace_once(
    bridge,
    '    "IUnknown", "IDXGIFactory1", "IDXGIAdapter1", "IDXGIOutput", "IDXGISwapChain",\n',
    '    "IUnknown", "IDXGIFactory1", "IDXGIAdapter1", "IDXGIOutput", "IDXGISwapChain",\n'
    '    "IDXGIDevice1",\n',
    '"IDXGIDevice1"',
)
replace_once(
    bridge,
    "    case AC_DXGI_SWAPCHAIN: return static_cast<IUnknown *>(static_cast<IDXGISwapChain *>(native));\n",
    "    case AC_DXGI_SWAPCHAIN: return static_cast<IUnknown *>(static_cast<IDXGISwapChain *>(native));\n"
    "    case AC_DXGI_DEVICE1: return static_cast<IUnknown *>(static_cast<IDXGIDevice1 *>(native));\n",
    "case AC_DXGI_DEVICE1: return static_cast<IUnknown *>(static_cast<IDXGIDevice1 *>(native));",
)
replace_once(
    bridge,
    "    if (iid == __uuidof(IDXGISwapChain)) return AC_DXGI_SWAPCHAIN;\n",
    "    if (iid == __uuidof(IDXGISwapChain)) return AC_DXGI_SWAPCHAIN;\n"
    "    if (iid == __uuidof(IDXGIDevice1)) return AC_DXGI_DEVICE1;\n",
    "if (iid == __uuidof(IDXGIDevice1))",
)
replace_once(
    bridge,
    "    case AC_DXGI_SWAPCHAIN: return static_cast<IDXGISwapChain *>(object.native);\n",
    "    case AC_DXGI_SWAPCHAIN: return static_cast<IDXGISwapChain *>(object.native);\n"
    "    case AC_DXGI_DEVICE1: return static_cast<IDXGIDevice1 *>(object.native);\n",
    "case AC_DXGI_DEVICE1: return static_cast<IDXGIDevice1 *>(object.native);",
)
replace_once(
    bridge,
    "    if (kind == AC_DXGI_SWAPCHAIN) {\n"
    "        static constexpr uint8_t counts[] = {1,1,1,4,3,4,2,3,4,3,3,2,6,2,2,2,2,2};\n"
    "        return method < sizeof(counts) ? counts[method] : 1;\n"
    "    }\n",
    "    if (kind == AC_DXGI_SWAPCHAIN) {\n"
    "        static constexpr uint8_t counts[] = {1,1,1,4,3,4,2,3,4,3,3,2,6,2,2,2,2,2};\n"
    "        return method < sizeof(counts) ? counts[method] : 1;\n"
    "    }\n"
    "    if (kind == AC_DXGI_DEVICE1) {\n"
    "        static constexpr uint8_t counts[] = {1,1,1,4,3,4,3,2,6,4,2,2,2,2};\n"
    "        return method < sizeof(counts) ? counts[method] : 1;\n"
    "    }\n",
    "if (kind == AC_DXGI_DEVICE1) {\n        static constexpr uint8_t counts[] = {1,1,1,4,3,4,3,2,6,4,2,2,2,2};",
)
replace_once(
    bridge,
    "    if (method == 6 && kind <= AC_DXGI_SWAPCHAIN) {\n",
    "    if (method == 6 && kind <= AC_DXGI_DEVICE1) {\n",
    "method == 6 && kind <= AC_DXGI_DEVICE1",
)
replace_once(
    bridge,
    "            auto *device = static_cast<IUnknown *>(acD3D11Unwrap(args[1], AC_D3D11_DEVICE));\n",
    "            auto device_it = g_objects.find(args[1]);\n"
    "            if (device_it == g_objects.end()\n"
    "                || (device_it->second.kind != AC_D3D11_DEVICE\n"
    "                    && device_it->second.kind != AC_DXGI_DEVICE1))\n"
    "                return E_INVALIDARG;\n"
    "            IUnknown *device = as_unknown(device_it->second.native, device_it->second.kind);\n"
    "            if (!device) return E_INVALIDARG;\n",
    "device_it->second.kind != AC_DXGI_DEVICE1",
)
replace_once(
    "gfx/d3d11/d3d11_glue.cpp",
    "    3, 14, 11, 19, 18, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "    3, 14, 11, 19, 18, 14, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "3, 14, 11, 19, 18, 14, 43",
)

d3d11_helpers = r'''HRESULT write_resource_desc(ID3D11Resource *resource, uint32_t output)
{
    D3D11_RESOURCE_DIMENSION dimension;
    if (!resource || !output)
        return E_POINTER;
    resource->GetType(&dimension);

    switch (dimension) {
    case D3D11_RESOURCE_DIMENSION_BUFFER: {
        if (!guest_range_valid(output, 24))
            return E_INVALIDARG;
        D3D11_BUFFER_DESC desc{};
        static_cast<ID3D11Buffer *>(resource)->GetDesc(&desc);
        const uint32_t fields[] = {
            desc.ByteWidth, desc.Usage, desc.BindFlags, desc.CPUAccessFlags,
            desc.MiscFlags, desc.StructureByteStride
        };
        for (uint32_t i = 0; i < 6; i++)
            wr32(output + i * 4, fields[i]);
        return S_OK;
    }
    case D3D11_RESOURCE_DIMENSION_TEXTURE1D: {
        if (!guest_range_valid(output, 32))
            return E_INVALIDARG;
        D3D11_TEXTURE1D_DESC desc{};
        static_cast<ID3D11Texture1D *>(resource)->GetDesc(&desc);
        const uint32_t fields[] = {
            desc.Width, desc.MipLevels, desc.ArraySize, desc.Format, desc.Usage,
            desc.BindFlags, desc.CPUAccessFlags, desc.MiscFlags
        };
        for (uint32_t i = 0; i < 8; i++)
            wr32(output + i * 4, fields[i]);
        return S_OK;
    }
    case D3D11_RESOURCE_DIMENSION_TEXTURE2D: {
        if (!guest_range_valid(output, 44))
            return E_INVALIDARG;
        D3D11_TEXTURE2D_DESC desc{};
        static_cast<ID3D11Texture2D *>(resource)->GetDesc(&desc);
        const uint32_t fields[] = {
            desc.Width, desc.Height, desc.MipLevels, desc.ArraySize, desc.Format,
            desc.SampleDesc.Count, desc.SampleDesc.Quality, desc.Usage,
            desc.BindFlags, desc.CPUAccessFlags, desc.MiscFlags
        };
        for (uint32_t i = 0; i < 11; i++)
            wr32(output + i * 4, fields[i]);
        return S_OK;
    }
    case D3D11_RESOURCE_DIMENSION_TEXTURE3D: {
        if (!guest_range_valid(output, 36))
            return E_INVALIDARG;
        D3D11_TEXTURE3D_DESC desc{};
        static_cast<ID3D11Texture3D *>(resource)->GetDesc(&desc);
        const uint32_t fields[] = {
            desc.Width, desc.Height, desc.Depth, desc.MipLevels, desc.Format,
            desc.Usage, desc.BindFlags, desc.CPUAccessFlags, desc.MiscFlags
        };
        for (uint32_t i = 0; i < 9; i++)
            wr32(output + i * 4, fields[i]);
        return S_OK;
    }
    default:
        return DXGI_ERROR_UNSUPPORTED;
    }
}

HRESULT write_texture2d_desc(const D3D11_TEXTURE2D_DESC &desc, uint32_t output)
{
    if (!output)
        return E_POINTER;
    if (!guest_range_valid(output, 44))
        return E_INVALIDARG;
    const uint32_t fields[] = {
        desc.Width, desc.Height, desc.MipLevels, desc.ArraySize, desc.Format,
        desc.SampleDesc.Count, desc.SampleDesc.Quality, desc.Usage,
        desc.BindFlags, desc.CPUAccessFlags, desc.MiscFlags
    };
    for (uint32_t i = 0; i < 11; i++)
        wr32(output + i * 4, fields[i]);
    return S_OK;
}

bool bc_rgba_format(DXGI_FORMAT format, DXGI_FORMAT *rgba, unsigned *mode,
                    uint32_t *block_bytes)
{
    switch (format) {
    case DXGI_FORMAT_BC1_TYPELESS:
        *rgba = DXGI_FORMAT_R8G8B8A8_TYPELESS;
        *mode = 1;
        *block_bytes = 8;
        return true;
    case DXGI_FORMAT_BC1_UNORM:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM;
        *mode = 1;
        *block_bytes = 8;
        return true;
    case DXGI_FORMAT_BC1_UNORM_SRGB:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
        *mode = 1;
        *block_bytes = 8;
        return true;
    case DXGI_FORMAT_BC2_TYPELESS:
        *rgba = DXGI_FORMAT_R8G8B8A8_TYPELESS;
        *mode = 3;
        *block_bytes = 16;
        return true;
    case DXGI_FORMAT_BC2_UNORM:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM;
        *mode = 3;
        *block_bytes = 16;
        return true;
    case DXGI_FORMAT_BC2_UNORM_SRGB:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
        *mode = 3;
        *block_bytes = 16;
        return true;
    case DXGI_FORMAT_BC3_TYPELESS:
        *rgba = DXGI_FORMAT_R8G8B8A8_TYPELESS;
        *mode = 5;
        *block_bytes = 16;
        return true;
    case DXGI_FORMAT_BC3_UNORM:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM;
        *mode = 5;
        *block_bytes = 16;
        return true;
    case DXGI_FORMAT_BC3_UNORM_SRGB:
        *rgba = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
        *mode = 5;
        *block_bytes = 16;
        return true;
    default:
        return false;
    }
}

DXGI_FORMAT bc_view_format(DXGI_FORMAT format)
{
    DXGI_FORMAT rgba;
    unsigned mode = 0;
    uint32_t block_bytes = 0;
    if (!bc_rgba_format(format, &rgba, &mode, &block_bytes))
        return format;
    if (format == DXGI_FORMAT_BC1_TYPELESS
        || format == DXGI_FORMAT_BC2_TYPELESS
        || format == DXGI_FORMAT_BC3_TYPELESS)
        return DXGI_FORMAT_R8G8B8A8_UNORM;
    return rgba;
}

HRESULT decode_bc_subresources(
    const D3D11_TEXTURE2D_DESC &desc,
    const D3D11_SUBRESOURCE_DATA *source,
    uint32_t count,
    unsigned mode,
    uint32_t block_bytes,
    std::vector<std::vector<uint8_t>> *pixels,
    std::vector<D3D11_SUBRESOURCE_DATA> *decoded)
{
    if (!source || !count || !pixels || !decoded || !desc.MipLevels
        || count != static_cast<uint64_t>(desc.MipLevels) * desc.ArraySize)
        return E_INVALIDARG;

    try {
        pixels->resize(count);
        decoded->resize(count);
        for (uint32_t i = 0; i < count; i++) {
            const uint32_t mip = i % desc.MipLevels;
            const uint32_t width = std::max(1u, desc.Width >> std::min(mip, 31u));
            const uint32_t height = std::max(1u, desc.Height >> std::min(mip, 31u));
            const uint64_t blocks_wide = (static_cast<uint64_t>(width) + 3) / 4;
            const uint64_t blocks_high = (static_cast<uint64_t>(height) + 3) / 4;
            const uint64_t compressed_row = blocks_wide * block_bytes;
            const uint64_t compressed_size = compressed_row * blocks_high;
            const uint64_t row_pitch = static_cast<uint64_t>(width) * 4;
            const uint64_t pixel_size = row_pitch * height;
            if (!source[i].pSysMem || compressed_row > UINT32_MAX
                || compressed_size > SIZE_MAX || row_pitch > UINT32_MAX
                || pixel_size > UINT32_MAX)
                return E_INVALIDARG;
            if (source[i].SysMemPitch < compressed_row)
                return E_INVALIDARG;
            const uint64_t required_source =
                static_cast<uint64_t>(source[i].SysMemPitch) * (blocks_high - 1)
                + compressed_row;
            if (source[i].SysMemSlicePitch
                && source[i].SysMemSlicePitch < required_source)
                return E_INVALIDARG;

            std::vector<uint8_t> tight(static_cast<size_t>(compressed_size));
            const auto *input = static_cast<const uint8_t *>(source[i].pSysMem);
            for (uint32_t row = 0; row < blocks_high; row++)
                std::memcpy(tight.data() + row * compressed_row,
                    input + static_cast<size_t>(row) * source[i].SysMemPitch,
                    static_cast<size_t>(compressed_row));

            (*pixels)[i].resize(static_cast<size_t>(pixel_size));
            decodeDXTRectInto(mode, width, height, tight.data(), tight.size(),
                0, 0, width, height, (*pixels)[i].data(),
                static_cast<uint32_t>(row_pitch));
            (*decoded)[i].pSysMem = (*pixels)[i].data();
            (*decoded)[i].SysMemPitch = static_cast<UINT>(row_pitch);
            (*decoded)[i].SysMemSlicePitch = static_cast<UINT>(pixel_size);
        }
    } catch (const std::bad_alloc &) {
        return E_OUTOFMEMORY;
    } catch (const std::exception &) {
        return E_INVALIDARG;
    }
    return S_OK;
}

HRESULT create_texture2d_with_bc_fallback(
    ID3D11Device *device,
    const D3D11_TEXTURE2D_DESC &desc,
    const D3D11_SUBRESOURCE_DATA *initial_data,
    uint32_t initial_data_count,
    uint32_t output)
{
    ID3D11Texture2D *created = nullptr;
    HRESULT hr = device->CreateTexture2D(&desc, initial_data,
        output ? &created : nullptr);
    if (SUCCEEDED(hr) || !output)
        return wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);

    DXGI_FORMAT fallback_format;
    unsigned mode = 0;
    uint32_t block_bytes = 0;
    if (!bc_rgba_format(desc.Format, &fallback_format, &mode, &block_bytes))
        return hr;

    D3D11_TEXTURE2D_DESC native_desc = desc;
    native_desc.Format = fallback_format;
    if (native_desc.MipLevels == 0)
        native_desc.MipLevels = mip_count(desc.Width, desc.Height, 1, 0);
    D3D11_TEXTURE2D_DESC original_desc = desc;
    original_desc.MipLevels = native_desc.MipLevels;

    std::vector<std::vector<uint8_t>> pixels;
    std::vector<D3D11_SUBRESOURCE_DATA> decoded;
    const D3D11_SUBRESOURCE_DATA *native_data = initial_data;
    if (initial_data) {
        HRESULT decode_hr = decode_bc_subresources(native_desc, initial_data,
            initial_data_count, mode, block_bytes, &pixels, &decoded);
        if (FAILED(decode_hr)) {
            TM_WARN("D3D11 BC texture fallback decode failed: format=%u hr=%08X",
                static_cast<unsigned>(desc.Format), static_cast<unsigned>(decode_hr));
            return decode_hr;
        }
        native_data = decoded.data();
    }

    hr = device->CreateTexture2D(&native_desc, native_data, &created);
    if (FAILED(hr)) {
        TM_WARN("D3D11 BC texture fallback creation failed: format=%u hr=%08X",
            static_cast<unsigned>(desc.Format), static_cast<unsigned>(hr));
        if (created)
            created->Release();
        return hr;
    }

    HRESULT wrap_hr = wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);
    const uint32_t guest = SUCCEEDED(wrap_hr) ? rd32(output) : 0;
    auto it = g_objects.find(guest);
    if (it != g_objects.end()) {
        it->second.original_texture2d_desc = original_desc;
        it->second.has_original_texture2d_desc = true;
    }
    return wrap_hr;
}

HRESULT mapped_resource_size(ID3D11Resource *resource, UINT subresource,
                             const D3D11_MAPPED_SUBRESOURCE &mapped,
                             uint32_t *size)
{
    D3D11_RESOURCE_DIMENSION dimension;
    uint64_t bytes = 0;

    if (!resource || !size || !mapped.pData)
        return E_INVALIDARG;
    resource->GetType(&dimension);
    switch (dimension) {
    case D3D11_RESOURCE_DIMENSION_BUFFER: {
        D3D11_BUFFER_DESC desc{};
        static_cast<ID3D11Buffer *>(resource)->GetDesc(&desc);
        bytes = desc.ByteWidth;
        break;
    }
    case D3D11_RESOURCE_DIMENSION_TEXTURE1D:
        bytes = mapped.DepthPitch ? mapped.DepthPitch : mapped.RowPitch;
        break;
    case D3D11_RESOURCE_DIMENSION_TEXTURE2D:
        bytes = mapped.DepthPitch;
        break;
    case D3D11_RESOURCE_DIMENSION_TEXTURE3D: {
        D3D11_TEXTURE3D_DESC desc{};
        static_cast<ID3D11Texture3D *>(resource)->GetDesc(&desc);
        if (!desc.MipLevels || !mapped.DepthPitch || subresource >= desc.MipLevels)
            return E_INVALIDARG;
        UINT mip = std::min(subresource, 31u);
        UINT depth = std::max(1u, desc.Depth >> mip);
        bytes = static_cast<uint64_t>(mapped.DepthPitch) * depth;
        break;
    }
    default:
        return DXGI_ERROR_UNSUPPORTED;
    }

    if (!bytes)
        return E_FAIL;
    if (bytes > UINT32_MAX)
        return E_OUTOFMEMORY;
    *size = static_cast<uint32_t>(bytes);
    return S_OK;
}

'''
replace_once(
    bridge,
    "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    d3d11_helpers
    + "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    "HRESULT mapped_resource_size",
)
bc_texture_helpers = (
    "HRESULT write_texture2d_desc"
    + d3d11_helpers.split("HRESULT write_texture2d_desc", 1)[1]
        .split("HRESULT mapped_resource_size", 1)[0]
)
mapped_resource_anchor = (
    "HRESULT mapped_resource_size(ID3D11Resource *resource, UINT subresource,\n"
)
replace_once(
    bridge,
    mapped_resource_anchor,
    bc_texture_helpers + mapped_resource_anchor,
    "HRESULT decode_bc_subresources",
)
replace_once(
    bridge,
    "            TM_WARN(\"D3D11 BC texture fallback decode failed: format=%u hr=%08X\",\n"
    "                static_cast<unsigned>(desc.Format), static_cast<unsigned>(decode_hr));\n"
    "            return hr;\n",
    "            TM_WARN(\"D3D11 BC texture fallback decode failed: format=%u hr=%08X\",\n"
    "                static_cast<unsigned>(desc.Format), static_cast<unsigned>(decode_hr));\n"
    "            return decode_hr;\n",
    "return decode_hr;",
)

context_methods = r'''    case AC_D3D11_CONTEXT:
        if (method == 14) {
            *argument_count = 6;
            if (!args[1] || !args[5] || !guest_range_valid(args[5], 12))
                return E_POINTER;
            std::memset(G2H(args[5]), 0, 12);

            auto resource_it = g_objects.find(args[1]);
            if (resource_it == g_objects.end()
                    || resource_it->second.kind != AC_D3D11_RESOURCE)
                return E_INVALIDARG;
            for (const GuestMapping &mapping : g_mapped_resources) {
                if (mapping.context_guest == object.guest
                        && mapping.resource_guest == args[1]
                        && mapping.subresource == args[2]) {
                    TM_WARN("D3D11 Map called twice without Unmap: resource=%08X subresource=%u",
                            args[1], args[2]);
                    return DXGI_ERROR_INVALID_CALL;
                }
            }

            ID3D11Resource *resource = nullptr;
            HRESULT hr = unwrap_interface(args[1], &resource);
            if (FAILED(hr))
                return hr;
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            D3D11_MAPPED_SUBRESOURCE native_mapped{};
            D3D11_MAP map_type = static_cast<D3D11_MAP>(args[3]);
            hr = context->Map(resource, args[2], map_type, args[4], &native_mapped);
            if (FAILED(hr)) {
                resource->Release();
                return hr;
            }

            uint32_t size = 0;
            hr = mapped_resource_size(resource, args[2], native_mapped, &size);
            if (FAILED(hr) || !g_allocate_guest || !g_free_guest) {
                context->Unmap(resource, args[2]);
                resource->Release();
                if (FAILED(hr))
                    TM_WARN("D3D11 Map cannot stage resource=%08X subresource=%u hr=%08X",
                            args[1], args[2], static_cast<uint32_t>(hr));
                return FAILED(hr) ? hr : E_FAIL;
            }

            uint32_t guest_data = g_allocate_guest(size);
            if (!guest_data) {
                context->Unmap(resource, args[2]);
                resource->Release();
                return E_OUTOFMEMORY;
            }
            if (map_type != D3D11_MAP_WRITE_DISCARD)
                std::memcpy(G2H(guest_data), native_mapped.pData, size);
            else
                std::memset(G2H(guest_data), 0, size);

            GuestMapping mapping{
                object.guest, args[1], args[2], guest_data, size, map_type,
                context, resource, native_mapped.pData
            };
            try {
                g_mapped_resources.push_back(mapping);
            } catch (const std::bad_alloc &) {
                g_free_guest(guest_data);
                context->Unmap(resource, args[2]);
                resource->Release();
                return E_OUTOFMEMORY;
            }
            context->AddRef();
            wr32(args[5], guest_data);
            wr32(args[5] + 4, native_mapped.RowPitch);
            wr32(args[5] + 8, native_mapped.DepthPitch);
            return S_OK;
        }
        if (method == 15) {
            *argument_count = 3;
            auto mapping_it = std::find_if(g_mapped_resources.begin(),
                    g_mapped_resources.end(), [&](const GuestMapping &mapping) {
                        return mapping.context_guest == object.guest
                                && mapping.resource_guest == args[1]
                                && mapping.subresource == args[2];
                    });
            if (mapping_it == g_mapped_resources.end()) {
                TM_WARN("D3D11 Unmap without a guest Map: resource=%08X subresource=%u",
                        args[1], args[2]);
                return 0;
            }

            GuestMapping mapping = *mapping_it;
            if (mapping.map_type != D3D11_MAP_READ)
                std::memcpy(mapping.native_data, G2H(mapping.guest_data), mapping.size);
            mapping.context->Unmap(mapping.resource, mapping.subresource);
            g_free_guest(mapping.guest_data);
            mapping.resource->Release();
            mapping.context->Release();
            g_mapped_resources.erase(mapping_it);
            return 0;
        }
        if (method == 3) {
            *argument_count = 2;
            if (!args[1]) return 0;
            ID3D11Device *device = nullptr;
            static_cast<ID3D11DeviceContext *>(object.native)->GetDevice(&device);
            uint32_t guest = wrap_native(device, AC_D3D11_DEVICE);
            wr32(args[1], guest);
            return 0;
        }
        break;
'''
replace_once(
    bridge,
    "    case AC_D3D11_CONTEXT:\n"
    "        if (method == 3) {\n"
    "            *argument_count = 2;\n"
    "            if (!args[1]) return 0;\n"
    "            ID3D11Device *device = nullptr;\n"
    "            static_cast<ID3D11DeviceContext *>(object.native)->GetDevice(&device);\n"
    "            uint32_t guest = wrap_native(device, AC_D3D11_DEVICE);\n"
    "            wr32(args[1], guest);\n"
    "            return 0;\n"
    "        }\n"
    "        break;\n",
    context_methods,
    "D3D11 Map called twice without Unmap",
)

resource_methods = r'''        if (kind == AC_D3D11_RESOURCE && method >= 7 && method <= 10) {
            *argument_count = method == 9 ? 1 : 2;
            ID3D11Resource *resource = nullptr;
            HRESULT hr = unwrap_interface(args[0], &resource);
            if (FAILED(hr))
                return hr;
            if (method == 7) {
                if (!args[1] || !guest_range_valid(args[1], sizeof(uint32_t))) {
                    resource->Release();
                    return E_POINTER;
                }
                D3D11_RESOURCE_DIMENSION dimension;
                resource->GetType(&dimension);
                wr32(args[1], static_cast<uint32_t>(dimension));
                resource->Release();
                return 0;
            }
            if (method == 8) {
                resource->SetEvictionPriority(args[1]);
                resource->Release();
                return 0;
            }
            if (method == 9) {
                UINT priority = resource->GetEvictionPriority();
                resource->Release();
                return priority;
            }
            hr = object.has_original_texture2d_desc
                ? write_texture2d_desc(object.original_texture2d_desc, args[1])
                : write_resource_desc(resource, args[1]);
            resource->Release();
            return hr;
        }

'''
replace_once(
    bridge,
    "        ID3D11DeviceChild *child = nullptr;\n"
    "        if (method >= 3 && method <= 6) {\n",
    resource_methods
    + "        ID3D11DeviceChild *child = nullptr;\n"
    "        if (method >= 3 && method <= 6) {\n",
    "kind == AC_D3D11_RESOURCE && method >= 7",
)

replace_once(
    bridge,
    "            const D3D11_SUBRESOURCE_DATA *initial_data_ptr = nullptr;\n"
    "            if (args[2]) {\n"
    "                uint32_t count = 1;\n",
    "            const D3D11_SUBRESOURCE_DATA *initial_data_ptr = nullptr;\n"
    "            uint32_t count = 0;\n"
    "            if (args[2]) {\n"
    "                count = 1;\n",
    "uint32_t count = 0;\n            if (args[2])",
)

replace_once(
    bridge,
    "            if (method == 5) {\n"
    "                D3D11_TEXTURE2D_DESC desc{};\n"
    "                if (!read_guest_pod(args[1], &desc)) return E_INVALIDARG;\n"
    "                ID3D11Texture2D *created = nullptr;\n"
    "                HRESULT hr = device->CreateTexture2D(&desc, initial_data_ptr,\n"
    "                    output ? &created : nullptr);\n"
    "                return wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);\n"
    "            }\n",
    "            if (method == 5) {\n"
    "                D3D11_TEXTURE2D_DESC desc{};\n"
    "                if (!read_guest_pod(args[1], &desc)) return E_INVALIDARG;\n"
    "                return create_texture2d_with_bc_fallback(device, desc,\n"
    "                    initial_data_ptr, initial_data_ptr ? count : 0, output);\n"
    "            }\n",
    "create_texture2d_with_bc_fallback(device, desc",
)

replace_once(
    bridge,
    "            hr = write_resource_desc(resource, args[1]);\n",
    "            hr = object.has_original_texture2d_desc\n"
    "                ? write_texture2d_desc(object.original_texture2d_desc, args[1])\n"
    "                : write_resource_desc(resource, args[1]);\n",
    "object.has_original_texture2d_desc\n                ? write_texture2d_desc",
)

replace_once(
    bridge,
    "                    desc_ptr = &desc;\n"
    "                }\n"
    "                ID3D11ShaderResourceView *created = nullptr;\n",
    "                    desc_ptr = &desc;\n"
    "                }\n"
    "                auto texture_it = g_objects.find(args[1]);\n"
    "                if (desc_ptr && texture_it != g_objects.end()\n"
    "                    && texture_it->second.has_original_texture2d_desc)\n"
    "                    desc.Format = bc_view_format(desc.Format);\n"
    "                ID3D11ShaderResourceView *created = nullptr;\n",
    "bc_view_format(desc.Format)",
)

cpu = "jit/src/cpu.rs"
replace_once(
    cpu,
    "    pub c_host: [*mut c_void; 4],\n",
    "    pub c_host: [*mut c_void; 3],\n"
    "    pub c_guest_pc: u64,\n",
    "pub c_guest_pc: u64",
)
replace_once(
    cpu,
    "pub const OFF_ST_WIN: i32 = 1344;\n",
    "pub const OFF_GUEST_PC: i32 = 1336;\n"
    "pub const OFF_ST_WIN: i32 = 1344;\n",
    "pub const OFF_GUEST_PC",
)
replace_once(
    cpu,
    "    assert!(core::mem::offset_of!(RecompCpu, c_host) == 1312);\n",
    "    assert!(core::mem::offset_of!(RecompCpu, c_host) == 1312);\n"
    "    assert!(core::mem::offset_of!(RecompCpu, c_guest_pc) == 1336);\n",
    "offset_of!(RecompCpu, c_guest_pc)",
)

cpu_header = "third_party/pcrecomp/runtime/recomp32/recomp_types.h"
replace_once(
    cpu_header,
    "    void    *c_host[4];                     /* the host runtime's own per-thread pointers */\n",
    "    void    *c_host[3];                     /* the host runtime's own per-thread pointers */\n"
    "    uint64_t c_guest_pc;                    /* current guest x86 PC for probe crash reports */\n",
    "uint64_t c_guest_pc",
)

lower = "jit/src/lower.rs"
replace_once(
    lower,
    "                lower.cur_live_flags = live_flags.get(&pc).copied().unwrap_or(ALL_ARITH_FLAGS);\n"
    "                let ended = lower.lower_insn(ins)?;\n",
    "                lower.cur_live_flags = live_flags.get(&pc).copied().unwrap_or(ALL_ARITH_FLAGS);\n"
    "                let guest_pc = lower.b.ins().iconst(types::I64, pc as i64);\n"
    "                lower.b.ins().store(mf_trusted(), guest_pc, lower.cpu, OFF_GUEST_PC);\n"
    "                let ended = lower.lower_insn(ins)?;\n",
    "store(mf_trusted(), guest_pc, lower.cpu, OFF_GUEST_PC)",
)

core = native
replace_once(
    core,
    '        out = crash_append_text(out, " guest_eax=0x"); out = crash_append_hex(out, g_eax);\n',
    '        out = crash_append_text(out, " guest_pc=0x"); out = crash_append_hex(out, RECOMP_CPU->c_guest_pc);\n'
    '        out = crash_append_text(out, " guest_eax=0x"); out = crash_append_hex(out, g_eax);\n',
    'out = crash_append_text(out, " guest_pc=0x")',
)

activity = "android/app/src/main/java/ch/plum/ac2recomp/MainActivity.java"
replace_once(
    activity,
    "    static final int REQ_TREE = 11, REQ_ZIP = 12, REQ_MOD_FILE = 13, REQ_MOD_FOLDER = 14;\n",
    "    static final int REQ_TREE = 11, REQ_ZIP = 12, REQ_MOD_FILE = 13, REQ_MOD_FOLDER = 14;\n"
    "    static final int REQ_EXPORT_FULL_DIAGNOSTICS = 15;\n"
    "    private static final long MAX_CLIPBOARD_DIAGNOSTICS_BYTES = 512L * 1024L;\n",
    "REQ_EXPORT_FULL_DIAGNOSTICS = 15",
)
full_diag_labels = {
    "values": "COPY FULL DIAGNOSTICS",
    "values-de": "VOLLDIAGNOSE KOPIEREN",
    "values-fr": "COPIER LE RAPPORT COMPLET",
    "values-it": "COPIA DIAGNOSTICA COMPLETA",
    "values-es": "COPIAR DIAGNÓSTICO COMPLETO",
}
save_full_diag_labels = {
    "values": "SAVE FULL DIAGNOSTICS (FILE)",
    "values-de": "VOLLDIAGNOSE SPEICHERN (DATEI)",
    "values-fr": "ENREGISTRER LE RAPPORT COMPLET",
    "values-it": "SALVA DIAGNOSTICA COMPLETA",
    "values-es": "GUARDAR DIAGNÓSTICO COMPLETO",
}
for directory, label in full_diag_labels.items():
    replace_once(
        f"android/app/src/main/res/{directory}/strings.xml",
        '    <string name="btn_copy_last_diagnostics">',
        f'    <string name="btn_copy_full_diagnostics">"{label}"</string>\n'
        '    <string name="btn_copy_last_diagnostics">',
        'name="btn_copy_full_diagnostics"',
    )
for directory, label in save_full_diag_labels.items():
    replace_once(
        f"android/app/src/main/res/{directory}/strings.xml",
        '    <string name="btn_copy_last_diagnostics">',
        f'    <string name="btn_save_full_diagnostics">"{label}"</string>\n'
        '    <string name="btn_copy_last_diagnostics">',
        'name="btn_save_full_diagnostics"',
    )
diagnostic_export_strings = {
    "values": (
        "Saving diagnostics file…",
        "Full diagnostics file saved.",
        "Could not save diagnostics file: %1$s",
        "No saved diagnostic files were found.",
        "This report is too large for the clipboard. Use SAVE FULL DIAGNOSTICS (FILE).",
    ),
    "values-de": (
        "Diagnosedatei wird gespeichert …",
        "Vollständige Diagnosedatei gespeichert.",
        "Diagnosedatei konnte nicht gespeichert werden: %1$s",
        "Keine gespeicherten Diagnose-Dateien gefunden.",
        "Der Bericht ist zu groß für die Zwischenablage. Verwende VOLLDIAGNOSE SPEICHERN (DATEI).",
    ),
    "values-fr": (
        "Enregistrement du fichier de diagnostic…",
        "Fichier de diagnostic complet enregistré.",
        "Impossible d’enregistrer le diagnostic : %1$s",
        "Aucun fichier de diagnostic enregistré.",
        "Rapport trop volumineux pour le presse-papiers. Utilisez ENREGISTRER LE RAPPORT COMPLET.",
    ),
    "values-it": (
        "Salvataggio del file diagnostico…",
        "File diagnostico completo salvato.",
        "Impossibile salvare il file diagnostico: %1$s",
        "Nessun file diagnostico salvato trovato.",
        "Rapporto troppo grande per gli appunti. Usa SALVA DIAGNOSTICA COMPLETA.",
    ),
    "values-es": (
        "Guardando el archivo de diagnóstico…",
        "Archivo de diagnóstico completo guardado.",
        "No se pudo guardar el archivo de diagnóstico: %1$s",
        "No se encontraron archivos de diagnóstico guardados.",
        "El informe es demasiado grande para el portapapeles. Usa GUARDAR DIAGNÓSTICO COMPLETO.",
    ),
}
for directory, messages in diagnostic_export_strings.items():
    exporting, exported, failed, empty, too_large = messages
    replace_once(
        f"android/app/src/main/res/{directory}/strings.xml",
        '    <string name="diag_copy_failed">',
        f'    <string name="diag_exporting">"{exporting}"</string>\n'
        f'    <string name="diag_exported">"{exported}"</string>\n'
        f'    <string name="diag_export_failed">"{failed}"</string>\n'
        f'    <string name="diag_export_empty">"{empty}"</string>\n'
        f'    <string name="diag_clipboard_too_large">"{too_large}"</string>\n'
        '    <string name="diag_copy_failed">',
        'name="diag_exporting"',
    )
launcher = "android/app/src/main/java/ch/plum/ac2recomp/Launcher.java"
launcher_path = root / launcher
launcher_content = launcher_path.read_text()
if "act.copyDiagnostics()" not in launcher_content:
    last_button = "        panel.addView(button(S.t(R.string.btn_copy_last_diagnostics), false, x -> act.copyLastDiagnostics()));\n"
    full_buttons = last_button + "        panel.addView(button(S.t(R.string.btn_copy_full_diagnostics), false, x -> act.copyLastDiagnostics()));\n"
    main_buttons = (
        "        panel.addView(button(S.t(R.string.btn_copy_diagnostics), false, x -> act.copyDiagnostics()));\n"
        + full_buttons
    )
    if launcher_content.count(full_buttons) == 1:
        launcher_content = launcher_content.replace(full_buttons, main_buttons, 1)
    elif launcher_content.count(last_button) == 1:
        launcher_content = launcher_content.replace(last_button, main_buttons, 1)
    else:
        raise SystemExit(f"unexpected source in {launcher_path}: expected launcher diagnostics buttons")
    launcher_path.write_text(launcher_content)
replace_once(
    launcher,
    "        panel.addView(button(S.t(R.string.btn_copy_full_diagnostics), false, x -> act.copyLastDiagnostics()));\n",
    "        panel.addView(button(S.t(R.string.btn_copy_full_diagnostics), false, x -> act.copyLastDiagnostics()));\n"
    "        panel.addView(button(S.t(R.string.btn_save_full_diagnostics), false, x -> act.saveFullDiagnostics()));\n",
    "act.saveFullDiagnostics()",
)
replace_once(
    launcher,
    "        void copyLog();\n",
    "        void copyLog();\n"
    "        void copyDiagnostics();\n",
    "void copyDiagnostics();",
)
replace_once(
    launcher,
    "        void copyLastDiagnostics();\n",
    "        void copyLastDiagnostics();\n"
    "        void saveFullDiagnostics();\n",
    "void saveFullDiagnostics();",
)
replace_once(
    activity,
    "            @Override public void copyLog() {\n"
    "                copyDiagnostics(false);\n"
    "            }\n",
    "            @Override public void copyLog() {\n"
    "                MainActivity.this.copyDiagnostics(false);\n"
    "            }\n"
    "            @Override public void copyDiagnostics() {\n"
    "                MainActivity.this.copyDiagnostics(true);\n"
    "            }\n",
    "MainActivity.this.copyDiagnostics(true)",
)
replace_once(
    activity,
    "                copyDiagnostics(false);\n",
    "                MainActivity.this.copyDiagnostics(false);\n",
    "MainActivity.this.copyDiagnostics(false)",
)
replace_once(
    activity,
    "            @Override public void copyLastDiagnostics() {\n"
    "                copyLastDiagnosticsToClipboard();\n"
    "            }\n",
    "            @Override public void copyLastDiagnostics() {\n"
    "                copyLastDiagnosticsToClipboard();\n"
    "            }\n"
    "            @Override public void saveFullDiagnostics() {\n"
    "                createFullDiagnosticsDocument();\n"
    "            }\n",
    "@Override public void saveFullDiagnostics()",
)
replace_once(
    activity,
    "        root.addView(copyDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n",
    "        root.addView(copyDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n"
    "        Button copyFullDiagnostics = new Button(this);\n"
    "        copyFullDiagnostics.setText(S.t(R.string.btn_copy_full_diagnostics));\n"
    "        copyFullDiagnostics.setAllCaps(false);\n"
    "        copyFullDiagnostics.setTextSize(12);\n"
    "        copyFullDiagnostics.setMinHeight(0);\n"
    "        copyFullDiagnostics.setMinimumHeight(0);\n"
    "        copyFullDiagnostics.setMinWidth(0);\n"
    "        copyFullDiagnostics.setPadding(buttonPad, buttonPad / 2, buttonPad, buttonPad / 2);\n"
    "        copyFullDiagnostics.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);\n"
    "        copyFullDiagnostics.setOnClickListener(v -> copyLastDiagnosticsToClipboard());\n"
    "        root.addView(copyFullDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n",
    "copyFullDiagnostics.setOnClickListener",
)
replace_once(
    activity,
    "        root.addView(copyFullDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n",
    "        root.addView(copyFullDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n"
    "        Button saveFullDiagnostics = new Button(this);\n"
    "        saveFullDiagnostics.setText(S.t(R.string.btn_save_full_diagnostics));\n"
    "        saveFullDiagnostics.setAllCaps(false);\n"
    "        saveFullDiagnostics.setTextSize(12);\n"
    "        saveFullDiagnostics.setMinHeight(0);\n"
    "        saveFullDiagnostics.setMinimumHeight(0);\n"
    "        saveFullDiagnostics.setMinWidth(0);\n"
    "        saveFullDiagnostics.setPadding(buttonPad, buttonPad / 2, buttonPad, buttonPad / 2);\n"
    "        saveFullDiagnostics.setGravity(Gravity.START | Gravity.CENTER_VERTICAL);\n"
    "        saveFullDiagnostics.setOnClickListener(v -> createFullDiagnosticsDocument());\n"
    "        root.addView(saveFullDiagnostics, new LinearLayout.LayoutParams(\n"
    "                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));\n",
    "saveFullDiagnostics.setOnClickListener",
)
replace_once(
    activity,
    "import android.app.Activity;\n",
    "import android.app.Activity;\n"
    "import android.app.ActivityManager;\n"
    "import android.app.ApplicationExitInfo;\n",
    "import android.app.ApplicationExitInfo;",
)
replace_once(
    activity,
    "import android.os.Bundle;\n",
    "import android.os.Build;\n"
    "import android.os.Bundle;\n",
    "import android.os.Build;",
)
replace_once(
    activity,
    "import java.io.BufferedReader;\n",
    "import java.io.BufferedReader;\n"
    "import java.io.ByteArrayOutputStream;\n"
    "import java.io.IOException;\n",
    "import java.io.ByteArrayOutputStream;",
)
replace_once(
    activity,
    "import java.net.URL;\n",
    "import java.net.URL;\n"
    "import java.util.List;\n",
    "import java.util.List;",
)
replace_once(
    activity,
    "        super.onCreate(b);\n",
    "        super.onCreate(b);\n"
    "        capturePreviousProcessExit();\n",
    "capturePreviousProcessExit();",
)

exit_capture_method = r'''    private void capturePreviousProcessExit() {
        if (Build.VERSION.SDK_INT < 30) return;
        ActivityManager manager = (ActivityManager) getSystemService(ACTIVITY_SERVICE);
        if (manager == null) return;

        SharedPreferences state = getSharedPreferences("diagnostic_exit", MODE_PRIVATE);
        long lastCaptured = state.getLong("captured_timestamp", 0);
        List<ApplicationExitInfo> exits;
        try {
            exits = manager.getHistoricalProcessExitReasons(getPackageName(), 0, 8);
        } catch (SecurityException e) {
            Log.e(TAG, "Could not read Android process exit history", e);
            return;
        }
        ApplicationExitInfo latest = null;
        if (exits != null) {
            for (ApplicationExitInfo exit : exits) {
                if (exit.getTimestamp() > lastCaptured &&
                        (latest == null || exit.getTimestamp() > latest.getTimestamp()))
                    latest = exit;
            }
        }
        if (latest == null) return;

        StringBuilder report = new StringBuilder();
        report.append("Android process exit\n")
                .append("timestamp_ms=").append(latest.getTimestamp()).append('\n')
                .append("process=").append(latest.getProcessName()).append('\n')
                .append("reason=").append(exitReasonName(latest.getReason()))
                .append(" (").append(latest.getReason()).append(")\n")
                .append("status=").append(latest.getStatus()).append('\n')
                .append("importance=").append(latest.getImportance()).append('\n')
                .append("pss_kb=").append(latest.getPss()).append('\n')
                .append("rss_kb=").append(latest.getRss()).append('\n')
                .append("description=").append(latest.getDescription()).append('\n');
        try (InputStream trace = latest.getTraceInputStream()) {
            if (trace != null) {
                report.append("\n--- Android native trace (up to 64 KiB) ---\n");
                ByteArrayOutputStream bytes = new ByteArrayOutputStream();
                byte[] buffer = new byte[4096];
                int remaining = 64 * 1024;
                while (remaining > 0) {
                    int count = trace.read(buffer, 0, Math.min(buffer.length, remaining));
                    if (count < 0) break;
                    bytes.write(buffer, 0, count);
                    remaining -= count;
                }
                report.append(new String(bytes.toByteArray(), java.nio.charset.StandardCharsets.UTF_8));
                if (remaining == 0) report.append("\n[trace truncated at 64 KiB]\n");
            }
        } catch (IOException | SecurityException e) {
            Log.w(TAG, "Could not read Android process trace", e);
            report.append("\n[Android process trace unavailable: ").append(e).append("]\n");
        }

        File files = getFilesDir();
        File current = new File(files, "last_process_exit.txt");
        File previous = new File(files, "previous_process_exit.txt");
        File temporary = new File(files, "last_process_exit.txt.tmp");
        try {
            if (current.isFile())
                java.nio.file.Files.move(current.toPath(), previous.toPath(),
                        java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            try (FileOutputStream output = new FileOutputStream(temporary)) {
                output.write(report.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
                output.getFD().sync();
            }
            java.nio.file.Files.move(temporary.toPath(), current.toPath(),
                    java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            if (!state.edit().putLong("captured_timestamp", latest.getTimestamp()).commit())
                Log.e(TAG, "Could not save Android process-exit checkpoint");
        } catch (IOException e) {
            Log.e(TAG, "Could not persist Android process exit report", e);
        }
    }

    private static String exitReasonName(int reason) {
        switch (reason) {
            case ApplicationExitInfo.REASON_EXIT_SELF: return "EXIT_SELF";
            case ApplicationExitInfo.REASON_SIGNALED: return "SIGNALED";
            case ApplicationExitInfo.REASON_LOW_MEMORY: return "LOW_MEMORY";
            case ApplicationExitInfo.REASON_CRASH: return "CRASH";
            case ApplicationExitInfo.REASON_CRASH_NATIVE: return "CRASH_NATIVE";
            case ApplicationExitInfo.REASON_ANR: return "ANR";
            case ApplicationExitInfo.REASON_INITIALIZATION_FAILURE: return "INITIALIZATION_FAILURE";
            case ApplicationExitInfo.REASON_PERMISSION_CHANGE: return "PERMISSION_CHANGE";
            case ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE: return "EXCESSIVE_RESOURCE_USAGE";
            default: return "UNKNOWN";
        }
    }

'''
replace_once(
    activity,
    "    private void copyLastDiagnosticsToClipboard() {\n",
    exit_capture_method + "    private void copyLastDiagnosticsToClipboard() {\n",
    "private void capturePreviousProcessExit()",
)

old_copy_method = '''    private void copyLastDiagnosticsToClipboard() {
        File saved = new File(getFilesDir(), "last_session_diag.txt");
        if (!saved.isFile() || saved.length() == 0) {
            Toast.makeText(this, R.string.last_diag_empty, Toast.LENGTH_SHORT).show();
            return;
        }
        try {
            byte[] bytes = java.nio.file.Files.readAllBytes(saved.toPath());
            if (bytes.length == 0) {
                Toast.makeText(this, R.string.last_diag_empty, Toast.LENGTH_SHORT).show();
                return;
            }
            String report = new String(bytes, java.nio.charset.StandardCharsets.UTF_8);
            android.content.ClipboardManager cm =
                    (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            if (cm == null) {
                Toast.makeText(this, R.string.diag_copy_failed, Toast.LENGTH_SHORT).show();
                return;
            }
            cm.setPrimaryClip(android.content.ClipData.newPlainText("AC2Recomp last diagnostics", report));
            int lines = 0;
            for (byte value : bytes) if (value == '\\n') lines++;
            if (bytes[bytes.length - 1] != '\\n') lines++;
            Toast.makeText(this, S.f(R.string.last_diag_copied, bytes.length, lines), Toast.LENGTH_SHORT).show();
        } catch (java.io.IOException e) {
            Log.e(TAG, "Could not read saved diagnostics", e);
            Toast.makeText(this, R.string.diag_copy_failed, Toast.LENGTH_SHORT).show();
        }
    }
'''
new_copy_method = '''    private void copyLastDiagnosticsToClipboard() {
        File files = getFilesDir();
        StringBuilder report = new StringBuilder();
        File[] savedReports = {
                new File(files, "last_session_diag.txt"),
                new File(files, "previous_session_diag.txt"),
                new File(files, "last_process_exit.txt"),
                new File(files, "previous_process_exit.txt"),
                new File(files, "latest_crash_context.txt"),
                new File(files, "previous_crash_context.txt"),
                new File(userDir(), "ac2recomp.log"),
                new File(userDir(), "stderr.log")
        };
        String[] titles = {
                "Most recent session snapshot",
                "Previous session snapshot",
                "Most recent Android process exit",
                "Previous Android process exit",
                "Latest native crash context",
                "Previous native crash context",
                "Native runtime log",
                "Native stderr log"
        };
        try {
            for (int i = 0; i < savedReports.length; i++) {
                File saved = savedReports[i];
                if (saved.isFile() && saved.length() > 0) {
                    report.append("\\n===== ").append(titles[i]).append(" =====\\n");
                    report.append(new String(java.nio.file.Files.readAllBytes(saved.toPath()),
                            java.nio.charset.StandardCharsets.UTF_8));
                }
            }
            if (report.length() == 0) {
                Toast.makeText(this, R.string.last_diag_empty, Toast.LENGTH_SHORT).show();
                return;
            }
            byte[] bytes = report.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
            android.content.ClipboardManager cm =
                    (android.content.ClipboardManager) getSystemService(CLIPBOARD_SERVICE);
            if (cm == null) {
                Toast.makeText(this, R.string.diag_copy_failed, Toast.LENGTH_SHORT).show();
                return;
            }
            cm.setPrimaryClip(android.content.ClipData.newPlainText("AC3 Probe saved diagnostics", report));
            int lines = 0;
            for (byte value : bytes) if (value == '\\n') lines++;
            if (bytes.length > 0 && bytes[bytes.length - 1] != '\\n') lines++;
            Toast.makeText(this, S.f(R.string.last_diag_copied, bytes.length, lines), Toast.LENGTH_SHORT).show();
        } catch (IOException e) {
            Log.e(TAG, "Could not read saved diagnostics", e);
            Toast.makeText(this, R.string.diag_copy_failed, Toast.LENGTH_SHORT).show();
        }
    }
'''
replace_once(
    activity,
    old_copy_method,
    new_copy_method,
    "AC3 Probe saved diagnostics",
)
replace_once(
    activity,
    '        File[] savedReports = {\n'
    '                new File(files, "last_session_diag.txt"),\n'
    '                new File(files, "stderr.log"),\n'
    '                new File(files, "previous_session_diag.txt"),\n'
    '                new File(files, "last_process_exit.txt"),\n'
    '                new File(files, "previous_process_exit.txt")\n'
    '        };',
    '        File[] savedReports = {\n'
    '                new File(files, "last_session_diag.txt"),\n'
    '                new File(files, "previous_session_diag.txt"),\n'
    '                new File(files, "last_process_exit.txt"),\n'
    '                new File(files, "previous_process_exit.txt"),\n'
    '                new File(files, "latest_crash_context.txt"),\n'
    '                new File(files, "previous_crash_context.txt"),\n'
    '                new File(userDir(), "ac2recomp.log"),\n'
    '                new File(userDir(), "stderr.log")\n'
    '        };',
    'new File(userDir(), "stderr.log")',
)
replace_once(
    activity,
    '        String[] titles = {\n'
    '                "Most recent session snapshot",\n'
    '                "Native stderr log",\n'
    '                "Previous session snapshot",\n'
    '                "Most recent Android process exit",\n'
    '                "Previous Android process exit"\n'
    '        };',
    '        String[] titles = {\n'
    '                "Most recent session snapshot",\n'
    '                "Previous session snapshot",\n'
    '                "Most recent Android process exit",\n'
    '                "Previous Android process exit",\n'
    '                "Latest native crash context",\n'
    '                "Previous native crash context",\n'
    '                "Native runtime log",\n'
    '                "Native stderr log"\n'
    '        };',
    '"Native runtime log"',
)
replace_once(
    activity,
    '                new File(files, "previous_process_exit.txt"),\n'
    '                new File(userDir(), "ac2recomp.log"),',
    '                new File(files, "previous_process_exit.txt"),\n'
    '                new File(files, "latest_crash_context.txt"),\n'
    '                new File(files, "previous_crash_context.txt"),\n'
    '                new File(userDir(), "ac2recomp.log"),',
    'new File(files, "latest_crash_context.txt")',
)
replace_once(
    activity,
    '                "Previous Android process exit",\n'
    '                "Native runtime log",',
    '                "Previous Android process exit",\n'
    '                "Latest native crash context",\n'
    '                "Previous native crash context",\n'
    '                "Native runtime log",',
    '"Latest native crash context"',
)
replace_once(
    activity,
    '        File[] savedReports = {\n'
    '                new File(files, "last_session_diag.txt"),\n'
    '                new File(files, "previous_session_diag.txt"),\n'
    '                new File(files, "last_process_exit.txt"),\n'
    '                new File(files, "previous_process_exit.txt"),\n'
    '                new File(files, "latest_crash_context.txt"),\n'
    '                new File(files, "previous_crash_context.txt"),\n'
    '                new File(userDir(), "ac2recomp.log"),\n'
    '                new File(userDir(), "stderr.log")\n'
    '        };\n'
    '        String[] titles = {\n'
    '                "Most recent session snapshot",\n'
    '                "Previous session snapshot",\n'
    '                "Most recent Android process exit",\n'
    '                "Previous Android process exit",\n'
    '                "Latest native crash context",\n'
    '                "Previous native crash context",\n'
    '                "Native runtime log",\n'
    '                "Native stderr log"\n'
    '        };\n',
    "        File[] savedReports = savedDiagnosticFiles();\n"
    "        String[] titles = savedDiagnosticTitles();\n",
    "File[] savedReports = savedDiagnosticFiles();",
)
replace_once(
    activity,
    "    private void copyLastDiagnosticsToClipboard() {\n"
    "        File files = getFilesDir();\n"
    "        StringBuilder report = new StringBuilder();\n",
    "    private void copyLastDiagnosticsToClipboard() {\n"
    "        StringBuilder report = new StringBuilder();\n",
    "File[] savedReports = savedDiagnosticFiles();",
)
activity_path = root / activity
activity_content = activity_path.read_text()
unused_clipboard_files = (
    "    private void copyLastDiagnosticsToClipboard() {\n"
    "        File files = getFilesDir();\n"
)
if unused_clipboard_files in activity_content:
    if activity_content.count(unused_clipboard_files) != 1:
        raise SystemExit(f"unexpected source in {activity_path}: duplicate clipboard setup")
    activity_path.write_text(activity_content.replace(
        unused_clipboard_files,
        "    private void copyLastDiagnosticsToClipboard() {\n",
        1,
    ))
diagnostic_file_helpers = r'''    private File[] savedDiagnosticFiles() {
        File files = getFilesDir();
        return new File[] {
                new File(files, "last_session_diag.txt"),
                new File(files, "previous_session_diag.txt"),
                new File(files, "last_process_exit.txt"),
                new File(files, "previous_process_exit.txt"),
                new File(files, "latest_crash_context.txt"),
                new File(files, "previous_crash_context.txt"),
                new File(userDir(), "ac2recomp.log"),
                new File(userDir(), "stderr.log")
        };
    }

    private String[] savedDiagnosticTitles() {
        return new String[] {
                "Most recent session snapshot",
                "Previous session snapshot",
                "Most recent Android process exit",
                "Previous Android process exit",
                "Latest native crash context",
                "Previous native crash context",
                "Native runtime log",
                "Native stderr log"
        };
    }

'''
replace_once(
    activity,
    "    private void copyLastDiagnosticsToClipboard() {\n",
    diagnostic_file_helpers + "    private void copyLastDiagnosticsToClipboard() {\n",
    "private File[] savedDiagnosticFiles()",
)
replace_once(
    activity,
    "        try {\n"
    "            for (int i = 0; i < savedReports.length; i++) {\n",
    "        long totalBytes = 0;\n"
    "        for (File saved : savedReports) {\n"
    "            if (saved.isFile()) totalBytes += saved.length();\n"
    "        }\n"
    "        if (totalBytes > MAX_CLIPBOARD_DIAGNOSTICS_BYTES) {\n"
    "            Toast.makeText(this, R.string.diag_clipboard_too_large, Toast.LENGTH_LONG).show();\n"
    "            return;\n"
    "        }\n"
    "        try {\n"
    "            for (int i = 0; i < savedReports.length; i++) {\n",
    "totalBytes > MAX_CLIPBOARD_DIAGNOSTICS_BYTES",
)
replace_once(
    activity,
    "        if (res != RESULT_OK || data == null || data.getData() == null) { launcher.showImport(); return; }\n",
    "        if (req == REQ_EXPORT_FULL_DIAGNOSTICS) {\n"
    "            if (res != RESULT_OK || data == null || data.getData() == null) return;\n"
    "            Uri outUri = data.getData();\n"
    "            launcher.setStatusNotice(S.t(R.string.diag_exporting));\n"
    "            new Thread(() -> {\n"
    "                String error = writeSavedDiagnosticsExport(outUri);\n"
    "                ui.post(() -> launcher.setStatusNotice(error == null\n"
    "                        ? S.t(R.string.diag_exported)\n"
    "                        : S.f(R.string.diag_export_failed, error)));\n"
    "            }, \"diagnostics-export\").start();\n"
    "            return;\n"
    "        }\n"
    "        if (res != RESULT_OK || data == null || data.getData() == null) { launcher.showImport(); return; }\n",
    "if (req == REQ_EXPORT_FULL_DIAGNOSTICS)",
)
full_diagnostics_export = r'''    private void createFullDiagnosticsDocument() {
        String timestamp = new java.text.SimpleDateFormat(
                "yyyyMMdd-HHmmss", java.util.Locale.US).format(new java.util.Date());
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("text/plain");
        intent.putExtra(Intent.EXTRA_TITLE, "ac3-probe-full-diagnostics-" + timestamp + ".txt");
        try {
            startActivityForResult(intent, REQ_EXPORT_FULL_DIAGNOSTICS);
        } catch (Exception e) {
            launcher.setStatusNotice(S.f(R.string.no_picker, e.getMessage()));
        }
    }

    private String writeSavedDiagnosticsExport(Uri uri) {
        File[] sources = savedDiagnosticFiles();
        String[] titles = savedDiagnosticTitles();
        boolean found = false;
        for (File source : sources)
            if (source.isFile() && source.length() > 0) found = true;
        if (!found)
            return getString(R.string.diag_export_empty);

        try {
            java.io.OutputStream destination = getContentResolver().openOutputStream(uri, "wt");
            if (destination == null)
                return "The selected destination could not be opened.";
            try (java.io.OutputStream output = destination) {
                String header = "AC3 Probe full diagnostics\n" + buildIdentity() + "\n";
                output.write(header.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                byte[] buffer = new byte[64 * 1024];
                for (int i = 0; i < sources.length; i++) {
                    File source = sources[i];
                    if (!source.isFile() || source.length() == 0) continue;
                    String section = "\n===== " + titles[i] + " =====\n";
                    output.write(section.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                    try (InputStream input = new java.io.FileInputStream(source)) {
                        int count;
                        while ((count = input.read(buffer)) != -1)
                            output.write(buffer, 0, count);
                    }
                    output.write('\n');
                }
                output.flush();
            }
            return null;
        } catch (IOException | SecurityException e) {
            Log.e(TAG, "Could not export full diagnostics", e);
            return e.getMessage() != null ? e.getMessage() : e.toString();
        }
    }

'''
replace_once(
    activity,
    "    void immersive() {\n",
    full_diagnostics_export + "    void immersive() {\n",
    "private String writeSavedDiagnosticsExport(Uri uri)",
)

vkd3d_source = r'''#include "tmrt.h"
#include "tmcom.h"

#ifdef AC_LAZY_JIT
#include <vkd3d_shader.h>
#include <stdlib.h>
#include <string.h>

#define D3D_E_POINTER       0x80004003u
#define D3D_E_OUTOFMEMORY   0x8007000eu
#define D3D_E_NOTIMPL       0x80004001u
#define D3D_E_INVALIDARG    0x80070057u
#define D3D_E_FAIL          0x80004005u
#define GUEST_MEM_COMMIT    0x1000u
#define MAX_HLSL_SIZE       (16u * 1024u * 1024u)
#define MAX_STRING_SIZE     4096u

typedef struct {
    uint32_t data_va;
    uint32_t size;
} guest_blob;

static uint32_t g_mbi;
static tm_com_class g_blob_class;

static const tm_guid IID_ID3DBlob = {
    0x8ba5fb08u, 0x5195u, 0x40e2u,
    {0xac, 0x58, 0x0d, 0x98, 0x9c, 0x3a, 0x01, 0x02}
};

static int guest_range_valid(uint32_t va, uint32_t size)
{
    uint64_t cursor = va;
    uint64_t end = cursor + size;

    if (!va || !size || end > 0x100000000ull || !g_mbi)
        return 0;

    while (cursor < end) {
        uint32_t region_base, region_size;
        uint64_t region_end;

        if (tm_vm_query((uint32_t)cursor, g_mbi) != 28
                || rd32(g_mbi + 16) != GUEST_MEM_COMMIT)
            return 0;

        region_base = rd32(g_mbi);
        region_size = rd32(g_mbi + 12);
        region_end = (uint64_t)region_base + region_size;
        if (cursor < region_base || region_end <= cursor)
            return 0;
        cursor = region_end < end ? region_end : end;
    }

    return 1;
}

static char *copy_guest_string(uint32_t va, int *valid)
{
    uint64_t cursor = va;
    uint32_t length = 0;
    char *copy;

    *valid = 0;
    if (!va) {
        *valid = 1;
        return NULL;
    }

    while (length < MAX_STRING_SIZE) {
        uint32_t region_base, region_size;
        uint64_t region_end;
        size_t available;
        const char *start, *terminator;

        if (cursor > UINT32_MAX
                || tm_vm_query((uint32_t)cursor, g_mbi) != 28
                || rd32(g_mbi + 16) != GUEST_MEM_COMMIT)
            return NULL;

        region_base = rd32(g_mbi);
        region_size = rd32(g_mbi + 12);
        region_end = (uint64_t)region_base + region_size;
        if (cursor < region_base || region_end <= cursor)
            return NULL;

        available = region_end - cursor < MAX_STRING_SIZE - length
                ? (size_t)(region_end - cursor) : MAX_STRING_SIZE - length;
        start = (const char *)G2H((uint32_t)cursor);
        terminator = memchr(start, 0, available);
        if (terminator) {
            size_t total = length + (size_t)(terminator - start);
            copy = malloc(total + 1);
            if (!copy)
                return NULL;
            memcpy(copy, G2H(va), total + 1);
            *valid = 1;
            return copy;
        }

        length += (uint32_t)available;
        cursor += available;
    }

    return NULL;
}

static void blob_destroy(void *opaque)
{
    guest_blob *blob = opaque;
    if (!blob)
        return;
    if (blob->data_va)
        tm_gfree(blob->data_va);
    free(blob);
}

static uint32_t blob_create(const void *data, size_t size)
{
    guest_blob *blob;
    uint32_t data_va, object_va;
    uint32_t allocation_size;

    if (size > UINT32_MAX)
        return 0;
    allocation_size = size ? (uint32_t)size : 1;
    data_va = tm_galloc(allocation_size);
    if (!data_va)
        return 0;
    if (size)
        memcpy(G2H(data_va), data, size);

    blob = calloc(1, sizeof(*blob));
    if (!blob) {
        tm_gfree(data_va);
        return 0;
    }
    blob->data_va = data_va;
    blob->size = (uint32_t)size;
    object_va = tm_com_new(&g_blob_class, blob);
    if (!object_va) {
        blob_destroy(blob);
        return 0;
    }
    return object_va;
}

static void blob_query_interface(void)
{
    uint32_t self = ARG(0), iid = ARG(1), out = ARG(2);

    if (!out || !guest_range_valid(out, 4) || !iid || !guest_range_valid(iid, 16))
        RET(D3D_E_POINTER, 3);
    wr32(out, 0);
    if (tm_guid_eq(iid, &TM_IID_IUnknown) || tm_guid_eq(iid, &IID_ID3DBlob)) {
        wr32(out, self);
        RET(tm_com_addref(self), 3);
    }
    RET(E_NOINTERFACE, 3);
}

static void blob_add_ref(void)
{
    RET(tm_com_addref(ARG(0)), 1);
}

static void blob_release(void)
{
    RET(tm_com_release(ARG(0), blob_destroy), 1);
}

static void blob_get_buffer_pointer(void)
{
    guest_blob *blob = tm_com_host(ARG(0));
    RET(blob ? blob->data_va : 0, 1);
}

static void blob_get_buffer_size(void)
{
    guest_blob *blob = tm_com_host(ARG(0));
    RET(blob ? blob->size : 0, 1);
}

static tm_shim_fn g_blob_methods[] = {
    blob_query_interface, blob_add_ref, blob_release,
    blob_get_buffer_pointer, blob_get_buffer_size
};

static const char *g_blob_method_names[] = {
    "QueryInterface", "AddRef", "Release", "GetBufferPointer", "GetBufferSize"
};

static tm_com_class g_blob_class = {
    "ID3DBlob", 5, g_blob_methods, g_blob_method_names, 0x4433424cu, 0, 0
};

static uint32_t vkd3d_hresult(int result)
{
    if (result == VKD3D_OK)
        return S_OK;
    if (result == VKD3D_ERROR_OUT_OF_MEMORY)
        return D3D_E_OUTOFMEMORY;
    if (result == VKD3D_ERROR_INVALID_ARGUMENT)
        return D3D_E_INVALIDARG;
    if (result == VKD3D_ERROR_NOT_IMPLEMENTED)
        return D3D_E_NOTIMPL;
    return D3D_E_FAIL;
}

static void shim_D3DCompile(void)
{
    uint32_t source_va = ARG(0), source_size = ARG(1);
    uint32_t filename_va = ARG(2), defines_va = ARG(3), include_va = ARG(4);
    uint32_t entry_va = ARG(5), profile_va = ARG(6);
    uint32_t flags1 = ARG(7), flags2 = ARG(8);
    uint32_t shader_out = ARG(9), errors_out = ARG(10);
    char *filename = NULL, *entry = NULL, *profile = NULL;
    int filename_valid, entry_valid, profile_valid, result;
    struct vkd3d_shader_hlsl_source_info hlsl_info = {0};
    struct vkd3d_shader_compile_info compile_info = {0};
    struct vkd3d_shader_code bytecode = {0};
    char *messages = NULL;
    uint32_t shader_blob = 0, errors_blob = 0, hr;
    int output_failure = 0;

    if (!g_mbi)
        g_mbi = tm_galloc(28);
    if (!g_mbi)
        RET(D3D_E_OUTOFMEMORY, 11);

    if ((shader_out && !guest_range_valid(shader_out, 4))
            || (errors_out && !guest_range_valid(errors_out, 4)))
        RET(D3D_E_POINTER, 11);
    if (shader_out)
        wr32(shader_out, 0);
    if (errors_out)
        wr32(errors_out, 0);

    if (!source_va || !source_size || source_size > MAX_HLSL_SIZE
            || !entry_va || !profile_va || !guest_range_valid(source_va, source_size))
        RET(D3D_E_INVALIDARG, 11);
    if (defines_va || include_va || flags1 || flags2) {
        TM_WARN("D3DCompile unsupported arguments: defines=%08x include=%08x flags=%08x/%08x",
                defines_va, include_va, flags1, flags2);
        RET(D3D_E_NOTIMPL, 11);
    }

    filename = copy_guest_string(filename_va, &filename_valid);
    entry = copy_guest_string(entry_va, &entry_valid);
    profile = copy_guest_string(profile_va, &profile_valid);
    if (!filename_valid || !entry_valid || !profile_valid || !entry || !profile) {
        free(filename);
        free(entry);
        free(profile);
        RET(D3D_E_INVALIDARG, 11);
    }

    hlsl_info.type = VKD3D_SHADER_STRUCTURE_TYPE_HLSL_SOURCE_INFO;
    hlsl_info.entry_point = entry;
    hlsl_info.profile = profile;
    compile_info.type = VKD3D_SHADER_STRUCTURE_TYPE_COMPILE_INFO;
    compile_info.next = &hlsl_info;
    compile_info.source.code = G2H(source_va);
    compile_info.source.size = source_size;
    compile_info.source_type = VKD3D_SHADER_SOURCE_HLSL;
    compile_info.target_type = VKD3D_SHADER_TARGET_DXBC_TPF;
    compile_info.log_level = VKD3D_SHADER_LOG_INFO;
    compile_info.source_name = filename;

    result = vkd3d_shader_compile(&compile_info, &bytecode, &messages);
    hr = vkd3d_hresult(result);

    if (result == VKD3D_OK && shader_out)
        shader_blob = blob_create(bytecode.code, bytecode.size);
    if (errors_out && messages && messages[0])
        errors_blob = blob_create(messages, strlen(messages));
    if ((result == VKD3D_OK && shader_out && !shader_blob)
            || (errors_out && messages && messages[0] && !errors_blob))
        output_failure = 1;

    if (output_failure) {
        if (shader_blob)
            tm_com_release(shader_blob, blob_destroy);
        if (errors_blob)
            tm_com_release(errors_blob, blob_destroy);
        shader_blob = errors_blob = 0;
        hr = D3D_E_OUTOFMEMORY;
    }

    if (shader_out)
        wr32(shader_out, shader_blob);
    if (errors_out)
        wr32(errors_out, errors_blob);

    if (result != VKD3D_OK)
        TM_WARN("D3DCompile failed for %s/%s (vkd3d result %d)", entry, profile, result);
    vkd3d_shader_free_shader_code(&bytecode);
    vkd3d_shader_free_messages(messages);
    free(filename);
    free(entry);
    free(profile);
    RET(hr, 11);
}

void ac_d3dcompiler_register(void)
{
    tm_com_class_init(&g_blob_class);
    static const tm_shim_def defs[] = {
        {"d3dcompiler_43.dll", "D3DCompile", shim_D3DCompile},
    };
    tm_register_shims(defs, sizeof(defs) / sizeof(defs[0]));
}
#else
void ac_d3dcompiler_register(void)
{
}
#endif
'''
vkd3d_source_path = root / "runtime/src/ac_d3dcompiler.c"
if not vkd3d_source_path.exists():
    vkd3d_source_path.write_text(vkd3d_source, encoding="utf-8")
elif "shim_D3DCompile" not in vkd3d_source_path.read_text():
    raise SystemExit(f"unexpected existing source in {vkd3d_source_path}")

shims = "runtime/src/shims_all.c"
replace_once(
    shims,
    "void ac_d3dx9_register(void);",
    "void ac_d3dx9_register(void);\n"
    "void ac_d3dcompiler_register(void);",
    "void ac_d3dcompiler_register(void);",
)
replace_once(
    shims,
    "    ac_d3dx9_register();",
    "    ac_d3dx9_register();\n"
    "    ac_d3dcompiler_register();",
    "    ac_d3dcompiler_register();",
)

lazy_build = "tools/build_lazy_all.sh"
replace_once(
    lazy_build,
    'sh tools/fetch_deps.sh\n\n'
    'step "2/5 DXVK (Direct3D 9 -> Vulkan) for Android"',
    'sh tools/fetch_deps.sh\n'
    'step "1b/5 vkd3d HLSL-to-DXBC compiler for D3DCompile"\n'
    'sh tools/build_vkd3d_shader_android.sh\n\n'
    'step "2/5 DXVK (Direct3D 9 -> Vulkan) for Android"',
    "build_vkd3d_shader_android.sh",
)

cmake = "android/native/CMakeLists.txt"
replace_once(
    cmake,
    "if(AC_LAZY_JIT)\n"
    "  add_library(acrecomp SHARED ${CMAKE_CURRENT_SOURCE_DIR}/jni_main.c ${CMAKE_CURRENT_SOURCE_DIR}/vk_driver.cpp ${RT_SOURCES})\n",
    "if(AC_LAZY_JIT)\n"
    "  set(VKD3D_SHADER_LIB ${AC_ROOT}/work/vkd3d-1.4/build-android/.libs/libvkd3d-shader.a)\n"
    "  set(VKD3D_COMMON_LIB ${AC_ROOT}/work/vkd3d-1.4/build-android/.libs/libvkd3d-common.a)\n"
    "  if(NOT EXISTS ${VKD3D_SHADER_LIB} OR NOT EXISTS ${VKD3D_COMMON_LIB})\n"
    '    message(FATAL_ERROR "vkd3d shader archives are missing; run tools/build_vkd3d_shader_android.sh first")\n'
    "  endif()\n"
    "  add_library(acrecomp SHARED ${CMAKE_CURRENT_SOURCE_DIR}/jni_main.c ${CMAKE_CURRENT_SOURCE_DIR}/vk_driver.cpp ${RT_SOURCES})\n",
    "set(VKD3D_SHADER_LIB",
)
replace_once(
    cmake,
    "  target_include_directories(acrecomp PRIVATE ${AC_ROOT}/runtime/include ${PCRECOMP}/runtime/recomp32)\n",
    "  target_include_directories(acrecomp PRIVATE ${AC_ROOT}/runtime/include ${PCRECOMP}/runtime/recomp32 ${AC_ROOT}/work/vkd3d-1.4/include)\n",
    "work/vkd3d-1.4/include)",
)
replace_once(
    cmake,
    "  target_link_libraries(acrecomp PRIVATE ${AC_JIT_LIB} ac_d3d9 ac_d3d11 ac_dxvk9 vulkan aaudio log android m)\n",
    "  target_link_libraries(acrecomp PRIVATE ${AC_JIT_LIB} ${VKD3D_SHADER_LIB} ${VKD3D_COMMON_LIB} ac_d3d9 ac_d3d11 ac_dxvk9 vulkan aaudio log android m dl)\n",
    "${VKD3D_SHADER_LIB} ${VKD3D_COMMON_LIB}",
)

dockerfile = "build/Dockerfile"
replace_once(
    dockerfile,
    "      python3 python3-pip git ca-certificates curl unzip xz-utils make perl file openssl \\\n",
    "      python3 python3-pip git ca-certificates curl unzip xz-utils make perl file openssl \\\n"
    "      autoconf automake flex bison libtool libtool-bin pkg-config spirv-headers \\\n",
    "spirv-headers",
)

notices = "THIRD_PARTY_NOTICES.md"
replace_once(
    notices,
    "| [dxvk-native](https://github.com/Joshua-Ashton/dxvk-native) (Direct3D 9 → Vulkan) | `native-1.9.2b` (`c8dc91fa`) | zlib/libpng (`gfx/dxvk9/DXVK-LICENSE`) |\n",
    "| [dxvk-native](https://github.com/Joshua-Ashton/dxvk-native) (Direct3D 9 → Vulkan) | `native-1.9.2b` (`c8dc91fa`) | zlib/libpng (`gfx/dxvk9/DXVK-LICENSE`) |\n"
    "| [vkd3d-shader](https://gitlab.winehq.org/wine/vkd3d) (HLSL → DXBC for `D3DCompile`) | `1.4` (pinned SHA-256 in `tools/build_vkd3d_shader_android.sh`) | LGPL-2.1-or-later (`work/vkd3d-1.4/COPYING`) |\n",
    "vkd3d-shader",
)

build_vkd3d_script = r'''#!/bin/sh
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK="$ROOT/work"
SOURCE="$WORK/vkd3d-1.4"
BUILD="$SOURCE/build-android"
ARCHIVE="$WORK/vkd3d-1.4.tar.xz"
URL="https://dl.winehq.org/vkd3d/source/vkd3d-1.4.tar.xz"
SHA256="c8ba85f60482c873c056cf6dbb0eaf791bc8ab7d16d62a47f37b9841b6a90abd"
NDK=${ANDROID_NDK:-${ANDROID_SDK:-/sdk}/ndk/27.3.13750724}
BIN="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"

mkdir -p "$WORK"
if [ ! -f "$ARCHIVE" ]; then
  curl -fL "$URL" -o "$ARCHIVE.tmp"
  printf '%s  %s\n' "$SHA256" "$ARCHIVE.tmp" | sha256sum -c -
  mv "$ARCHIVE.tmp" "$ARCHIVE"
else
  printf '%s  %s\n' "$SHA256" "$ARCHIVE" | sha256sum -c -
fi

if [ ! -f "$SOURCE/configure" ]; then
  tar -xJf "$ARCHIVE" -C "$WORK"
fi
[ -f "$SOURCE/configure" ] || {
  echo "vkd3d 1.4 release archive did not contain configure" >&2
  exit 1
}

mkdir -p "$BUILD"
cd "$BUILD"
export CC="$BIN/aarch64-linux-android24-clang"
export AR="$BIN/llvm-ar"
export RANLIB="$BIN/llvm-ranlib"
export NM="$BIN/llvm-nm"
export CFLAGS="-O2 -fPIC"
SPIRV_HEADERS="$WORK/vkd3d-spirv-headers"
[ -f /usr/include/spirv/unified1/spirv.h ] || {
  echo "SPIR-V-Headers are missing; install the spirv-headers build dependency" >&2
  exit 1
}
mkdir -p "$SPIRV_HEADERS"
cp -a /usr/include/spirv "$SPIRV_HEADERS/"
export CPPFLAGS="-I$SPIRV_HEADERS"
export PTHREAD_LIBS="-lc"
export VULKAN_LIBS="-lvulkan"
export SONAME_LIBVULKAN="libvulkan.so"

if [ ! -f Makefile ]; then
  ../configure --host=aarch64-linux-android --disable-tests \
    --with-ncurses=no --with-xcb=no --with-spirv-tools=no
fi
make -j"${JOBS:-$(nproc)}" include/private/vkd3d_version.h libvkd3d-shader.la

test -f .libs/libvkd3d-shader.a
test -f .libs/libvkd3d-common.a
'''
build_vkd3d_path = root / "tools/build_vkd3d_shader_android.sh"
if not build_vkd3d_path.exists():
    build_vkd3d_path.write_text(build_vkd3d_script, encoding="utf-8")
    build_vkd3d_path.chmod(0o755)
elif "c8ba85f60482c873c056cf6dbb0eaf791bc8ab7d16d62a47f37b9841b6a90abd" not in build_vkd3d_path.read_text():
    raise SystemExit(f"unexpected existing script in {build_vkd3d_path}")
replace_once(
    "tools/build_vkd3d_shader_android.sh",
    'export CFLAGS="-O2 -fPIC"\n',
    'export CFLAGS="-O2 -fPIC"\n'
    'SPIRV_HEADERS="$WORK/vkd3d-spirv-headers"\n'
    '[ -f /usr/include/spirv/unified1/spirv.h ] || {\n'
    '  echo "SPIR-V-Headers are missing; install the spirv-headers build dependency" >&2\n'
    '  exit 1\n'
    '}\n'
    'mkdir -p "$SPIRV_HEADERS"\n'
    'cp -a /usr/include/spirv "$SPIRV_HEADERS/"\n'
    'export CPPFLAGS="-I$SPIRV_HEADERS"\n',
    "export CPPFLAGS=",
)

thread = "runtime/src/thread.c"
replace_once(
    thread,
    "    if (tm_mem_init() != 0) return 90;\n"
    "    tm_shims_register_all();\n"
    "    if (tm_load_image(exe_path) != 0) return 91;\n",
    "    if (tm_mem_init() != 0) return 90;\n"
    "    /* Map fixed image ranges before shim registration allocates guest heap pages. */\n"
    "    if (tm_load_image(exe_path) != 0) return 91;\n"
    "    tm_shims_register_all();\n",
    "    if (tm_load_image(exe_path) != 0) return 91;\n    tm_shims_register_all();",
)
replace_once(
    thread,
    "    if (tm_mem_init() != 0) return 90;\n"
    "    if (tm_load_image(exe_path) != 0) return 91;\n",
    "    if (tm_mem_init() != 0) return 90;\n"
    "    /* Map fixed image ranges before shim registration allocates guest heap pages. */\n"
    "    if (tm_load_image(exe_path) != 0) return 91;\n",
    "Map fixed image ranges before shim registration",
)
