#!/usr/bin/env python3
"""Apply AC3 probe diagnostics, synchronization, D3D11/DXGI, and compiler patches."""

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


def restore_once(relative: str, patched: str, original: str) -> None:
    path = root / relative
    content = path.read_text()
    if patched not in content:
        return
    if content.count(patched) != 1:
        raise SystemExit(f"unexpected source in {path}: expected one PanVK patch")
    path.write_text(content.replace(patched, original, 1))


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
cs_runtime = "runtime/src/k32_core.c"
replace_once(
    cs_runtime,
    "    if (elapsed >= 50000000ull)\n"
    "        tm_diag_record(TM_DIAG_WAIT_SLOW, g_cur_func, elapsed, ms, (int32_t)result);\n"
    "    return result;\n",
    "    if (elapsed >= 50000000ull)\n"
    "        tm_diag_record(TM_DIAG_WAIT_SLOW, g_cur_func, elapsed, ms, (int32_t)result);\n"
    "    if (!tm_is_ac2_steam() && result == WAIT_TIMEOUT\n"
    "            && ms != 0xFFFFFFFFu && ms >= 50) {\n"
    "        static __thread uint64_t last_wait_trace_ns;\n"
    "        uint64_t now = tm_now_ns();\n"
    "        if (!last_wait_trace_ns || now - last_wait_trace_ns >= 1000000000ull) {\n"
    "            TM_INFO(\"Timed wait trace: tid=%u from=%08X count=%u wait_all=%d timeout_ms=%u result=%08X handles=%08X,%08X,%08X,%08X elapsed_ms=%llu\",\n"
    "                    tm_thread_id(), g_cur_func, n, all, ms, result,\n"
    "                    n > 0 ? hs[0] : 0, n > 1 ? hs[1] : 0,\n"
    "                    n > 2 ? hs[2] : 0, n > 3 ? hs[3] : 0,\n"
    "                    (unsigned long long)(elapsed / 1000000ull));\n"
    "            last_wait_trace_ns = now;\n"
    "        }\n"
    "    }\n"
    "    return result;\n",
    "Timed wait trace: tid=%u from=%08X",
)
replace_once(
    cs_runtime,
    "static uint32_t g_cs_gen;   /* bumped (under the sync mutex) by every final Leave */\n",
    "static uint32_t g_cs_gen;   /* bumped (under the sync mutex) by every final Leave */\n"
    "static uint32_t g_cs_trace_target;\n"
    "static uint64_t g_cs_trace_start_ns;\n"
    "static int g_cs_trace_wait_logged;\n"
    "static int g_cs_trace_acquire_logged;\n"
    "static int g_cs_trace_release_logged;\n",
    "g_cs_trace_target;",
)
replace_once(
    cs_runtime,
    "    while (rd32(cs + 12)) {\n"
    "        if (!wait_started) wait_started = tm_now_ns();\n",
    "    while (rd32(cs + 12)) {\n"
    "        if (cs == g_cs_trace_target && !g_cs_trace_wait_logged) {\n"
    "            TM_INFO(\"CriticalSection trace contended: cs=%08X waiter=%u owner=%u recursion=%u from=%08X\",\n"
    "                    cs, me, rd32(cs + 12), rd32(cs + 8), g_cur_func);\n"
    "            g_cs_trace_wait_logged = 1;\n"
    "        }\n"
    "        if (!wait_started) wait_started = tm_now_ns();\n",
    "CriticalSection trace contended:",
)
replace_once(
    cs_runtime,
    "    wr32(cs + 4, 0);\n"
    "    if (wait_started) {\n",
    "    wr32(cs + 4, 0);\n"
    "    if (cs == g_cs_trace_target && wait_started && !g_cs_trace_acquire_logged) {\n"
    "        uint32_t waited_ms = (uint32_t)((tm_now_ns() - wait_started) / 1000000ull);\n"
    "        TM_INFO(\"CriticalSection trace acquired: cs=%08X tid=%u waited_ms=%u from=%08X\",\n"
    "                cs, me, waited_ms, g_cur_func);\n"
    "        g_cs_trace_acquire_logged = 1;\n"
    "    }\n"
    "    if (wait_started) {\n",
    "CriticalSection trace acquired:",
)
replace_once(
    cs_runtime,
    "    if (rd32(cs + 12) != tm_thread_id()) {\n"
    "        TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X\", cs, rd32(cs + 12), g_cur_func);\n",
    "    if (rd32(cs + 12) != tm_thread_id()) {\n"
    "        if (!g_cs_trace_target && rd32(cs + 12)) {\n"
    "            g_cs_trace_target = cs;\n"
    "            g_cs_trace_start_ns = tm_now_ns();\n"
    "            TM_INFO(\"CriticalSection trace target: cs=%08X caller_tid=%u owner=%u recursion=%u from=%08X\",\n"
    "                    cs, tm_thread_id(), rd32(cs + 12), rd32(cs + 8), g_cur_func);\n"
    "        }\n"
    "        TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X\", cs, rd32(cs + 12), g_cur_func);\n",
    "CriticalSection trace target:",
)
replace_once(
    cs_runtime,
    "static int g_cs_trace_release_logged;\n",
    "static int g_cs_trace_release_logged;\n"
    "static int g_cs_trace_recursive_enter_logged;\n"
    "static int g_cs_trace_owner_leave_logged;\n",
    "g_cs_trace_recursive_enter_logged;",
)
replace_once(
    cs_runtime,
    "    if (owner == me) { wr32(cs + 8, rd32(cs + 8) + 1); return; }\n",
    "    if (owner == me) {\n"
    "        if (cs == g_cs_trace_target && !g_cs_trace_recursive_enter_logged) {\n"
    "                TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=Enter recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func, rd32(g_esp + 8));\n"
    "            g_cs_trace_recursive_enter_logged = 1;\n"
    "        }\n"
    "        wr32(cs + 8, rd32(cs + 8) + 1);\n"
    "        return;\n"
    "    }\n",
    "api=Enter recursion=",
)
replace_once(
    cs_runtime,
    "    if (owner == me) { wr32(cs + 8, rd32(cs + 8) + 1); RET(1, 1); }\n",
    "    if (owner == me) {\n"
    "        if (cs == g_cs_trace_target && !g_cs_trace_recursive_enter_logged) {\n"
    "                TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=TryEnter recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func, rd32(g_esp + 8));\n"
    "            g_cs_trace_recursive_enter_logged = 1;\n"
    "        }\n"
    "        wr32(cs + 8, rd32(cs + 8) + 1);\n"
    "        RET(1, 1);\n"
    "    }\n",
    "api=TryEnter recursion=",
)
replace_once(
    cs_runtime,
    "    uint32_t r = rd32(cs + 8) - 1;\n"
    "    wr32(cs + 8, r);\n",
    "    uint32_t recursion_before = rd32(cs + 8);\n"
    "    uint32_t r = recursion_before - 1;\n"
    "    if (cs == g_cs_trace_target && !g_cs_trace_owner_leave_logged) {\n"
    "            TM_INFO(\"CriticalSection trace owner leave: cs=%08X tid=%u recursion_before=%u recursion_after=%u from=%08X callsite=%08X\",\n"
    "                cs, tm_thread_id(), recursion_before, r, g_cur_func, rd32(g_esp + 8));\n"
    "        g_cs_trace_owner_leave_logged = 1;\n"
    "    }\n"
    "    if (cs == g_cs_trace_target && !r && !g_cs_trace_release_logged) {\n"
    "        uint32_t since_target_ms = (uint32_t)((tm_now_ns() - g_cs_trace_start_ns) / 1000000ull);\n"
    "        TM_INFO(\"CriticalSection trace released: cs=%08X owner=%u since_target_ms=%u from=%08X\",\n"
    "                cs, tm_thread_id(), since_target_ms, g_cur_func);\n"
    "        g_cs_trace_release_logged = 1;\n"
    "    }\n"
    "    wr32(cs + 8, r);\n",
    "CriticalSection trace released:",
)
replace_once(
    cs_runtime,
    "    uint32_t r = rd32(cs + 8) - 1;\n"
    "    if (cs == g_cs_trace_target && !r && !g_cs_trace_release_logged) {\n",
    "    uint32_t recursion_before = rd32(cs + 8);\n"
    "    uint32_t r = recursion_before - 1;\n"
    "    if (cs == g_cs_trace_target && !g_cs_trace_owner_leave_logged) {\n"
    "        TM_INFO(\"CriticalSection trace owner leave: cs=%08X tid=%u recursion_before=%u recursion_after=%u from=%08X\",\n"
    "                cs, tm_thread_id(), recursion_before, r, g_cur_func);\n"
    "        g_cs_trace_owner_leave_logged = 1;\n"
    "    }\n"
    "    if (cs == g_cs_trace_target && !r && !g_cs_trace_release_logged) {\n",
    "g_cs_trace_owner_leave_logged = 1;",
)
replace_once(
    cs_runtime,
    "TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=Enter recursion=%u from=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func);",
    "TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=Enter recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func, rd32(g_esp + 8));",
    "api=Enter recursion=%u from=%08X callsite=",
)
replace_once(
    cs_runtime,
    "TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=TryEnter recursion=%u from=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func);",
    "TM_INFO(\"CriticalSection trace owner recursion: cs=%08X tid=%u api=TryEnter recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, me, rd32(cs + 8), g_cur_func, rd32(g_esp + 8));",
    "api=TryEnter recursion=%u from=%08X callsite=",
)
replace_once(
    cs_runtime,
    "TM_INFO(\"CriticalSection trace owner leave: cs=%08X tid=%u recursion_before=%u recursion_after=%u from=%08X\",\n"
    "                cs, tm_thread_id(), recursion_before, r, g_cur_func);",
    "TM_INFO(\"CriticalSection trace owner leave: cs=%08X tid=%u recursion_before=%u recursion_after=%u from=%08X callsite=%08X\",\n"
    "                cs, tm_thread_id(), recursion_before, r, g_cur_func, rd32(g_esp + 8));",
    "recursion_after=%u from=%08X callsite=",
)
replace_once(
    cs_runtime,
    "TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X\", cs, rd32(cs + 12), g_cur_func);",
    "TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X callsite=%08X\",\n"
    "                 cs, rd32(cs + 12), g_cur_func, rd32(g_esp + 8));",
    "not owned (owner %u) from %08X callsite=",
)
replace_once(
    cs_runtime,
    "TM_INFO(\"CriticalSection trace target: cs=%08X caller_tid=%u owner=%u recursion=%u from=%08X\",\n"
    "                    cs, tm_thread_id(), rd32(cs + 12), rd32(cs + 8), g_cur_func);",
    "TM_INFO(\"CriticalSection trace target: cs=%08X caller_tid=%u owner=%u recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, tm_thread_id(), rd32(cs + 12), rd32(cs + 8), g_cur_func, rd32(g_esp + 8));",
    "recursion=%u from=%08X callsite=",
)
replace_once(
    cs_runtime,
    "    if (rd32(cs + 12) != tm_thread_id()) {\n"
    "        if (!g_cs_trace_target && rd32(cs + 12)) {\n"
    "            g_cs_trace_target = cs;\n"
    "            g_cs_trace_start_ns = tm_now_ns();\n"
    "            TM_INFO(\"CriticalSection trace target: cs=%08X caller_tid=%u owner=%u recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, tm_thread_id(), rd32(cs + 12), rd32(cs + 8), g_cur_func, rd32(g_esp + 8));\n"
    "        }\n"
    "        TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X callsite=%08X\",\n"
    "                 cs, rd32(cs + 12), g_cur_func, rd32(g_esp + 8));\n"
    "        RET(0, 1);\n"
    "    }\n",
    "    uint32_t owner = rd32(cs + 12);\n"
    "    uint32_t me = tm_thread_id();\n"
    "    if (!owner || !rd32(cs + 8)) {\n"
    "        TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X callsite=%08X\",\n"
    "                cs, owner, g_cur_func, rd32(g_esp + 8));\n"
    "        RET(0, 1);\n"
    "    }\n"
    "    int compat_non_owner_leave = owner != me && !tm_is_ac2_steam();\n"
    "    if (owner != me) {\n"
    "        if (!g_cs_trace_target) {\n"
    "            g_cs_trace_target = cs;\n"
    "            g_cs_trace_start_ns = tm_now_ns();\n"
    "            TM_INFO(\"CriticalSection trace target: cs=%08X caller_tid=%u owner=%u recursion=%u from=%08X callsite=%08X\",\n"
    "                    cs, me, owner, rd32(cs + 8), g_cur_func, rd32(g_esp + 8));\n"
    "        }\n"
    "        TM_WARN(\"LeaveCriticalSection %08X not owned (owner %u) from %08X callsite=%08X compatibility_decrement=%u\",\n"
    "                cs, owner, g_cur_func, rd32(g_esp + 8), compat_non_owner_leave);\n"
    "        if (!compat_non_owner_leave) RET(0, 1);\n"
    "    }\n",
    "compat_non_owner_leave",
)
replace_once(
    cs_runtime,
    "    if (cs == g_cs_trace_target && !g_cs_trace_owner_leave_logged) {\n"
    "        TM_INFO(\"CriticalSection trace owner leave: cs=%08X tid=%u recursion_before=%u recursion_after=%u from=%08X callsite=%08X\",\n"
    "                cs, tm_thread_id(), recursion_before, r, g_cur_func, rd32(g_esp + 8));\n",
    "    if (cs == g_cs_trace_target && !g_cs_trace_owner_leave_logged) {\n"
    "        TM_INFO(\"CriticalSection trace leave: cs=%08X tid=%u owner_before=%u recursion_before=%u recursion_after=%u from=%08X callsite=%08X\",\n"
    "                cs, me, owner, recursion_before, r, g_cur_func, rd32(g_esp + 8));\n",
    "CriticalSection trace leave:",
)
replace_once(
    cs_runtime,
    "TM_INFO(\"CriticalSection trace released: cs=%08X owner=%u since_target_ms=%u from=%08X\",\n"
    "                cs, tm_thread_id(), since_target_ms, g_cur_func);",
    "TM_INFO(\"CriticalSection trace released: cs=%08X leaver=%u since_target_ms=%u from=%08X\",\n"
    "                cs, me, since_target_ms, g_cur_func);",
    "CriticalSection trace released: cs=%08X leaver=",
)
replace_once(
    bridge,
    "    3, 14, 11, 19, 18, 14, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "    3, 14, 11, 19, 18, 14, 43, 223, 8, 11, 10, 8, 7, 7, 9, 9\n",
    "3, 14, 11, 19, 18, 14, 43, 223, 8, 11, 10, 8, 7, 7, 9, 9",
)
replace_once(
    bridge,
    "    if (iid == __uuidof(ID3D11DeviceChild)) return AC_D3D11_CHILD;\n",
    "    if (iid == __uuidof(ID3D11DeviceChild)\n"
    "        || iid == __uuidof(ID3D11CommandList)) return AC_D3D11_CHILD;\n",
    "iid == __uuidof(ID3D11CommandList)",
)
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
replace_once(
    "gfx/d3d11/d3d11_glue.cpp",
    "    3, 14, 11, 19, 18, 14, 43, 223, 7, 11, 10, 8, 7, 7, 9, 9\n",
    "    3, 14, 11, 19, 18, 14, 43, 223, 8, 11, 10, 8, 7, 7, 9, 9\n",
    "3, 14, 11, 19, 18, 14, 43, 223, 8, 11, 10, 8, 7, 7, 9, 9",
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
frame_trace_helpers = r'''std::atomic<uint32_t> g_frame_trace_phase{0};
std::atomic<uint32_t> g_frame_trace_calls{0};

bool guest_range_valid(uint32_t address, uint32_t size);

const char *frame_trace_method_name(uint32_t method) {
    switch (method) {
    case 7: return "VSSetConstantBuffers";
    case 8: return "PSSetShaderResources";
    case 9: return "PSSetShader";
    case 10: return "PSSetSamplers";
    case 11: return "VSSetShader";
    case 12: return "DrawIndexed";
    case 13: return "Draw";
    case 14: return "Map";
    case 15: return "Unmap";
    case 16: return "PSSetConstantBuffers";
    case 17: return "IASetInputLayout";
    case 18: return "IASetVertexBuffers";
    case 19: return "IASetIndexBuffer";
    case 20: return "DrawIndexedInstanced";
    case 21: return "DrawInstanced";
    case 22: return "GSSetConstantBuffers";
    case 23: return "GSSetShader";
    case 24: return "IASetPrimitiveTopology";
    case 25: return "VSSetShaderResources";
    case 26: return "VSSetSamplers";
    case 27: return "Begin";
    case 28: return "End";
    case 29: return "GetData";
    case 30: return "SetPredication";
    case 31: return "GSSetShaderResources";
    case 32: return "GSSetSamplers";
    case 33: return "OMSetRenderTargets";
    case 34: return "OMSetRenderTargetsAndUAVs";
    case 35: return "OMSetBlendState";
    case 36: return "OMSetDepthStencilState";
    case 37: return "SOSetTargets";
    case 38: return "DrawAuto";
    case 39: return "DrawIndexedInstancedIndirect";
    case 40: return "DrawInstancedIndirect";
    case 41: return "Dispatch";
    case 42: return "DispatchIndirect";
    case 43: return "RSSetState";
    case 44: return "RSSetViewports";
    case 45: return "RSSetScissorRects";
    case 46: return "CopySubresourceRegion";
    case 47: return "CopyResource";
    case 48: return "UpdateSubresource";
    case 49: return "CopyStructureCount";
    case 50: return "ClearRenderTargetView";
    case 51: return "ClearUnorderedAccessViewUint";
    case 52: return "ClearUnorderedAccessViewFloat";
    case 53: return "ClearDepthStencilView";
    case 54: return "GenerateMips";
    case 55: return "SetResourceMinLOD";
    case 56: return "GetResourceMinLOD";
    case 57: return "ResolveSubresource";
    case 58: return "ExecuteCommandList";
    case 59: return "HSSetShaderResources";
    case 60: return "HSSetShader";
    case 61: return "HSSetSamplers";
    case 62: return "HSSetConstantBuffers";
    case 63: return "DSSetShaderResources";
    case 64: return "DSSetShader";
    case 65: return "DSSetSamplers";
    case 66: return "DSSetConstantBuffers";
    case 67: return "CSSetShaderResources";
    case 68: return "CSSetUnorderedAccessViews";
    case 69: return "CSSetShader";
    case 70: return "CSSetSamplers";
    case 71: return "CSSetConstantBuffers";
    case 110: return "ClearState";
    case 114: return "FinishCommandList";
    default: return "other";
    }
}

uint32_t frame_trace_argument_count(uint32_t method) {
    switch (method) {
    case 7: case 8: case 9: case 10: case 11: case 12: case 16: case 19: case 22:
    case 23: case 25: case 26: case 31: case 32: case 33: case 41: case 49:
    case 59: case 60: case 61: case 62: case 63: case 64: case 65: case 66:
    case 67: case 69: case 70: case 71:
        return 4;
    case 13: case 15: case 24: case 28: case 30: case 36: case 39: case 40:
    case 42: case 45: case 47: case 50: case 55: case 56: case 58: case 114:
        return 3;
    case 14: return 6;
    case 17: case 38: case 43: case 54: return 2;
    case 18: case 20: return 6;
    case 21: case 35: case 37: case 53: return 5;
    case 27: return 2;
    case 29: return 5;
    case 34: return 8;
    case 68: return 5;
    case 44: return 3;
    case 46: return 9;
    case 48: return 7;
    case 51: case 52: return 3;
    case 57: return 6;
    case 110: return 1;
    default: return UINT32_MAX;
    }
}

void trace_context_frame_call(uint32_t method, uint32_t context,
                              const uint32_t *args) {
    if (g_frame_trace_phase.load(std::memory_order_relaxed) != 2 || !args)
        return;
    uint32_t sequence = g_frame_trace_calls.fetch_add(1, std::memory_order_relaxed) + 1;
    if (sequence > 4096) {
        if (sequence == 4097)
            TM_WARN("D3D11 frame trace reached 4096 calls; remaining calls omitted");
        return;
    }

    uint32_t total_args = frame_trace_argument_count(method);
    bool argument_count_known = total_args != UINT32_MAX;
    if (!argument_count_known)
        total_args = 1;
    uint32_t a[8]{};
    for (uint32_t i = 1; i < total_args && i <= 8; ++i)
        a[i - 1] = args[i];
    uint32_t slot_start = 0, bound_count = 0, array_address = 0;
    uint32_t stride_address = 0, offset_address = 0;
    switch (method) {
    case 7: case 8: case 10: case 16: case 22: case 25: case 26: case 31: case 32:
    case 59: case 61: case 62: case 63: case 65: case 66: case 67: case 68:
    case 70: case 71:
        slot_start = args[1];
        bound_count = args[2];
        array_address = args[3];
        break;
    case 18:
        slot_start = args[1];
        bound_count = args[2];
        array_address = args[3];
        stride_address = args[4];
        offset_address = args[5];
        break;
    case 33: case 34:
        bound_count = args[1];
        array_address = args[2];
        break;
    case 37:
        slot_start = args[1];
        bound_count = args[2];
        array_address = args[3];
        offset_address = args[4];
        break;
    default:
        break;
    }
    uint32_t slots[4]{}, objects[4]{}, strides[4]{}, offsets[4]{};
    uint32_t bound_items = std::min(bound_count, 4u);
    if (array_address && guest_range_valid(array_address, bound_items * 4u)) {
        for (uint32_t i = 0; i < bound_items; ++i) {
            slots[i] = slot_start + i;
            objects[i] = rd32(array_address + i * 4u);
            if (stride_address && guest_range_valid(stride_address, bound_items * 4u))
                strides[i] = rd32(stride_address + i * 4u);
            if (offset_address && guest_range_valid(offset_address, bound_items * 4u))
                offsets[i] = rd32(offset_address + i * 4u);
        }
    }
    recomp_cpu_t *cpu = RECOMP_CPU_GLOBAL;
    TM_INFO("D3D11 frame trace #%u caller=%08X context=%08X method=%u/%s argc_known=%u argc=%u args=%08X,%08X,%08X,%08X,%08X,%08X,%08X,%08X bound=%u slots=%u:%08X/%u/%u,%u:%08X/%u/%u,%u:%08X/%u/%u,%u:%08X/%u/%u",
            sequence, cpu ? cpu->c_guest_pc : 0, context, method, frame_trace_method_name(method),
            argument_count_known ? 1u : 0u, total_args - 1,
            a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7],
            bound_count, slots[0], objects[0], strides[0], offsets[0],
            slots[1], objects[1], strides[1], offsets[1],
            slots[2], objects[2], strides[2], offsets[2],
            slots[3], objects[3], strides[3], offsets[3]);
}

'''
replace_once(
    bridge,
    "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    d3d11_helpers
    + "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    "HRESULT mapped_resource_size",
)
replace_once(
    bridge,
    "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    frame_trace_helpers
    + "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    "g_frame_trace_phase{0}",
)
replace_once(
    bridge,
    "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n",
    "uint32_t invoke(uint32_t kind, uint32_t method, GuestObject &object, const uint32_t *args, uint32_t *argument_count) {\n"
    "    if (kind == AC_D3D11_CONTEXT && method >= 7)\n"
    "        trace_context_frame_call(method, object.guest, args);\n",
    "trace_context_frame_call(method, object.guest, args);",
)
replace_once(
    bridge,
    "            HRESULT hr = device->CreateInputLayout(\n"
    "                count ? elements.data() : nullptr, count, G2H(args[3]), args[4],\n"
    "                output ? &created : nullptr);\n"
    "            return wrap_created_object(hr, created, output, AC_D3D11_INPUT_LAYOUT);\n",
    "            HRESULT hr = device->CreateInputLayout(\n"
    "                count ? elements.data() : nullptr, count, G2H(args[3]), args[4],\n"
    "                output ? &created : nullptr);\n"
    "            HRESULT wrapped_hr = wrap_created_object(hr, created, output, AC_D3D11_INPUT_LAYOUT);\n"
    "            static std::atomic<uint32_t> input_layout_count{0};\n"
    "            uint32_t trace_count = input_layout_count.fetch_add(1, std::memory_order_relaxed) + 1;\n"
    "            if (trace_count <= 8 || FAILED(wrapped_hr)) {\n"
    "                TM_INFO(\"D3D11 CreateInputLayout #%u: caller=%08X guest=%08X elements=%u bytecode=%u hr=%08X\",\n"
    "                        trace_count, RECOMP_CPU_GLOBAL ? RECOMP_CPU_GLOBAL->c_guest_pc : 0,\n"
    "                        output ? rd32(output) : 0, count, args[4],\n"
    "                        static_cast<uint32_t>(wrapped_hr));\n"
    "                for (uint32_t i = 0; i < count && i < 16; ++i) {\n"
    "                    TM_INFO(\"D3D11 input-layout element #%u: semantic=%08X index=%u format=%u slot=%u offset=%u class=%u step=%u\",\n"
    "                            i, rd32(args[1] + i * 28u), elements[i].SemanticIndex,\n"
    "                            static_cast<uint32_t>(elements[i].Format), elements[i].InputSlot,\n"
    "                            elements[i].AlignedByteOffset,\n"
    "                            static_cast<uint32_t>(elements[i].InputSlotClass),\n"
    "                            elements[i].InstanceDataStepRate);\n"
    "                }\n"
    "            }\n"
    "            return wrapped_hr;\n",
    "D3D11 CreateInputLayout #",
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
bc_create_old = (
    "    ID3D11Texture2D *created = nullptr;\n"
    "    HRESULT hr = device->CreateTexture2D(&desc, initial_data,\n"
    "        output ? &created : nullptr);\n"
    "    if (SUCCEEDED(hr) || !output)\n"
    "        return wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);\n"
    "\n"
    "    DXGI_FORMAT fallback_format;\n"
    "    unsigned mode = 0;\n"
    "    uint32_t block_bytes = 0;\n"
    "    if (!bc_rgba_format(desc.Format, &fallback_format, &mode, &block_bytes))\n"
    "        return hr;\n"
)
bc_create_new = (
    "    DXGI_FORMAT fallback_format;\n"
    "    unsigned mode = 0;\n"
    "    uint32_t block_bytes = 0;\n"
    "    if (!bc_rgba_format(desc.Format, &fallback_format, &mode, &block_bytes)) {\n"
    "        ID3D11Texture2D *created = nullptr;\n"
    "        HRESULT hr = device->CreateTexture2D(&desc, initial_data,\n"
    "            output ? &created : nullptr);\n"
    "        return wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);\n"
    "    }\n"
    "\n"
    "    ID3D11Texture2D *created = nullptr;\n"
    "    if (!output) {\n"
    "        HRESULT hr = device->CreateTexture2D(&desc, initial_data, nullptr);\n"
    "        return wrap_created_object(hr, static_cast<ID3D11Resource*>(nullptr), output, AC_D3D11_RESOURCE);\n"
    "    }\n"
    "\n"
    "    UINT format_support = 0;\n"
    "    HRESULT support_hr = device->CheckFormatSupport(desc.Format, &format_support);\n"
    "    const bool native_supported = SUCCEEDED(support_hr)\n"
    "        && (format_support & D3D11_FORMAT_SUPPORT_TEXTURE2D);\n"
    "    HRESULT hr = E_FAIL;\n"
    "    if (native_supported) {\n"
    "        hr = device->CreateTexture2D(&desc, initial_data, &created);\n"
    "        if (SUCCEEDED(hr))\n"
    "            return wrap_created_object(hr, created, output, AC_D3D11_RESOURCE);\n"
    "        if (created) {\n"
    "            created->Release();\n"
    "            created = nullptr;\n"
    "        }\n"
    "    }\n"
)
replace_once(
    bridge,
    bc_create_old,
    bc_create_new,
    "D3D11 BC texture fallback succeeded",
)
replace_once(
    bridge,
    "        it->second.has_original_texture2d_desc = true;\n"
    "    }\n"
    "    return wrap_hr;\n",
    "        it->second.has_original_texture2d_desc = true;\n"
    "    }\n"
    "    if (SUCCEEDED(wrap_hr)) {\n"
    "        TM_INFO(\"D3D11 BC texture fallback succeeded: format=%u size=%ux%u mips=%u array=%u reason=%s\",\n"
    "            static_cast<unsigned>(desc.Format), desc.Width, desc.Height,\n"
    "            original_desc.MipLevels, desc.ArraySize,\n"
    "            native_supported ? \"native creation failed\" : \"native format unsupported\");\n"
    "    }\n"
    "    return wrap_hr;\n",
    "D3D11 BC texture fallback succeeded:",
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

replace_once(
    bridge,
    "        if (method == 30) {\n"
    "            *argument_count = 4;\n"
    "            if (!args[3] || !guest_range_valid(args[3], sizeof(uint32_t)))\n"
    "                return E_POINTER;\n"
    "            wr32(args[3], 0);\n"
    "            UINT quality_levels = 0;\n"
    "            HRESULT hr = device->CheckMultisampleQualityLevels(\n"
    "                static_cast<DXGI_FORMAT>(args[1]), args[2], &quality_levels);\n"
    "            if (SUCCEEDED(hr)) wr32(args[3], quality_levels);\n"
    "            return hr;\n"
    "        }\n"
    "        if (method >= 7 && method <= 10) {\n",
    "        if (method == 27) {\n"
    "            *argument_count = 3;\n"
    "            uint32_t output = args[2];\n"
    "            if (!output || !guest_range_valid(output, sizeof(uint32_t)))\n"
    "                return E_POINTER;\n"
    "            wr32(output, 0);\n"
    "            ID3D11DeviceContext *context = nullptr;\n"
    "            HRESULT hr = device->CreateDeferredContext(args[1], &context);\n"
    "            if (FAILED(hr)) {\n"
    "                if (context) context->Release();\n"
    "                TM_WARN(\"D3D11 CreateDeferredContext failed: flags=%u hr=%08X\",\n"
    "                    args[1], static_cast<unsigned>(hr));\n"
    "                return hr;\n"
    "            }\n"
    "            if (!context) {\n"
    "                TM_ERR(\"D3D11 CreateDeferredContext succeeded without a context\");\n"
    "                return E_FAIL;\n"
    "            }\n"
    "            uint32_t guest = wrap_native(context, AC_D3D11_CONTEXT);\n"
    "            if (!guest) {\n"
    "                TM_ERR(\"D3D11 CreateDeferredContext could not wrap the context\");\n"
    "                return E_OUTOFMEMORY;\n"
    "            }\n"
    "            wr32(output, guest);\n"
    "            TM_INFO(\"D3D11 CreateDeferredContext flags=%u guest=%08X\",\n"
    "                args[1], guest);\n"
    "            return hr;\n"
    "        }\n"
    "        if (method == 30) {\n"
    "            *argument_count = 4;\n"
    "            if (!args[3] || !guest_range_valid(args[3], sizeof(uint32_t)))\n"
    "                return E_POINTER;\n"
    "            wr32(args[3], 0);\n"
    "            UINT quality_levels = 0;\n"
    "            HRESULT hr = device->CheckMultisampleQualityLevels(\n"
    "                static_cast<DXGI_FORMAT>(args[1]), args[2], &quality_levels);\n"
    "            if (SUCCEEDED(hr)) wr32(args[3], quality_levels);\n"
    "            return hr;\n"
    "        }\n"
    "        if (method >= 7 && method <= 10) {\n",
    "device->CreateDeferredContext(args[1], &context)",
)

interface_array_helpers = r'''template <typename T>
HRESULT unwrap_guest_interfaces(uint32_t address, uint32_t count,
                                std::vector<T *> *interfaces) {
    if (!interfaces) return E_POINTER;
    interfaces->clear();
    if (count > 128 || (count && (!address
            || !guest_range_valid(address, count * sizeof(uint32_t)))))
        return E_INVALIDARG;
    try {
        interfaces->reserve(count);
    } catch (const std::bad_alloc &) {
        return E_OUTOFMEMORY;
    }
    for (uint32_t i = 0; i < count; i++) {
        uint32_t guest = rd32(address + i * sizeof(uint32_t));
        T *native = nullptr;
        HRESULT hr = guest ? unwrap_interface(guest, &native) : S_OK;
        if (FAILED(hr)) {
            for (T *interface_ptr : *interfaces)
                if (interface_ptr) interface_ptr->Release();
            interfaces->clear();
            return hr;
        }
        interfaces->push_back(native);
    }
    return S_OK;
}

template <typename T>
void release_guest_interfaces(std::vector<T *> *interfaces) {
    if (!interfaces) return;
    for (T *interface_ptr : *interfaces)
        if (interface_ptr) interface_ptr->Release();
    interfaces->clear();
}
'''
replace_once(
    bridge,
    "template <typename T>\n"
    "HRESULT unwrap_interface(uint32_t guest, T **native) {\n"
    "    if (!guest) return E_INVALIDARG;\n"
    "    auto it = g_objects.find(guest);\n"
    "    if (it == g_objects.end()) return E_INVALIDARG;\n"
    "    IUnknown *unknown = as_unknown(it->second.native, it->second.kind);\n"
    "    if (!unknown) return E_INVALIDARG;\n"
    "    return unknown->QueryInterface(__uuidof(T),\n"
    "                                   reinterpret_cast<void **>(native));\n"
    "}\n\n"
    "IUnknown *as_unknown(void *native, uint32_t kind) {\n",
    "template <typename T>\n"
    "HRESULT unwrap_interface(uint32_t guest, T **native) {\n"
    "    if (!guest) return E_INVALIDARG;\n"
    "    auto it = g_objects.find(guest);\n"
    "    if (it == g_objects.end()) return E_INVALIDARG;\n"
    "    IUnknown *unknown = as_unknown(it->second.native, it->second.kind);\n"
    "    if (!unknown) return E_INVALIDARG;\n"
    "    return unknown->QueryInterface(__uuidof(T),\n"
    "                                   reinterpret_cast<void **>(native));\n"
    "}\n\n"
    + interface_array_helpers
    + "\nIUnknown *as_unknown(void *native, uint32_t kind) {\n",
    "unwrap_guest_interfaces",
)

context_methods = r'''    case AC_D3D11_CONTEXT:
        if (method == 27 || method == 28) {
            *argument_count = 2;
            ID3D11Asynchronous *asynchronous = nullptr;
            HRESULT hr = unwrap_interface(args[1], &asynchronous);
            if (FAILED(hr)) return hr;
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            if (method == 27) context->Begin(asynchronous);
            else context->End(asynchronous);
            asynchronous->Release();
            return 0;
        }
        if (method == 29) {
            *argument_count = 5;
            if (args[2] && !guest_range_valid(args[2], args[3]))
                return E_POINTER;
            ID3D11Asynchronous *asynchronous = nullptr;
            HRESULT hr = unwrap_interface(args[1], &asynchronous);
            if (FAILED(hr)) return hr;
            hr = static_cast<ID3D11DeviceContext *>(object.native)->GetData(
                asynchronous, args[2] ? G2H(args[2]) : nullptr, args[3], args[4]);
            asynchronous->Release();
            return hr;
        }
        if (method == 12) {
            *argument_count = 4;
            static bool logged_first_draw_indexed = false;
            if (!logged_first_draw_indexed) {
                TM_INFO("D3D11 first DrawIndexed: context=%08X indices=%u start=%u",
                        object.guest, args[1], args[2]);
                logged_first_draw_indexed = true;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->DrawIndexed(
                args[1], args[2], static_cast<INT>(static_cast<int32_t>(args[3])));
            return 0;
        }
        if (method == 13) {
            *argument_count = 3;
            static bool logged_first_draw = false;
            if (!logged_first_draw) {
                TM_INFO("D3D11 first Draw: context=%08X vertices=%u start=%u",
                        object.guest, args[1], args[2]);
                logged_first_draw = true;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->Draw(args[1], args[2]);
            return 0;
        }
        if (method == 7 || method == 16) {
            *argument_count = 4;
            if (args[2] > 14 || args[1] > 14 - args[2]) return E_INVALIDARG;
            std::vector<ID3D11Buffer *> buffers;
            HRESULT hr = unwrap_guest_interfaces(args[3], args[2], &buffers);
            if (FAILED(hr)) return hr;
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            if (method == 7)
                context->VSSetConstantBuffers(args[1], args[2],
                    buffers.empty() ? nullptr : buffers.data());
            else
                context->PSSetConstantBuffers(args[1], args[2],
                    buffers.empty() ? nullptr : buffers.data());
            release_guest_interfaces(&buffers);
            return 0;
        }
        if (method == 8 || method == 25) {
            *argument_count = 4;
            if (args[2] > 128 || args[1] > 128 - args[2]) return E_INVALIDARG;
            std::vector<ID3D11ShaderResourceView *> views;
            HRESULT hr = unwrap_guest_interfaces(args[3], args[2], &views);
            if (FAILED(hr)) return hr;
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            if (method == 8)
                context->PSSetShaderResources(args[1], args[2],
                    views.empty() ? nullptr : views.data());
            else
                context->VSSetShaderResources(args[1], args[2],
                    views.empty() ? nullptr : views.data());
            release_guest_interfaces(&views);
            return 0;
        }
        if (method == 10 || method == 26) {
            *argument_count = 4;
            if (args[2] > 16 || args[1] > 16 - args[2]) return E_INVALIDARG;
            std::vector<ID3D11SamplerState *> samplers;
            HRESULT hr = unwrap_guest_interfaces(args[3], args[2], &samplers);
            if (FAILED(hr)) return hr;
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            if (method == 10)
                context->PSSetSamplers(args[1], args[2],
                    samplers.empty() ? nullptr : samplers.data());
            else
                context->VSSetSamplers(args[1], args[2],
                    samplers.empty() ? nullptr : samplers.data());
            release_guest_interfaces(&samplers);
            return 0;
        }
        if (method == 9 || method == 11 || method == 23
                || method == 60 || method == 64 || method == 69) {
            *argument_count = 4;
            if (args[3]) {
                TM_WARN("D3D11 shader class instances unsupported: slot=%u count=%u",
                        method, args[3]);
                return E_NOTIMPL;
            }
            auto *context = static_cast<ID3D11DeviceContext *>(object.native);
            if (method == 9) {
                ID3D11PixelShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->PSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            } else if (method == 11) {
                ID3D11VertexShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->VSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            } else if (method == 23) {
                ID3D11GeometryShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->GSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            } else if (method == 60) {
                ID3D11HullShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->HSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            } else if (method == 64) {
                ID3D11DomainShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->DSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            } else {
                ID3D11ComputeShader *shader = nullptr;
                HRESULT hr = args[1] ? unwrap_interface(args[1], &shader) : S_OK;
                if (FAILED(hr)) return hr;
                context->CSSetShader(shader, nullptr, 0);
                if (shader) shader->Release();
            }
            return 0;
        }
        if (method == 17) {
            *argument_count = 2;
            ID3D11InputLayout *layout = nullptr;
            HRESULT hr = args[1] ? unwrap_interface(args[1], &layout) : S_OK;
            if (FAILED(hr)) return hr;
            static_cast<ID3D11DeviceContext *>(object.native)->IASetInputLayout(layout);
            if (layout) layout->Release();
            return 0;
        }
        if (method == 18) {
            *argument_count = 6;
            UINT count = args[2];
            if (count > 32 || args[1] > 32 - count || (count && (!args[4] || !args[5]
                    || !guest_range_valid(args[4], count * sizeof(uint32_t))
                    || !guest_range_valid(args[5], count * sizeof(uint32_t)))))
                return E_INVALIDARG;
            std::vector<ID3D11Buffer *> buffers;
            HRESULT hr = unwrap_guest_interfaces(args[3], count, &buffers);
            if (FAILED(hr)) return hr;
            UINT strides[32]{};
            UINT offsets[32]{};
            for (UINT i = 0; i < count; i++) {
                strides[i] = rd32(args[4] + i * sizeof(uint32_t));
                offsets[i] = rd32(args[5] + i * sizeof(uint32_t));
            }
            static_cast<ID3D11DeviceContext *>(object.native)->IASetVertexBuffers(
                args[1], count, buffers.empty() ? nullptr : buffers.data(),
                count ? strides : nullptr, count ? offsets : nullptr);
            release_guest_interfaces(&buffers);
            return 0;
        }
        if (method == 19) {
            *argument_count = 4;
            ID3D11Buffer *buffer = nullptr;
            HRESULT hr = args[1] ? unwrap_interface(args[1], &buffer) : S_OK;
            if (FAILED(hr)) return hr;
            static_cast<ID3D11DeviceContext *>(object.native)->IASetIndexBuffer(
                buffer, static_cast<DXGI_FORMAT>(args[2]), args[3]);
            if (buffer) buffer->Release();
            return 0;
        }
        if (method == 24) {
            *argument_count = 2;
            static_cast<ID3D11DeviceContext *>(object.native)->IASetPrimitiveTopology(
                static_cast<D3D11_PRIMITIVE_TOPOLOGY>(args[1]));
            return 0;
        }
        if (method == 33) {
            *argument_count = 4;
            UINT count = args[1];
            if (count > 8) return E_INVALIDARG;
            std::vector<ID3D11RenderTargetView *> rtvs;
            HRESULT hr = unwrap_guest_interfaces(args[2], count, &rtvs);
            if (FAILED(hr)) return hr;
            ID3D11DepthStencilView *dsv = nullptr;
            hr = args[3] ? unwrap_interface(args[3], &dsv) : S_OK;
            if (FAILED(hr)) {
                release_guest_interfaces(&rtvs);
                return hr;
            }
            static bool logged_first_targets = false;
            if (!logged_first_targets) {
                TM_INFO("D3D11 first OMSetRenderTargets: context=%08X count=%u dsv=%08X",
                        object.guest, count, args[3]);
                logged_first_targets = true;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->OMSetRenderTargets(
                count, rtvs.empty() ? nullptr : rtvs.data(), dsv);
            release_guest_interfaces(&rtvs);
            if (dsv) dsv->Release();
            return 0;
        }
        if (method == 35) {
            *argument_count = 4;
            ID3D11BlendState *state = nullptr;
            HRESULT hr = args[1] ? unwrap_interface(args[1], &state) : S_OK;
            if (FAILED(hr)) return hr;
            FLOAT factors[4]{};
            const FLOAT *factor_ptr = nullptr;
            if (args[2]) {
                if (!guest_range_valid(args[2], sizeof(factors))) {
                    if (state) state->Release();
                    return E_POINTER;
                }
                std::memcpy(factors, G2H(args[2]), sizeof(factors));
                factor_ptr = factors;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->OMSetBlendState(
                state, factor_ptr, args[3]);
            if (state) state->Release();
            return 0;
        }
        if (method == 36) {
            *argument_count = 3;
            ID3D11DepthStencilState *state = nullptr;
            HRESULT hr = args[1] ? unwrap_interface(args[1], &state) : S_OK;
            if (FAILED(hr)) return hr;
            static_cast<ID3D11DeviceContext *>(object.native)->OMSetDepthStencilState(
                state, args[2]);
            if (state) state->Release();
            return 0;
        }
        if (method == 43) {
            *argument_count = 2;
            ID3D11RasterizerState *state = nullptr;
            HRESULT hr = args[1] ? unwrap_interface(args[1], &state) : S_OK;
            if (FAILED(hr)) return hr;
            static_cast<ID3D11DeviceContext *>(object.native)->RSSetState(state);
            if (state) state->Release();
            return 0;
        }
        if (method == 44) {
            *argument_count = 3;
            UINT count = args[1];
            if (count > 16 || (count && (!args[2]
                    || !guest_range_valid(args[2], count * 24))))
                return E_INVALIDARG;
            D3D11_VIEWPORT viewports[16]{};
            if (count)
                std::memcpy(viewports, G2H(args[2]), count * sizeof(D3D11_VIEWPORT));
            static_cast<ID3D11DeviceContext *>(object.native)->RSSetViewports(
                count, count ? viewports : nullptr);
            return 0;
        }
        if (method == 45) {
            *argument_count = 3;
            UINT count = args[1];
            if (count > 16 || (count && (!args[2]
                    || !guest_range_valid(args[2], count * 16))))
                return E_INVALIDARG;
            D3D11_RECT rects[16]{};
            if (count)
                std::memcpy(rects, G2H(args[2]), count * sizeof(D3D11_RECT));
            static_cast<ID3D11DeviceContext *>(object.native)->RSSetScissorRects(
                count, count ? rects : nullptr);
            return 0;
        }
        if (method == 46) {
            *argument_count = 9;
            if (!args[1] || !args[6]) return E_INVALIDARG;
            ID3D11Resource *dst = nullptr;
            HRESULT hr = unwrap_interface(args[1], &dst);
            if (FAILED(hr)) return hr;
            ID3D11Resource *src = nullptr;
            hr = unwrap_interface(args[6], &src);
            if (FAILED(hr)) {
                dst->Release();
                return hr;
            }
            D3D11_BOX box{};
            const D3D11_BOX *box_ptr = nullptr;
            if (args[8]) {
                if (!guest_range_valid(args[8], sizeof(box))) {
                    dst->Release();
                    src->Release();
                    return E_POINTER;
                }
                std::memcpy(&box, G2H(args[8]), sizeof(box));
                box_ptr = &box;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->CopySubresourceRegion(
                dst, args[2], args[3], args[4], args[5], src, args[7], box_ptr);
            dst->Release();
            src->Release();
            return 0;
        }
        if (method == 47) {
            *argument_count = 3;
            if (!args[1] || !args[2]) return E_INVALIDARG;
            ID3D11Resource *dst = nullptr;
            HRESULT hr = unwrap_interface(args[1], &dst);
            if (FAILED(hr)) return hr;
            ID3D11Resource *src = nullptr;
            hr = unwrap_interface(args[2], &src);
            if (FAILED(hr)) {
                dst->Release();
                return hr;
            }
            static bool logged_first_copy_resource = false;
            if (!logged_first_copy_resource) {
                TM_INFO("D3D11 first CopyResource: context=%08X dst=%08X src=%08X",
                        object.guest, args[1], args[2]);
                logged_first_copy_resource = true;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->CopyResource(dst, src);
            dst->Release();
            src->Release();
            return 0;
        }
        if (method == 50) {
            *argument_count = 3;
            if (!args[1] || !args[2]
                    || !guest_range_valid(args[2], sizeof(FLOAT) * 4))
                return E_POINTER;
            ID3D11RenderTargetView *view = nullptr;
            HRESULT hr = unwrap_interface(args[1], &view);
            if (FAILED(hr)) return hr;
            FLOAT color[4];
            std::memcpy(color, G2H(args[2]), sizeof(color));
            static_cast<ID3D11DeviceContext *>(object.native)->ClearRenderTargetView(
                view, color);
            view->Release();
            return 0;
        }
        if (method == 53) {
            *argument_count = 5;
            ID3D11DepthStencilView *view = nullptr;
            HRESULT hr = unwrap_interface(args[1], &view);
            if (FAILED(hr)) return hr;
            FLOAT depth;
            std::memcpy(&depth, &args[3], sizeof(depth));
            static_cast<ID3D11DeviceContext *>(object.native)->ClearDepthStencilView(
                view, args[2], depth, static_cast<UINT8>(args[4]));
            view->Release();
            return 0;
        }
        if (method == 58) {
            *argument_count = 3;
            if (!args[1]) {
                TM_WARN("D3D11 ExecuteCommandList received a null command list");
                return E_INVALIDARG;
            }
            ID3D11CommandList *command_list = nullptr;
            HRESULT hr = unwrap_interface(args[1], &command_list);
            if (FAILED(hr)) {
                TM_WARN("D3D11 ExecuteCommandList cannot unwrap list=%08X hr=%08X",
                        args[1], static_cast<uint32_t>(hr));
                return hr;
            }
            static bool logged_first_execute_command_list = false;
            if (!logged_first_execute_command_list) {
                TM_INFO("D3D11 first ExecuteCommandList: context=%08X list=%08X restore=%u",
                        object.guest, args[1], args[2]);
                logged_first_execute_command_list = true;
            }
            static_cast<ID3D11DeviceContext *>(object.native)->ExecuteCommandList(
                command_list, args[2]);
            command_list->Release();
            return 0;
        }
        if (method == 114) {
            *argument_count = 3;
            if (!args[2] || !guest_range_valid(args[2], sizeof(uint32_t)))
                return E_POINTER;
            wr32(args[2], 0);

            ID3D11CommandList *command_list = nullptr;
            HRESULT hr = static_cast<ID3D11DeviceContext *>(object.native)
                ->FinishCommandList(args[1], &command_list);
            if (FAILED(hr)) {
                if (command_list) command_list->Release();
                TM_WARN("D3D11 FinishCommandList failed: context=%08X restore=%u hr=%08X",
                        object.guest, args[1], static_cast<uint32_t>(hr));
                return hr;
            }
            if (!command_list) {
                TM_ERR("D3D11 FinishCommandList succeeded without a command list");
                return E_FAIL;
            }

            uint32_t guest_command_list = wrap_native(command_list, AC_D3D11_CHILD);
            if (!guest_command_list) {
                TM_ERR("D3D11 FinishCommandList could not wrap the command list");
                return E_OUTOFMEMORY;
            }
            wr32(args[2], guest_command_list);
            static bool logged_first_finish_command_list = false;
            if (!logged_first_finish_command_list) {
                TM_INFO("D3D11 first FinishCommandList: context=%08X list=%08X restore=%u",
                        object.guest, guest_command_list, args[1]);
                logged_first_finish_command_list = true;
            }
            return hr;
        }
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
context_extra_methods = context_methods[
    len("    case AC_D3D11_CONTEXT:\n"):context_methods.index("        if (method == 14) {")
]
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
replace_once(
    bridge,
    "    case AC_D3D11_CONTEXT:\n"
    "        if (method == 14) {\n",
    "    case AC_D3D11_CONTEXT:\n" + context_extra_methods
    + "        if (method == 14) {\n",
    "static_cast<ID3D11DeviceContext *>(object.native)->Draw(args[1], args[2]);",
)

command_list_context_methods = context_methods[
    context_methods.index("        if (method == 58) {"):
    context_methods.index("        if (method == 14) {")
]
replace_once(
    bridge,
    "            view->Release();\n"
    "            return 0;\n"
    "        }\n"
    "        if (method == 14) {\n",
    "            view->Release();\n"
    "            return 0;\n"
    "        }\n"
    + command_list_context_methods
    + "        if (method == 14) {\n",
    "D3D11 first FinishCommandList:",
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
    "        if (kind == AC_D3D11_CHILD && method == 7) {\n"
    "            *argument_count = 1;\n"
    "            ID3D11CommandList *command_list = nullptr;\n"
    "            HRESULT hr = unwrap_interface(args[0], &command_list);\n"
    "            if (FAILED(hr)) return hr;\n"
    "            UINT flags = command_list->GetContextFlags();\n"
    "            command_list->Release();\n"
    "            return flags;\n"
    "        }\n"
    + resource_methods
    + "        ID3D11DeviceChild *child = nullptr;\n"
    "        if (method >= 3 && method <= 6) {\n",
    "kind == AC_D3D11_RESOURCE && method >= 7",
)

replace_once(
    bridge,
    "        ID3D11DeviceChild *child = nullptr;\n",
    "        if (kind == AC_D3D11_CHILD && method == 7) {\n"
    "            *argument_count = 1;\n"
    "            ID3D11CommandList *command_list = nullptr;\n"
    "            HRESULT hr = unwrap_interface(args[0], &command_list);\n"
    "            if (FAILED(hr)) return hr;\n"
    "            UINT flags = command_list->GetContextFlags();\n"
    "            command_list->Release();\n"
    "            return flags;\n"
    "        }\n"
    "        ID3D11DeviceChild *child = nullptr;\n",
    "kind == AC_D3D11_CHILD && method == 7",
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
touchpad = "android/app/src/main/java/ch/plum/ac2recomp/TouchPad.java"
d3d9_glue = "gfx/d3d9/d3d9_glue.cpp"
presenter = "third_party/dxvk-native/src/vulkan/vulkan_presenter.cpp"
swapchain = "third_party/dxvk-native/src/d3d11/d3d11_swapchain.cpp"
swapchain_header = "third_party/dxvk-native/src/d3d11/d3d11_swapchain.h"
dxgi_factory = "third_party/dxvk-native/src/dxgi/dxgi_factory.cpp"
replace_once(
    touchpad,
    ' * Custom AC2 on-screen touch gamepad layout:\n'
    ' *   - Top-left: PAUSE (START), MAP (BACK), CAM (RS / Parkour Mode), CONFIRM (A)\n'
    ' *   - Mid-left: Crosshair target-lock button (LT) + floating/idle left analog stick\n'
    ' *   - Top-right: MEDS (D-Left), BLADE (D-Up), SWORD (D-Right), FISTS (D-Down)\n'
    ' *   - Upper-right: INV (RB), MOVIE (LS), CENTER (LB)\n'
    ' *   - Lower-right: PROFILE (RT high-profile toggle), HEAD (Y), PUNCH (X), GENTLE (B), FEET (A)\n'
    ' *   - Free right-screen drag turns the camera (right analog stick).\n',
    " * Translucent Xbox-style touch controls mapped to the game's XInput actions.\n",
    "Translucent Xbox-style touch controls",
)
replace_once(
    touchpad,
    '        final String label;\n'
    '        final int bit;\n'
    '        final Shape shape;\n'
    '        final boolean right;\n'
    '        final float fx, fy, fw, fh; // for CIRCLE/CROSSHAIR: fw=radius*2, fh=radius*2\n'
    '        float cx, cy, hw, hh;\n'
    '        int pointer = -1;\n'
    '\n'
    '        Btn(String label, int bit, Shape shape, boolean right, float fx, float fy, float fw, float fh) {\n'
    '            this.label = label;\n'
    '            this.bit = bit;\n',
    '        final String label, hint;\n'
    '        final int bit;\n'
    '        final Shape shape;\n'
    '        final boolean right;\n'
    '        final float fx, fy, fw, fh; // for CIRCLE/CROSSHAIR: fw=radius*2, fh=radius*2\n'
    '        float cx, cy, hw, hh;\n'
    '        int pointer = -1;\n'
    '\n'
    '        Btn(String label, int bit, Shape shape, boolean right, float fx, float fy, float fw, float fh) {\n'
    '            this(label, "", bit, shape, right, fx, fy, fw, fh);\n'
    '        }\n'
    '\n'
    '        Btn(String label, String hint, int bit, Shape shape, boolean right, float fx, float fy, float fw, float fh) {\n'
    '            this.label = label;\n'
    '            this.hint = hint;\n'
    '            this.bit = bit;\n',
    "final String label, hint;",
)
replace_once(
    touchpad,
    '    private final Btn[] btns = {\n'
    '            // Left cluster\n'
    '            new Btn("PAUSE",   START,  Shape.RECT,      false, 0.200f, 0.145f, 0.180f, 0.092f),\n'
    '            new Btn("MAP",     BACK,   Shape.RECT,      false, 0.405f, 0.145f, 0.180f, 0.092f),\n'
    '            new Btn("CAM",     RS,     Shape.CIRCLE,    false, 0.600f, 0.145f, 0.142f, 0.142f),\n'
    '            new Btn("CONFIRM", A,      Shape.RECT,      false, 0.200f, 0.280f, 0.180f, 0.092f),\n'
    '            new Btn("",        LT,     Shape.CROSSHAIR, false, 0.560f, 0.485f, 0.138f, 0.138f),\n'
    '\n'
    '            // Right top weapon bar (D-pad)\n'
    '            new Btn("MEDS",    DLEFT,  Shape.RECT,      true,  0.710f, 0.170f, 0.160f, 0.086f),\n'
    '            new Btn("BLADE",   DUP,    Shape.RECT,      true,  0.530f, 0.170f, 0.160f, 0.086f),\n'
    '            new Btn("SWORD",   DRIGHT, Shape.RECT,      true,  0.350f, 0.170f, 0.160f, 0.086f),\n'
    '            new Btn("FISTS",   DDOWN,  Shape.RECT,      true,  0.170f, 0.170f, 0.160f, 0.086f),\n'
    '\n'
    '            // Right utility row\n'
    '            new Btn("INV",     RB,     Shape.CIRCLE,    true,  0.590f, 0.305f, 0.138f, 0.138f),\n'
    '            new Btn("MOVIE",   LS,     Shape.PILL,      true,  0.385f, 0.292f, 0.182f, 0.090f),\n'
    '            new Btn("CENTER",  LB,     Shape.PILL,      true,  0.170f, 0.292f, 0.182f, 0.090f),\n'
    '\n'
    '            // Right action cluster (High Profile + Head/Punch/Gentle/Feet diamond)\n'
    '            new Btn("PROFILE", RT,     Shape.CIRCLE,    true,  0.505f, 0.510f, 0.140f, 0.140f),\n'
    '            new Btn("HEAD",    Y,      Shape.CIRCLE,    true,  0.245f, 0.505f, 0.154f, 0.154f),\n'
    '            new Btn("PUNCH",   X,      Shape.CIRCLE,    true,  0.375f, 0.640f, 0.154f, 0.154f),\n'
    '            new Btn("GENTLE",  B,      Shape.CIRCLE,    true,  0.115f, 0.640f, 0.154f, 0.154f),\n'
    '            new Btn("FEET",    A,      Shape.CIRCLE,    true,  0.245f, 0.780f, 0.154f, 0.154f),\n'
    '    };\n',
    '    private final Btn[] btns = {\n'
    '            new Btn("LT", "LOCK", LT, Shape.PILL, false, 0.18f, 0.13f, 0.30f, 0.085f),\n'
    '            new Btn("LB", "CENTER", LB, Shape.PILL, false, 0.48f, 0.13f, 0.26f, 0.085f),\n'
    '            new Btn("RB", "INVENTORY", RB, Shape.PILL, true, 0.48f, 0.13f, 0.26f, 0.085f),\n'
    '            new Btn("RT", "PROFILE", RT, Shape.PILL, true, 0.18f, 0.13f, 0.30f, 0.085f),\n'
    '            new Btn("VIEW", "MAP", BACK, Shape.PILL, false, 0.97f, 0.22f, 0.15f, 0.075f),\n'
    '            new Btn("MENU", "PAUSE", START, Shape.PILL, true, 0.97f, 0.22f, 0.15f, 0.075f),\n'
    '            new Btn("↑", "BLADE", DUP, Shape.PILL, false, 0.70f, 0.47f, 0.10f, 0.10f),\n'
    '            new Btn("↓", "FISTS", DDOWN, Shape.PILL, false, 0.70f, 0.67f, 0.10f, 0.10f),\n'
    '            new Btn("←", "MEDS", DLEFT, Shape.PILL, false, 0.56f, 0.57f, 0.10f, 0.10f),\n'
    '            new Btn("→", "SWORD", DRIGHT, Shape.PILL, false, 0.84f, 0.57f, 0.10f, 0.10f),\n'
    '            new Btn("Y", "HEAD", Y, Shape.CIRCLE, true, 0.28f, 0.40f, 0.12f, 0.12f),\n'
    '            new Btn("X", "PUNCH", X, Shape.CIRCLE, true, 0.12f, 0.56f, 0.12f, 0.12f),\n'
    '            new Btn("B", "GENTLE", B, Shape.CIRCLE, true, 0.44f, 0.56f, 0.12f, 0.12f),\n'
    '            new Btn("A", "FEET", A, Shape.CIRCLE, true, 0.28f, 0.72f, 0.12f, 0.12f),\n'
    '            new Btn("L3", "MOVIE", LS, Shape.PILL, false, 0.50f, 0.30f, 0.20f, 0.07f),\n'
    '            new Btn("R3", "CAMERA", RS, Shape.PILL, true, 0.50f, 0.30f, 0.20f, 0.07f),\n'
    '    };\n',
    'new Btn("LT", "LOCK"',
)
replace_once(
    touchpad,
    '    private float stickX0, stickY0, stickX, stickY, camX, camY;\n',
    '    private float stickX0, stickY0, stickX, stickY, camStartX, camStartY, camX, camY;\n',
    "camStartX, camStartY",
)
replace_once(
    touchpad,
    '                    camPointer = id; camX = x; camY = y; camDx = camDy = 0; camLast = e.getEventTime();\n',
    '                    camPointer = id; camStartX = camX = x; camStartY = camY = y; camDx = camDy = 0; camLast = e.getEventTime();\n',
    "camStartX = camX = x",
)
replace_once(
    touchpad,
    '    @Override protected void onDraw(Canvas c) {\n',
    '    private int faceColor(int bit) {\n'
    '        switch (bit) {\n'
    '            case A: return Color.rgb(80, 190, 110);\n'
    '            case B: return Color.rgb(220, 82, 82);\n'
    '            case X: return Color.rgb(80, 145, 225);\n'
    '            case Y: return Color.rgb(230, 195, 72);\n'
    '            default: return 0;\n'
    '        }\n'
    '    }\n'
    '\n'
    '    private void drawStick(Canvas c, float cx, float cy, float r, boolean active, float dx, float dy) {\n'
    '        float len = (float) Math.hypot(dx, dy);\n'
    '        if (len > r) { dx = dx / len * r; dy = dy / len * r; }\n'
    '        fill.setColor(Color.argb(100, 10, 12, 18));\n'
    '        c.drawCircle(cx, cy, r, fill);\n'
    '        ring.setColor(Color.argb(active ? 235 : 205, 220, 226, 236));\n'
    '        c.drawCircle(cx, cy, r, ring);\n'
    '        float knobR = r * 0.56f;\n'
    '        fill.setColor(Color.argb(active ? 185 : 145, 74, 82, 96));\n'
    '        c.drawCircle(cx + dx, cy + dy, knobR, fill);\n'
    '        ring.setColor(Color.argb(active ? 245 : 215, 226, 232, 242));\n'
    '        c.drawCircle(cx + dx, cy + dy, knobR, ring);\n'
    '    }\n'
    '\n'
    '    @Override protected void onDraw(Canvas c) {\n',
    "private int faceColor(int bit)",
)
replace_once(
    touchpad,
    '            int strokeCol = latched ? Color.argb(245, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(245, 255, 255, 255)\n'
    '                    : Color.argb(205, 220, 226, 236);\n'
    '            int fillCol = latched ? Color.argb(120, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(120, 255, 255, 255)\n'
    '                    : Color.argb(105, 10, 12, 18);\n'
    '            int labelCol = latched ? Color.argb(255, 255, 228, 110)\n'
    '                    : pressed ? Color.argb(255, 255, 255, 255)\n'
    '                    : Color.argb(235, 240, 244, 250);\n',
    '            int face = faceColor(b.bit);\n'
    '            int strokeCol = latched ? Color.argb(245, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(245, 255, 255, 255)\n'
    '                    : Color.argb(205, 220, 226, 236);\n'
    '            int fillCol = latched ? Color.argb(120, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(120, 255, 255, 255)\n'
    '                    : Color.argb(105, 10, 12, 18);\n'
    '            int labelCol = latched ? Color.argb(255, 255, 228, 110)\n'
    '                    : pressed ? Color.argb(255, 255, 255, 255)\n'
    '                    : Color.argb(235, 240, 244, 250);\n'
    '            if (face != 0) {\n'
    '                strokeCol = Color.argb(pressed ? 255 : 220, Color.red(face), Color.green(face), Color.blue(face));\n'
    '                fillCol = Color.argb(pressed ? 220 : 135, Color.red(face), Color.green(face), Color.blue(face));\n'
    '            }\n',
    "int face = faceColor(b.bit)",
)
replace_once(
    touchpad,
    '                c.drawRect(rectTmp, fill);\n'
    '                c.drawRect(rectTmp, ring);\n',
    '                c.drawRoundRect(rectTmp, b.hh * 0.45f, b.hh * 0.45f, fill);\n'
    '                c.drawRoundRect(rectTmp, b.hh * 0.45f, b.hh * 0.45f, ring);\n',
    "b.hh * 0.45f",
)
replace_once(
    touchpad,
    '            if (b.shape == Shape.CROSSHAIR) {\n'
    '                drawCrosshair(c, b.cx, b.cy, b.hw, labelCol);\n'
    '            } else if (!b.label.isEmpty()) {\n'
    '                text.setColor(labelCol);\n'
    '                float sz = h * 0.034f;\n'
    '                text.setTextSize(sz);\n'
    '                float maxW = (b.shape == Shape.CIRCLE ? b.hw * 1.62f : b.hw * 1.72f);\n'
    '                float tw = text.measureText(b.label);\n'
    '                if (tw > maxW && tw > 0f) text.setTextSize(sz * (maxW / tw));\n'
    '                Paint.FontMetrics fm = text.getFontMetrics();\n'
    '                float baseline = b.cy - (fm.ascent + fm.descent) * 0.5f;\n'
    '                c.drawText(b.label, b.cx, baseline, text);\n'
    '            }\n',
    '            if (b.shape == Shape.CROSSHAIR) {\n'
    '                drawCrosshair(c, b.cx, b.cy, b.hw, labelCol);\n'
    '            } else if (!b.hint.isEmpty()) {\n'
    '                text.setColor(labelCol);\n'
    '                text.setTextSize(h * (face != 0 ? 0.046f : 0.024f));\n'
    '                c.drawText(b.label, b.cx, b.cy - h * 0.006f, text);\n'
    '                text.setTextSize(h * 0.014f);\n'
    '                c.drawText(b.hint, b.cx, b.cy + h * 0.025f, text);\n'
    '            } else if (!b.label.isEmpty()) {\n'
    '                text.setColor(labelCol);\n'
    '                float sz = h * (face != 0 ? 0.046f : 0.030f);\n'
    '                text.setTextSize(sz);\n'
    '                float maxW = (b.shape == Shape.CIRCLE ? b.hw * 1.62f : b.hw * 1.72f);\n'
    '                float tw = text.measureText(b.label);\n'
    '                if (tw > maxW && tw > 0f) text.setTextSize(sz * (maxW / tw));\n'
    '                Paint.FontMetrics fm = text.getFontMetrics();\n'
    '                float baseline = b.cy - (fm.ascent + fm.descent) * 0.5f;\n'
    '                c.drawText(b.label, b.cx, baseline, text);\n'
    '            }\n',
    "text.setTextSize(h * 0.014f)",
)
replace_once(
    touchpad,
    '        // Left analog stick (double-ring with filled inner thumbstick knob)\n'
    '        float r = stickRadius();\n'
    '        float sx0 = stickPointer >= 0 ? stickX0 : Math.min(getWidth() * 0.16f, h * 0.29f);\n'
    '        float sy0 = stickPointer >= 0 ? stickY0 : h * 0.715f;\n'
    '        float dx = 0f, dy = 0f;\n'
    '        if (stickPointer >= 0) {\n'
    '            dx = stickX - stickX0;\n'
    '            dy = stickY - stickY0;\n'
    '            float len = (float) Math.hypot(dx, dy);\n'
    '            if (len > r) { dx = dx / len * r; dy = dy / len * r; }\n'
    '        }\n'
    '        fill.setColor(Color.argb(95, 10, 12, 18));\n'
    '        c.drawCircle(sx0, sy0, r, fill);\n'
    '        ring.setColor(Color.argb(stickPointer >= 0 ? 235 : 200, 220, 226, 236));\n'
    '        c.drawCircle(sx0, sy0, r, ring);\n'
    '\n'
    '        float knobR = r * 0.56f;\n'
    '        fill.setColor(Color.argb(stickPointer >= 0 ? 180 : 140, 88, 94, 106));\n'
    '        c.drawCircle(sx0 + dx, sy0 + dy, knobR, fill);\n'
    '        ring.setColor(Color.argb(stickPointer >= 0 ? 245 : 210, 226, 232, 242));\n'
    '        c.drawCircle(sx0 + dx, sy0 + dy, knobR, ring);\n',
    '        float r = stickRadius();\n'
    '        float sx0 = stickPointer >= 0 ? stickX0 : Math.min(getWidth() * 0.16f, h * 0.29f);\n'
    '        float sy0 = stickPointer >= 0 ? stickY0 : h * 0.72f;\n'
    '        float dx = stickPointer >= 0 ? stickX - stickX0 : 0f;\n'
    '        float dy = stickPointer >= 0 ? stickY - stickY0 : 0f;\n'
    '        drawStick(c, sx0, sy0, r, stickPointer >= 0, dx, dy);\n'
    '\n'
    '        float rsx = camPointer >= 0 ? camStartX : getWidth() - Math.min(getWidth() * 0.16f, h * 0.29f);\n'
    '        float rsy = camPointer >= 0 ? camStartY : h * 0.72f;\n'
    '        float rdx = camPointer >= 0 ? camX - camStartX : 0f;\n'
    '        float rdy = camPointer >= 0 ? camY - camStartY : 0f;\n'
    '        drawStick(c, rsx, rsy, r * 0.72f, camPointer >= 0, rdx, rdy);\n',
    "drawStick(c, rsx, rsy",
)
replace_once(
    touchpad,
    '    private float stickRadius() { return getHeight() * 0.160f; }\n',
    '    private float stickRadius() { return getHeight() * 0.135f; }\n',
    "getHeight() * 0.135f",
)
replace_once(
    touchpad,
    '        float rsx = camPointer >= 0 ? camStartX : getWidth() - Math.min(getWidth() * 0.16f, h * 0.29f);\n',
    '        float rsx = camPointer >= 0 ? camStartX : getWidth() - h * 0.80f;\n',
    "getWidth() - h * 0.80f",
)
remove_if_present(touchpad, '    private boolean highProfile;\n', "highProfile field removed")
remove_if_present(touchpad, '                    if (b.bit == RT) highProfile = !highProfile;\n', "highProfile toggle removed")
replace_once(
    touchpad,
    '        stickPointer = camPointer = -1; camDx = camDy = 0; highProfile = false;\n',
    '        stickPointer = camPointer = -1;\n',
    '        stickPointer = camPointer = -1;\n',
)
replace_once(
    touchpad,
    '        int buttons = 0, lt = 0, rt = highProfile ? 255 : 0, lx = 0, ly = 0, rx = 0, ry = 0;\n',
    '        int buttons = 0, lt = 0, rt = 0, lx = 0, ly = 0, rx = 0, ry = 0;\n',
    'int buttons = 0, lt = 0, rt = 0',
)
replace_once(
    touchpad,
    '            if (b.bit == LT) lt = 255; else if (b.bit != RT) buttons |= b.bit;\n',
    '            if (b.bit == LT) lt = 255;\n'
    '            else if (b.bit == RT) rt = 255;\n'
    '            else buttons |= b.bit;\n',
    'else if (b.bit == RT) rt = 255;',
)
replace_once(
    touchpad,
    '            boolean latched = (b.bit == RT && highProfile);\n'
    '            boolean pressed = (b.pointer >= 0);\n'
    '            boolean on = pressed || latched;\n',
    '            boolean pressed = b.pointer >= 0;\n',
    'boolean pressed = b.pointer >= 0;',
)
replace_once(
    touchpad,
    '            int strokeCol = latched ? Color.argb(245, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(245, 255, 255, 255)\n'
    '                    : Color.argb(205, 220, 226, 236);\n'
    '            int fillCol = latched ? Color.argb(120, 255, 196, 0)\n'
    '                    : pressed ? Color.argb(120, 255, 255, 255)\n'
    '                    : Color.argb(105, 10, 12, 18);\n'
    '            int labelCol = latched ? Color.argb(255, 255, 228, 110)\n'
    '                    : pressed ? Color.argb(255, 255, 255, 255)\n'
    '                    : Color.argb(235, 240, 244, 250);\n',
    '            int strokeCol = pressed ? Color.argb(245, 255, 255, 255)\n'
    '                    : Color.argb(205, 220, 226, 236);\n'
    '            int fillCol = pressed ? Color.argb(120, 255, 255, 255)\n'
    '                    : Color.argb(105, 10, 12, 18);\n'
    '            int labelCol = pressed ? Color.argb(255, 255, 255, 255)\n'
    '                    : Color.argb(235, 240, 244, 250);\n',
    'int strokeCol = pressed ? Color.argb(245, 255, 255, 255)',
)
remove_if_present(
    touchpad,
    '    private float camDx, camDy;                 // smoothed drag speed -> right stick\n',
    "right-stick velocity field removed",
)
remove_if_present(touchpad, '    private long camLast;\n', "camLast field removed")
remove_if_present(
    touchpad,
    '                    camDx = camDy = 0; camLast = e.getEventTime();\n',
    "right-stick down velocity removed",
)
replace_once(
    touchpad,
    '                    camPointer = id; camStartX = camX = x; camStartY = camY = y; camDx = camDy = 0; camLast = e.getEventTime();\n',
    '                    camPointer = id; camStartX = camX = x; camStartY = camY = y;\n',
    '                    camPointer = id; camStartX = camX = x; camStartY = camY = y;\n',
)
replace_once(
    touchpad,
    '                        float dt = Math.max(8f, e.getEventTime() - camLast);\n'
    '                        float vx = (nx - camX) / dt, vy = (ny - camY) / dt;\n'
    '                        camDx = camDx * 0.5f + vx * 0.5f; camDy = camDy * 0.5f + vy * 0.5f;\n'
    '                        camX = nx; camY = ny; camLast = e.getEventTime();\n',
    '                        camX = e.getX(i); camY = e.getY(i);\n',
    'camX = e.getX(i); camY = e.getY(i);',
)
replace_once(
    touchpad,
    '                    camPointer = -1; camMoved = false; camDx = camDy = 0;\n',
    '                    camPointer = -1;\n',
    '                    camPointer = -1;\n',
)
replace_once(
    touchpad,
    '            rx = clamp(camDx / 1.2f * 32767f); ry = clamp(-camDy / 1.2f * 32767f);\n',
    '            float r = stickRadius() * 0.72f;\n'
    '            float dx = (camX - camStartX) / r, dy = (camY - camStartY) / r;\n'
    '            float len = (float) Math.hypot(dx, dy);\n'
    '            if (len > 1f) { dx /= len; dy /= len; }\n'
    '            rx = clamp(dx * 32767f); ry = clamp(-dy * 32767f);\n',
    'float dx = (camX - camStartX) / r',
)
remove_if_present(
    touchpad,
    '        if (camPointer >= 0 && (camDx != 0 || camDy != 0)) {\n'
    '            removeCallbacks(decay); postDelayed(decay, 40);\n'
    '        }\n',
    "right-stick decay scheduling removed",
)
remove_if_present(
    touchpad,
    '    private final Runnable decay = () -> {\n'
    '        if (camPointer < 0) return;\n'
    '        camDx *= 0.6f; camDy *= 0.6f;\n'
    '        if (Math.abs(camDx) < 0.02f && Math.abs(camDy) < 0.02f) { camDx = camDy = 0; }\n'
    '        report();\n'
    '    };\n',
    "right-stick decay task removed",
)
replace_once(
    d3d9_glue,
    'extern "C" uint32_t tm_gfx_present_count(void) { return g_presents.load(); }\n',
    'extern "C" uint32_t tm_gfx_present_count(void) { return g_presents.load(); }\n'
    'extern "C" void tm_gfx_note_present(void) { g_presents.fetch_add(1, std::memory_order_relaxed); }\n',
    "tm_gfx_note_present",
)
replace_once(
    bridge,
    '#include <algorithm>\n',
    '#include <algorithm>\n'
    '#include <atomic>\n',
    "#include <atomic>",
)
replace_once(
    bridge,
    'HWND dxvkAndroidGetWindowHandle();\n',
    'HWND dxvkAndroidGetWindowHandle();\n'
    'void tm_gfx_note_present();\n',
    "void tm_gfx_note_present();",
)
replace_once(
    bridge,
    '            return static_cast<IDXGIFactory *>(object.native)->MakeWindowAssociation(\n'
    '                reinterpret_cast<HWND>(static_cast<uintptr_t>(args[1])), args[2]);\n',
    '            HRESULT hr = static_cast<IDXGIFactory *>(object.native)->MakeWindowAssociation(\n'
    '                reinterpret_cast<HWND>(static_cast<uintptr_t>(args[1])), args[2]);\n'
    '            static std::atomic<uint32_t> association_count{0};\n'
    '            uint32_t count = association_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (count <= 3 || count % 100 == 0) {\n'
    '                recomp_cpu_t *cpu = RECOMP_CPU_GLOBAL;\n'
    '                TM_INFO("DXGI MakeWindowAssociation #%u caller=%08X flags=%08X hr=%08X",\n'
    '                        count, cpu ? cpu->c_guest_pc : 0, args[2], static_cast<uint32_t>(hr));\n'
    '            }\n'
    '            return hr;\n',
    "DXGI MakeWindowAssociation #",
)
replace_once(
    bridge,
    '            hr = factory->CreateSwapChain(device, &desc, &swapchain);\n'
    '            uint32_t guest = SUCCEEDED(hr) ? wrap_native(swapchain, AC_DXGI_SWAPCHAIN) : 0;\n',
    '            static std::atomic<uint32_t> swapchain_create_count{0};\n'
    '            uint32_t count = swapchain_create_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            recomp_cpu_t *cpu = RECOMP_CPU_GLOBAL;\n'
    '            hr = factory->CreateSwapChain(device, &desc, &swapchain);\n'
    '            uint32_t guest = SUCCEEDED(hr) ? wrap_native(swapchain, AC_DXGI_SWAPCHAIN) : 0;\n'
    '            if (count <= 3 || count % 100 == 0) {\n'
    '                TM_INFO("DXGI CreateSwapChain #%u caller=%08X size=%ux%u format=%u buffers=%u hr=%08X guest=%08X",\n'
    '                        count, cpu ? cpu->c_guest_pc : 0, desc.BufferDesc.Width,\n'
    '                        desc.BufferDesc.Height, desc.BufferDesc.Format, desc.BufferCount,\n'
    '                        static_cast<uint32_t>(hr), guest);\n'
    '            }\n',
    "DXGI CreateSwapChain #",
)
replace_once(
    bridge,
    '            return static_cast<IDXGISwapChain *>(object.native)->Present(args[1], args[2]);\n',
    '            HRESULT hr = static_cast<IDXGISwapChain *>(object.native)->Present(args[1], args[2]);\n'
    '            if (hr == S_OK) {\n'
    '                tm_gfx_note_present();\n'
    '                static std::atomic<bool> logged_first_present{false};\n'
    '                if (!logged_first_present.exchange(true, std::memory_order_relaxed)) {\n'
    '                    TM_INFO("D3D11 first successful Present: swapchain=%08X sync=%u flags=%08X",\n'
    '                            object.guest, args[1], args[2]);\n'
    '                }\n'
    '            }\n'
    '            return hr;\n',
    "D3D11 first successful Present:",
)
replace_once(
    bridge,
    '            if (hr == S_OK) {\n'
    '                tm_gfx_note_present();\n',
    '            if (hr == S_OK) {\n'
    '                tm_gfx_note_present();\n'
    '                uint32_t phase = g_frame_trace_phase.load(std::memory_order_relaxed);\n'
    '                if (phase == 0) {\n'
    '                    g_frame_trace_calls.store(0, std::memory_order_relaxed);\n'
    '                    uint32_t expected = 0;\n'
    '                    if (g_frame_trace_phase.compare_exchange_strong(expected, 2, std::memory_order_relaxed))\n'
    '                        TM_INFO("D3D11 frame trace started after successful Present; capturing context calls until the next successful Present");\n'
    '                } else if (phase == 2) {\n'
    '                    uint32_t expected = 2;\n'
    '                    if (g_frame_trace_phase.compare_exchange_strong(expected, 3, std::memory_order_relaxed)) {\n'
    '                        uint32_t calls = g_frame_trace_calls.load(std::memory_order_relaxed);\n'
    '                        TM_INFO("D3D11 frame trace ended before successful Present; captured=%u limit=4096",\n'
    '                                calls < 4096 ? calls : 4096);\n'
    '                    }\n'
    '                }\n',
    "D3D11 frame trace started after successful Present",
)
replace_once(
    presenter,
    '#include "vulkan_presenter.h"\n',
    '#include "vulkan_presenter.h"\n\n#include <atomic>\n',
    "#include <atomic>",
)
replace_once(
    presenter,
    '    Logger::info(str::format(\n'
    '      "Presenter: Actual swap chain properties:"\n'
    '      "\\n  Format:       ", m_info.format.format,\n'
    '      "\\n  Present mode: ", m_info.presentMode,\n'
    '      "\\n  Buffer size:  ", m_info.imageExtent.width, "x", m_info.imageExtent.height,\n'
    '      "\\n  Image count:  ", m_info.imageCount,\n'
    '      "\\n  Exclusive FS: ", desc.fullScreenExclusive));\n',
    '    static std::atomic<uint32_t> swapchain_log_count{0};\n'
    '    uint32_t count = swapchain_log_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '    if (count <= 3 || count % 100 == 0) {\n'
    '      Logger::info(str::format(\n'
    '        "Presenter: Actual swap chain properties #", count,\n'
    '        "\\n  Format:       ", m_info.format.format,\n'
    '        "\\n  Present mode: ", m_info.presentMode,\n'
    '        "\\n  Buffer size:  ", m_info.imageExtent.width, "x", m_info.imageExtent.height,\n'
    '        "\\n  Image count:  ", m_info.imageCount,\n'
    '        "\\n  Exclusive FS: ", desc.fullScreenExclusive));\n'
    '    }\n',
    "swapchain_log_count",
)
replace_once(
    dxgi_factory,
    '#include "dxgi_factory.h"\n',
    '#include "dxgi_factory.h"\n\n#include <atomic>\n',
    "#include <atomic>",
)
replace_once(
    dxgi_factory,
    '  HRESULT STDMETHODCALLTYPE DxgiFactory::MakeWindowAssociation(HWND WindowHandle, UINT Flags) {\n'
    '    Logger::warn("DXGI: MakeWindowAssociation: Ignoring flags");\n'
    '    m_associatedWindow = WindowHandle;\n'
    '    return S_OK;\n'
    '  }\n',
    '  HRESULT STDMETHODCALLTYPE DxgiFactory::MakeWindowAssociation(HWND WindowHandle, UINT Flags) {\n'
    '    static std::atomic<uint32_t> log_count{0};\n'
    '    uint32_t count = log_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '    if (count <= 3 || count % 100 == 0)\n'
    '      Logger::warn(str::format("DXGI: MakeWindowAssociation #", count, " (flags ignored)"));\n'
    '    m_associatedWindow = WindowHandle;\n'
    '    return S_OK;\n'
    '  }\n',
    "DXGI: MakeWindowAssociation #",
)
replace_once(
    swapchain,
    '#include "d3d11_swapchain.h"\n',
    '#include "d3d11_swapchain.h"\n\n#include <atomic>\n',
    "#include <atomic>",
)
replace_once(
    swapchain_header,
    '    void RecreateSwapChain(\n'
    '            BOOL                      Vsync);\n',
    '    void RecreateSwapChain(\n'
    '            BOOL                      Vsync,\n'
    '            const char*               Reason);\n',
    "const char*               Reason",
)
replace_once(
    swapchain,
    '      RecreateSwapChain(m_vsync);\n'
    '      m_dirty = false;\n',
    '      RecreateSwapChain(m_vsync, "present-no-swapchain");\n'
    '      m_dirty = false;\n',
    '"present-no-swapchain"',
)
replace_once(
    swapchain,
    '    if (std::exchange(m_dirty, false))\n'
    '      RecreateSwapChain(m_vsync);\n',
    '    if (std::exchange(m_dirty, false))\n'
    '      RecreateSwapChain(m_vsync, "present-dirty");\n',
    '"present-dirty"',
)
replace_once(
    swapchain,
    '        RecreateSwapChain(m_vsync);\n'
    '\n'
    '        if (!m_presenter->hasSwapChain())\n',
    '        RecreateSwapChain(m_vsync, "acquire-error");\n'
    '\n'
    '        if (!m_presenter->hasSwapChain())\n',
    '"acquire-error"',
)
replace_once(
    swapchain,
    '    if (status != VK_SUCCESS)\n'
    '      RecreateSwapChain(m_vsync);\n',
    '    if (status != VK_SUCCESS && status != VK_SUBOPTIMAL_KHR)\n'
    '      RecreateSwapChain(m_vsync, "submission-error");\n',
    '"submission-error"',
)
replace_once(
    swapchain,
    '  void D3D11SwapChain::RecreateSwapChain(BOOL Vsync) {\n',
    '  void D3D11SwapChain::RecreateSwapChain(BOOL Vsync, const char* Reason) {\n'
    '    static std::atomic<uint32_t> recreate_count{0};\n'
    '    uint32_t count = recreate_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '    if (count <= 3 || count % 100 == 0) {\n'
    '      Logger::warn(str::format("D3D11 swap-chain recreate #", count,\n'
    '        " reason=", Reason, " vsync=", Vsync,\n'
    '        " size=", m_desc.Width, "x", m_desc.Height,\n'
    '        " frame=", m_frameId, " submit_status=", m_presentStatus.result));\n'
    '    }\n',
    "D3D11 swap-chain recreate #",
)
replace_once(
    swapchain,
    '      m_blitter->presentImage(m_context.ptr(),\n'
    '        m_imageViews.at(imageIndex), VkRect2D(),\n'
    '        m_swapImageView, VkRect2D());\n',
    '      auto dstView = m_imageViews.at(imageIndex);\n'
    '      auto srcView = m_swapImageView;\n'
    '      if (m_frameId <= 5 || m_frameId % 300 == 0) {\n'
    '        const auto& srcInfo = srcView->imageInfo();\n'
    '        const auto& dstInfo = dstView->imageInfo();\n'
    '        Logger::info(str::format("D3D11 present blit #", m_frameId,\n'
    '          " image=", imageIndex,\n'
    '          " source=backbuffer ", srcInfo.extent.width, "x", srcInfo.extent.height,\n'
    '          " format=", srcInfo.format, " samples=", srcInfo.sampleCount,\n'
    '          " destination=presenter ", dstInfo.extent.width, "x", dstInfo.extent.height,\n'
    '          " format=", dstInfo.format));\n'
    '      }\n'
    '      m_blitter->presentImage(m_context.ptr(),\n'
    '        dstView, VkRect2D(),\n'
    '        srcView, VkRect2D());\n',
    "D3D11 present blit #",
)
replace_once(
    bridge,
    '            uint32_t guest = wrap_native(buffer, kind);\n'
    '            wr32(args[3], guest);\n'
    '            return guest ? hr : E_OUTOFMEMORY;\n',
    '            uint32_t guest = wrap_native(buffer, kind);\n'
    '            wr32(args[3], guest);\n'
    '            HRESULT result = guest ? hr : E_OUTOFMEMORY;\n'
    '            static std::atomic<uint32_t> get_buffer_count{0};\n'
    '            uint32_t count = get_buffer_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (count <= 8)\n'
    '                TM_INFO("D3D11 GetBuffer #%u: swapchain=%08X index=%u resource=%08X hr=%08X",\n'
    '                        count, object.guest, args[1], guest, static_cast<uint32_t>(result));\n'
    '            return result;\n',
    "D3D11 GetBuffer #",
)
replace_once(
    bridge,
    '                hr = device->CreateRenderTargetView(resource, desc_ptr,\n'
    '                    output ? &created : nullptr);\n'
    '                resource->Release();\n'
    '                return wrap_created_object(hr, created, output, AC_D3D11_VIEW);\n',
    '                hr = device->CreateRenderTargetView(resource, desc_ptr,\n'
    '                    output ? &created : nullptr);\n'
    '                resource->Release();\n'
    '                HRESULT result = wrap_created_object(hr, created, output, AC_D3D11_VIEW);\n'
    '                static std::atomic<uint32_t> rtv_create_count{0};\n'
    '                uint32_t count = rtv_create_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '                if (count <= 12 || FAILED(result))\n'
    '                    TM_INFO("D3D11 CreateRTV #%u: resource=%08X view=%08X hr=%08X",\n'
    '                            count, args[1], output ? rd32(output) : 0,\n'
    '                            static_cast<uint32_t>(result));\n'
    '                return result;\n',
    "D3D11 CreateRTV #",
)
replace_once(
    bridge,
    '                hr = device->CreateVertexShader(G2H(bytecode), bytecode_size,\n'
    '                    linkage, output ? &created : nullptr);\n'
    '                if (linkage) linkage->Release();\n'
    '                return wrap_created_object(hr, created, output, AC_D3D11_SHADER);\n',
    '                hr = device->CreateVertexShader(G2H(bytecode), bytecode_size,\n'
    '                    linkage, output ? &created : nullptr);\n'
    '                if (linkage) linkage->Release();\n'
    '                static std::atomic<uint32_t> vertex_shader_count{0};\n'
    '                uint32_t trace_count = vertex_shader_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '                if (trace_count <= 8 || FAILED(hr))\n'
    '                    TM_INFO("D3D11 CreateVertexShader #%u: bytes=%u hr=%08X",\n'
    '                            trace_count, bytecode_size, static_cast<uint32_t>(hr));\n'
    '                return wrap_created_object(hr, created, output, AC_D3D11_SHADER);\n',
    "D3D11 CreateVertexShader #",
)
replace_once(
    bridge,
    '                hr = device->CreatePixelShader(G2H(bytecode), bytecode_size,\n'
    '                    linkage, output ? &created : nullptr);\n'
    '                if (linkage) linkage->Release();\n'
    '                return wrap_created_object(hr, created, output, AC_D3D11_SHADER);\n',
    '                hr = device->CreatePixelShader(G2H(bytecode), bytecode_size,\n'
    '                    linkage, output ? &created : nullptr);\n'
    '                if (linkage) linkage->Release();\n'
    '                static std::atomic<uint32_t> pixel_shader_count{0};\n'
    '                uint32_t trace_count = pixel_shader_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '                if (trace_count <= 8 || FAILED(hr))\n'
    '                    TM_INFO("D3D11 CreatePixelShader #%u: bytes=%u hr=%08X",\n'
    '                            trace_count, bytecode_size, static_cast<uint32_t>(hr));\n'
    '                return wrap_created_object(hr, created, output, AC_D3D11_SHADER);\n',
    "D3D11 CreatePixelShader #",
)
replace_once(
    bridge,
    '            static bool logged_first_draw_indexed = false;\n'
    '            if (!logged_first_draw_indexed) {\n'
    '                TM_INFO("D3D11 first DrawIndexed: context=%08X indices=%u start=%u",\n'
    '                        object.guest, args[1], args[2]);\n'
    '                logged_first_draw_indexed = true;\n'
    '            }\n',
    '            static std::atomic<uint32_t> draw_indexed_count{0};\n'
    '            uint32_t trace_count = draw_indexed_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (trace_count <= 12 || trace_count % 300 == 0)\n'
    '                TM_INFO("D3D11 DrawIndexed #%u: context=%08X indices=%u start=%u base=%d",\n'
    '                        trace_count, object.guest, args[1], args[2],\n'
    '                        static_cast<int32_t>(args[3]));\n',
    "D3D11 DrawIndexed #",
)
replace_once(
    bridge,
    '            static bool logged_first_draw = false;\n'
    '            if (!logged_first_draw) {\n'
    '                TM_INFO("D3D11 first Draw: context=%08X vertices=%u start=%u",\n'
    '                        object.guest, args[1], args[2]);\n'
    '                logged_first_draw = true;\n'
    '            }\n',
    '            static std::atomic<uint32_t> draw_count{0};\n'
    '            uint32_t trace_count = draw_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (trace_count <= 12 || trace_count % 300 == 0)\n'
    '                TM_INFO("D3D11 Draw #%u: context=%08X vertices=%u start=%u",\n'
    '                        trace_count, object.guest, args[1], args[2]);\n',
    "D3D11 Draw #",
)
replace_once(
    bridge,
    '            static bool logged_first_targets = false;\n'
    '            if (!logged_first_targets) {\n'
    '                TM_INFO("D3D11 first OMSetRenderTargets: context=%08X count=%u dsv=%08X",\n'
    '                        object.guest, count, args[3]);\n'
    '                logged_first_targets = true;\n'
    '            }\n',
    '            static std::atomic<uint32_t> target_bind_count{0};\n'
    '            uint32_t bind_count = target_bind_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (bind_count <= 16 || bind_count % 300 == 0) {\n'
    '                uint32_t target0 = count > 0 && args[2] ? rd32(args[2]) : 0;\n'
    '                uint32_t target1 = count > 1 && args[2] ? rd32(args[2] + 4) : 0;\n'
    '                uint32_t target2 = count > 2 && args[2] ? rd32(args[2] + 8) : 0;\n'
    '                uint32_t target3 = count > 3 && args[2] ? rd32(args[2] + 12) : 0;\n'
    '                TM_INFO("D3D11 OMSetRenderTargets #%u: context=%08X count=%u rtv=%08X,%08X,%08X,%08X dsv=%08X",\n'
    '                        bind_count, object.guest, count, target0, target1, target2, target3, args[3]);\n'
    '            }\n',
    "D3D11 OMSetRenderTargets #",
)
replace_once(
    bridge,
    '            static_cast<ID3D11DeviceContext *>(object.native)->CopySubresourceRegion(\n'
    '                dst, args[2], args[3], args[4], args[5], src, args[7], box_ptr);\n',
    '            static std::atomic<uint32_t> copy_region_count{0};\n'
    '            uint32_t trace_count = copy_region_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (trace_count <= 12 || trace_count % 300 == 0)\n'
    '                TM_INFO("D3D11 CopySubresourceRegion #%u: context=%08X dst=%08X dstSub=%u src=%08X srcSub=%u box=%08X bounds=%u,%u,%u-%u,%u,%u",\n'
    '                        trace_count, object.guest, args[1], args[2], args[6], args[7], args[8],\n'
    '                        box_ptr ? box.left : 0, box_ptr ? box.top : 0,\n'
    '                        box_ptr ? box.front : 0, box_ptr ? box.right : 0,\n'
    '                        box_ptr ? box.bottom : 0, box_ptr ? box.back : 0);\n'
    '            static_cast<ID3D11DeviceContext *>(object.native)->CopySubresourceRegion(\n'
    '                dst, args[2], args[3], args[4], args[5], src, args[7], box_ptr);\n',
    "D3D11 CopySubresourceRegion #",
)
replace_once(
    bridge,
    '            static bool logged_first_copy_resource = false;\n'
    '            if (!logged_first_copy_resource) {\n'
    '                TM_INFO("D3D11 first CopyResource: context=%08X dst=%08X src=%08X",\n'
    '                        object.guest, args[1], args[2]);\n'
    '                logged_first_copy_resource = true;\n'
    '            }\n',
    '            static std::atomic<uint32_t> copy_resource_count{0};\n'
    '            uint32_t trace_count = copy_resource_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (trace_count <= 12 || trace_count % 300 == 0)\n'
    '                TM_INFO("D3D11 CopyResource #%u: context=%08X dst=%08X src=%08X",\n'
    '                        trace_count, object.guest, args[1], args[2]);\n',
    "D3D11 CopyResource #",
)
replace_once(
    bridge,
    '            std::memcpy(color, G2H(args[2]), sizeof(color));\n'
    '            static_cast<ID3D11DeviceContext *>(object.native)->ClearRenderTargetView(\n',
    '            std::memcpy(color, G2H(args[2]), sizeof(color));\n'
    '            static std::atomic<uint32_t> clear_rtv_count{0};\n'
    '            uint32_t trace_count = clear_rtv_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (trace_count <= 12 || trace_count % 300 == 0)\n'
    '                TM_INFO("D3D11 ClearRTV #%u: context=%08X view=%08X rgba=%.3f,%.3f,%.3f,%.3f",\n'
    '                        trace_count, object.guest, args[1], color[0], color[1], color[2], color[3]);\n'
    '            static_cast<ID3D11DeviceContext *>(object.native)->ClearRenderTargetView(\n',
    "D3D11 ClearRTV #",
)
replace_once(
    bridge,
    '        if (method == 50) {\n',
    '        if (method == 48) {\n'
    '            *argument_count = 7;\n'
    '            if (!args[1] || !args[4] || !guest_range_valid(args[4], 1))\n'
    '                return E_POINTER;\n'
    '            ID3D11Resource *dst = nullptr;\n'
    '            HRESULT hr = unwrap_interface(args[1], &dst);\n'
    '            if (FAILED(hr)) return hr;\n'
    '            D3D11_BOX box{};\n'
    '            const D3D11_BOX *box_ptr = nullptr;\n'
    '            if (args[3]) {\n'
    '                if (!guest_range_valid(args[3], sizeof(box))) {\n'
    '                    dst->Release();\n'
    '                    return E_POINTER;\n'
    '                }\n'
    '                std::memcpy(&box, G2H(args[3]), sizeof(box));\n'
    '                box_ptr = &box;\n'
    '            }\n'
    '            static std::atomic<uint32_t> update_count{0};\n'
    '            uint32_t count = update_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (count <= 16 || count % 300 == 0)\n'
    '                TM_INFO("D3D11 UpdateSubresource #%u: context=%08X dst=%08X sub=%u box=%08X rowPitch=%u depthPitch=%u",\n'
    '                        count, object.guest, args[1], args[2], args[3], args[5], args[6]);\n'
    '            static_cast<ID3D11DeviceContext *>(object.native)->UpdateSubresource(\n'
    '                dst, args[2], box_ptr, G2H(args[4]), args[5], args[6]);\n'
    '            dst->Release();\n'
    '            return 0;\n'
    '        }\n'
    '        if (method == 50) {\n',
    "D3D11 UpdateSubresource #",
)
replace_once(
    bridge,
    '            wr32(args[5], guest_data);\n'
    '            wr32(args[5] + 4, native_mapped.RowPitch);\n'
    '            wr32(args[5] + 8, native_mapped.DepthPitch);\n'
    '            return S_OK;\n',
    '            wr32(args[5], guest_data);\n'
    '            wr32(args[5] + 4, native_mapped.RowPitch);\n'
    '            wr32(args[5] + 8, native_mapped.DepthPitch);\n'
    '            static std::atomic<uint32_t> map_count{0};\n'
    '            uint32_t count = map_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (count <= 16 || count % 300 == 0)\n'
    '                TM_INFO("D3D11 Map #%u: context=%08X resource=%08X sub=%u type=%u guest=%08X bytes=%u rowPitch=%u depthPitch=%u",\n'
    '                        count, object.guest, args[1], args[2], args[3],\n'
    '                        guest_data, size, native_mapped.RowPitch, native_mapped.DepthPitch);\n'
    '            return S_OK;\n',
    "D3D11 Map #",
)
replace_once(
    bridge,
    '            GuestMapping mapping = *mapping_it;\n'
    '            if (mapping.map_type != D3D11_MAP_READ)\n'
    '                std::memcpy(mapping.native_data, G2H(mapping.guest_data), mapping.size);\n'
    '            mapping.context->Unmap(mapping.resource, mapping.subresource);\n',
    '            GuestMapping mapping = *mapping_it;\n'
    '            bool copyback = mapping.map_type != D3D11_MAP_READ;\n'
    '            if (copyback)\n'
    '                std::memcpy(mapping.native_data, G2H(mapping.guest_data), mapping.size);\n'
    '            static std::atomic<uint32_t> unmap_count{0};\n'
    '            uint32_t count = unmap_count.fetch_add(1, std::memory_order_relaxed) + 1;\n'
    '            if (count <= 16 || count % 300 == 0)\n'
    '                TM_INFO("D3D11 Unmap #%u: context=%08X resource=%08X sub=%u type=%u bytes=%u copyback=%u",\n'
    '                        count, object.guest, args[1], args[2],\n'
    '                        static_cast<unsigned>(mapping.map_type), mapping.size, copyback);\n'
    '            mapping.context->Unmap(mapping.resource, mapping.subresource);\n',
    "D3D11 Unmap #",
)
replace_once(
    activity,
    "import android.os.Bundle;\n",
    "import android.os.Bundle;\n"
    "import android.os.Debug;\n",
    "import android.os.Debug;",
)
replace_once(
    activity,
    "    private TextView status, log;\n",
    "    private TextView status, log;\n"
    "    private TextView performanceOverlay;\n"
    "    private long performanceSampleAt, performanceCpuTimeMs;\n"
    "    private int performancePresentCount;\n",
    "private TextView performanceOverlay;",
)
replace_once(
    activity,
    "        // AC_VSYNC defaults per Vulkan driver in vk_driver.cpp: MAILBOX (0) on Mesa Turnip\n"
    "        // (avoids FIFO half-rate quantization), FIFO (1) on stock Qualcomm Adreno 830 driver.\n",
    "        // Turnip uses MAILBOX; system and custom drivers use FIFO by default.\n",
    "Turnip uses MAILBOX; system and custom drivers use FIFO by default.",
)
replace_once(
    activity,
    "        frame.addView(launcher.root, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));\n"
    "        launcher.root.setVisibility(started ? View.GONE : View.VISIBLE);\n"
    "        setContentView(frame);\n",
    "        frame.addView(launcher.root, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));\n"
    "        launcher.root.setVisibility(started ? View.GONE : View.VISIBLE);\n"
    "        performanceOverlay = new TextView(this);\n"
    "        performanceOverlay.setTextColor(Color.WHITE);\n"
    "        performanceOverlay.setTextSize(12);\n"
    "        performanceOverlay.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);\n"
    "        performanceOverlay.setGravity(Gravity.END);\n"
    "        int perfPad = (int) (6 * getResources().getDisplayMetrics().density);\n"
    "        performanceOverlay.setPadding(perfPad, perfPad, perfPad, perfPad);\n"
    "        performanceOverlay.setBackgroundColor(Color.argb(176, 0, 0, 0));\n"
    "        performanceOverlay.setElevation(16 * getResources().getDisplayMetrics().density);\n"
    "        performanceOverlay.setText(\"FPS -- | RAM --\\nCPU -- | GPU n/a\");\n"
    "        performanceOverlay.setVisibility(started ? View.VISIBLE : View.GONE);\n"
    "        FrameLayout.LayoutParams perfParams = new FrameLayout.LayoutParams(\n"
    "                FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT,\n"
    "                Gravity.TOP | Gravity.END);\n"
    "        frame.addView(performanceOverlay, perfParams);\n"
    "        setContentView(frame);\n",
    "performanceOverlay.setText(\"FPS -- | RAM --",
)
replace_once(
    activity,
    "    void poll() {\n",
    "    private static Integer readGpuUsagePercent() {\n"
    "        String[] paths = {\n"
    "            \"/sys/class/kgsl/kgsl-3d0/gpu_busy_percentage\",\n"
    "            \"/sys/class/misc/mali0/device/utilization\"\n"
    "        };\n"
    "        for (String path : paths) {\n"
    "            try (BufferedReader reader = new BufferedReader(new java.io.FileReader(path))) {\n"
    "                String line = reader.readLine();\n"
    "                if (line == null) continue;\n"
    "                int end = line.indexOf('%');\n"
    "                if (end < 0) {\n"
    "                    String value = line.trim();\n"
    "                    if (value.matches(\"\\\\d{1,3}\")) {\n"
    "                        int usage = Integer.parseInt(value);\n"
    "                        if (usage <= 100) return usage;\n"
    "                    }\n"
    "                    continue;\n"
    "                }\n"
    "                int start = end;\n"
    "                while (start > 0 && Character.isDigit(line.charAt(start - 1))) start--;\n"
    "                if (start < end) {\n"
    "                    int usage = Integer.parseInt(line.substring(start, end));\n"
    "                    if (usage <= 100) return usage;\n"
    "                }\n"
    "            } catch (IOException | SecurityException ignored) {\n"
    "            }\n"
    "        }\n"
    "        return null;\n"
    "    }\n"
    "\n"
    "    private void updatePerformanceOverlay() {\n"
    "        if (performanceOverlay == null || !started) return;\n"
    "        long now = SystemClock.elapsedRealtime();\n"
    "        long cpuTime = android.os.Process.getElapsedCpuTime();\n"
    "        int presents = nativePresentCount();\n"
    "        if (performanceSampleAt == 0) {\n"
    "            performanceSampleAt = now;\n"
    "            performanceCpuTimeMs = cpuTime;\n"
    "            performancePresentCount = presents;\n"
    "            return;\n"
    "        }\n"
    "        long elapsed = now - performanceSampleAt;\n"
    "        if (elapsed < 1000) return;\n"
    "        long frameDelta = Integer.toUnsignedLong(presents - performancePresentCount);\n"
    "        long cpuDelta = Math.max(0, cpuTime - performanceCpuTimeMs);\n"
    "        int cores = Math.max(1, Runtime.getRuntime().availableProcessors());\n"
    "        float fps = frameDelta * 1000f / elapsed;\n"
    "        float cpuPercent = Math.min(100f, cpuDelta * 100f / (elapsed * cores));\n"
    "        float ramMb = Debug.getPss() / 1024f;\n"
    "        Integer gpuPercent = readGpuUsagePercent();\n"
    "        String gpu = gpuPercent == null ? \"n/a\" : gpuPercent + \"%\";\n"
    "        performanceOverlay.setText(String.format(java.util.Locale.US,\n"
    "                \"FPS %.1f | RAM %.0f MB\\nCPU %.1f%% | GPU %s\",\n"
    "                fps, ramMb, cpuPercent, gpu));\n"
    "        performanceSampleAt = now;\n"
    "        performanceCpuTimeMs = cpuTime;\n"
    "        performancePresentCount = presents;\n"
    "    }\n"
    "\n"
    "    void poll() {\n",
    "private void updatePerformanceOverlay()",
)
replace_once(
    activity,
    "            if (started) {\n"
    "                String s = nativeStatus();\n",
    "            if (started) {\n"
    "                performanceOverlay.setVisibility(View.VISIBLE);\n"
    "                updatePerformanceOverlay();\n"
    "                if (nativePresentCount() > 0 && overlayPinned) {\n"
    "                    overlayPinned = false;\n"
    "                    Log.i(TAG, \"Hiding startup diagnostics overlay after first presented frame\");\n"
    "                }\n"
    "                String s = nativeStatus();\n",
    "updatePerformanceOverlay();",
)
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

replace_once(
    "runtime/src/ac_d3dcompiler.c",
    "    result = vkd3d_shader_compile(&compile_info, &bytecode, &messages);\n"
    "    hr = vkd3d_hresult(result);\n",
    "    result = vkd3d_shader_compile(&compile_info, &bytecode, &messages);\n"
    "    hr = vkd3d_hresult(result);\n"
    "    static uint32_t compile_count;\n"
    "    uint32_t trace_count = __atomic_add_fetch(&compile_count, 1, __ATOMIC_RELAXED);\n"
    "    if (trace_count <= 32 || trace_count % 128 == 0 || result != VKD3D_OK)\n"
    "        TM_INFO(\"D3DCompile #%u: file=%s entry=%s profile=%s source=%u result=%d hr=%08x bytecode=%zu messages=%zu\",\n"
    "                trace_count, filename ? filename : \"\", entry, profile,\n"
    "                source_size, result, hr, bytecode.size, messages ? strlen(messages) : 0);\n",
    "D3DCompile #%u: file=",
)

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

vkd3d_patch_helper = Path(__file__).with_name("patch_vkd3d_hlsl_sm4.py")
target_vkd3d_patch_helper = root / "tools/patch_vkd3d_hlsl_sm4.py"
helper_content = vkd3d_patch_helper.read_text(encoding="utf-8")
if target_vkd3d_patch_helper.exists():
    if target_vkd3d_patch_helper.read_text(encoding="utf-8") != helper_content:
        raise SystemExit(f"unexpected existing helper in {target_vkd3d_patch_helper}")
else:
    target_vkd3d_patch_helper.write_text(helper_content, encoding="utf-8")

replace_once(
    "tools/build_vkd3d_shader_android.sh",
    'mkdir -p "$BUILD"\n'
    'cd "$BUILD"\n',
    'python3 "$ROOT/tools/patch_vkd3d_hlsl_sm4.py" "$SOURCE"\n'
    'mkdir -p "$BUILD"\n'
    'cd "$BUILD"\n',
    "patch_vkd3d_hlsl_sm4.py",
)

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

restore_once(
    "android/app/build.gradle.kts",
    '        buildConfigField("boolean", "PANVK_BUNDLED", file("src/main/jniLibs/arm64-v8a/libvulkan_panfrost.so").isFile.toString())\n',
    "",
)
restore_once(
    "android/app/build.gradle.kts",
    '            keepDebugSymbols += "**/libvulkan_panfrost.so"\n',
    "",
)
restore_once(
    "android/app/src/main/java/ch/plum/ac2recomp/Launcher.java",
    '            "auto|turnip|system" + (BuildConfig.PANVK_BUNDLED ? "|panvk" : ""),\n',
    '            "auto|turnip|system",\n',
)

driver_values = {
    "values": ("Auto (Turnip)|Turnip|System|PanVK (Mali)", "Auto (Turnip)|Turnip|System"),
    "values-de": ("Auto (Turnip)|Turnip|System|PanVK (Mali)", "Auto (Turnip)|Turnip|System"),
    "values-fr": ("Auto (Turnip)|Turnip|Système|PanVK (Mali)", "Auto (Turnip)|Turnip|Système"),
    "values-it": ("Auto (Turnip)|Turnip|Sistema|PanVK (Mali)", "Auto (Turnip)|Turnip|Sistema"),
    "values-es": ("Auto (Turnip)|Turnip|Sistema|PanVK (Mali)", "Auto (Turnip)|Turnip|Sistema"),
}
for directory, (panvk_values, system_values) in driver_values.items():
    restore_once(
        f"android/app/src/main/res/{directory}/strings.xml",
        f'    <string name="set_driver_vals">"{panvk_values}"</string>',
        f'    <string name="set_driver_vals">"{system_values}"</string>',
    )

restore_once(
    "android/app/src/main/java/ch/plum/ac2recomp/MainActivity.java",
    '        String selectedDriver = Launcher.get(prefs, "driver");\n'
    '        boolean usePanvk = "panvk".equals(selectedDriver) && BuildConfig.PANVK_BUNDLED\n'
    '                && !envs.contains(";AC_VK_DRIVER=");\n'
    '        if (!envs.contains(";AC_VK_DRIVER=")) {\n'
    '            nativeSetEnv("AC_VK_DRIVER", usePanvk ? "custom"\n'
    '                    : ("panvk".equals(selectedDriver) ? "system" : selectedDriver));\n'
    '        }\n'
    '        if (!envs.contains(";AC_VK_DRIVER_DIR=")) {\n'
    '            nativeSetEnv("AC_VK_DRIVER_DIR", usePanvk ? getApplicationInfo().nativeLibraryDir : "");\n'
    '        }\n'
    '        if (!envs.contains(";AC_VK_DRIVER_LIB=")) {\n'
    '            nativeSetEnv("AC_VK_DRIVER_LIB", usePanvk ? "libvulkan_panfrost.so" : "");\n'
    '        }\n'
    '        if (!envs.contains(";AC_VK_DRIVER_NAME=")) {\n'
    '            nativeSetEnv("AC_VK_DRIVER_NAME", usePanvk ? "PanVK FristOneRR v3.7.0" : "");\n'
    '        }\n',
    '        if (!envs.contains(";AC_VK_DRIVER=")) nativeSetEnv("AC_VK_DRIVER", Launcher.get(prefs, "driver"));\n',
)

driver = "android/native/vk_driver.cpp"
restore_once(
    driver,
    "    std::string drvDir, drvLib, detectedGpu, customName;\n"
    "    bool isCustom = false;\n"
    '    const char* extDir = std::getenv("AC_VK_DRIVER_DIR");\n'
    '    const char* extLib = std::getenv("AC_VK_DRIVER_LIB");\n'
    '    const char* extName = std::getenv("AC_VK_DRIVER_NAME");\n'
    "    if (extDir && *extDir && extLib && *extLib) {\n"
    "        isCustom = true;\n"
    "        drvDir = extDir;\n"
    "        drvLib = extLib;\n"
    '        customName = (extName && *extName) ? extName : drvLib;\n'
    "        detectedGpu = customName;\n",
    "    std::string drvDir, drvLib, detectedGpu;\n"
    '    const char* extDir = std::getenv("AC_VK_DRIVER_DIR");\n'
    '    const char* extLib = std::getenv("AC_VK_DRIVER_LIB");\n'
    "    if (extDir && *extDir && extLib && *extLib) {\n"
    "        drvDir = extDir;\n"
    "        drvLib = extLib;\n",
)
restore_once(
    driver,
    "    if (!h && isCustom) {\n"
    "        std::string customPath = drvDir + drvLib;\n"
    "        h = dlopen(customPath.c_str(), RTLD_NOW | RTLD_LOCAL);\n"
    "    }\n",
    "",
)
restore_once(
    driver,
    '        if (!fn) fn = dlsym(h, "vk_icdGetInstanceProcAddr");\n',
    "",
)
restore_once(
    driver,
    """        if (fn && probeVulkanDriverHasAdapter(fn, &turnipName)) {
            dxvkAndroidSetInstanceProcAddr(fn);
            if (isCustom) {
                setenv("AC_VSYNC", "1", 0);
                setSummary("Vulkan driver: Custom ('%s', vk='%s')",
                    customName.c_str(), turnipName.empty() ? drvLib.c_str() : turnipName.c_str());
            } else {
                // Turnip uses MAILBOX; the system and custom-driver paths retain FIFO.
                setenv("AC_VSYNC", "0", 0);
                setSummary("Vulkan driver: Mesa Turnip ('%s', detected='%s')",
                    turnipName.empty() ? drvLib.c_str() : turnipName.c_str(), detectedGpu.c_str());
            }
        } else {
            dlclose(h);
            setenv("AC_VSYNC", "1", 0);
            if (isCustom) {
                setSummary("Vulkan driver: System fallback (custom '%s' has no Vulkan adapter)", customName.c_str());
            } else {
                setSummary("Vulkan driver: System fallback (Turnip 0 adapters for '%s')", detectedGpu.c_str());
            }
        }
    } else {
        setenv("AC_VSYNC", "1", 0);
        if (isCustom) {
            setSummary("Vulkan driver: System fallback (custom driver '%s' failed to load)", customName.c_str());
        } else {
            setSummary("Vulkan driver: System fallback (Turnip load failed for '%s')", detectedGpu.c_str());
        }
""",
    """        if (fn && probeVulkanDriverHasAdapter(fn, &turnipName)) {
            dxvkAndroidSetInstanceProcAddr(fn);
            // Mesa Turnip presents cleanly via MAILBOX without the stock Qualcomm Adreno 830
            // checkerboard bug, avoiding FIFO half-rate quantization (20/30 fps drops).
            setenv("AC_VSYNC", "0", 0);
            setSummary("Vulkan driver: Mesa Turnip ('%s', detected='%s')",
                turnipName.empty() ? drvLib.c_str() : turnipName.c_str(), detectedGpu.c_str());
        } else {
            dlclose(h);
            setenv("AC_VSYNC", "1", 0);
            setSummary("Vulkan driver: System fallback (Turnip 0 adapters for '%s')", detectedGpu.c_str());
        }
    } else {
        setenv("AC_VSYNC", "1", 0);
        setSummary("Vulkan driver: System fallback (Turnip load failed for '%s')", detectedGpu.c_str());
""",
)
