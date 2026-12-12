#!/usr/bin/env python3
"""Patch vkd3d 1.4's HLSL SM4 writer to emit control-flow jump instructions."""

import sys
from pathlib import Path


if len(sys.argv) != 2:
    raise SystemExit("usage: patch_vkd3d_hlsl_sm4.py <vkd3d-source-dir>")

source = Path(sys.argv[1]) / "libs/vkd3d-shader/hlsl_sm4.c"
content = source.read_text()
marker = "static void write_sm4_jump(struct vkd3d_bytecode_buffer *buffer,"
if marker in content:
    raise SystemExit(0)

old = (
    "static void write_sm4_block(struct hlsl_ctx *ctx, struct vkd3d_bytecode_buffer *buffer,\n"
    "        const struct hlsl_block *block)\n"
)
new = (
    "static void write_sm4_jump(struct vkd3d_bytecode_buffer *buffer,\n"
    "        const struct hlsl_ir_jump *jump)\n"
    "{\n"
    "    struct sm4_instruction instr = {0};\n"
    "\n"
    "    switch (jump->type)\n"
    "    {\n"
    "        case HLSL_IR_JUMP_BREAK:\n"
    "            instr.opcode = VKD3D_SM4_OP_BREAK;\n"
    "            break;\n"
    "\n"
    "        case HLSL_IR_JUMP_CONTINUE:\n"
    "            instr.opcode = VKD3D_SM4_OP_CONTINUE;\n"
    "            break;\n"
    "\n"
    "        case HLSL_IR_JUMP_DISCARD:\n"
    "            instr.opcode = VKD3D_SM4_OP_DISCARD | VKD3D_SM4_CONDITIONAL_NZ;\n"
    "            instr.src_count = 1;\n"
    "            instr.srcs[0].reg.type = VKD3D_SM4_RT_IMMCONST;\n"
    "            instr.srcs[0].reg.dim = VKD3D_SM4_DIMENSION_SCALAR;\n"
    "            instr.srcs[0].reg.immconst_uint[0] = 1;\n"
    "            instr.srcs[0].swizzle_type = VKD3D_SM4_SWIZZLE_NONE;\n"
    "            break;\n"
    "\n"
    "        case HLSL_IR_JUMP_RETURN:\n"
    "            write_sm4_ret(buffer);\n"
    "            return;\n"
    "\n"
    "        default:\n"
    "            FIXME(\"Unhandled jump type %u.\\n\", jump->type);\n"
    "            return;\n"
    "    }\n"
    "\n"
    "    write_sm4_instruction(buffer, &instr);\n"
    "}\n"
    "\n"
    "static void write_sm4_block(struct hlsl_ctx *ctx, struct vkd3d_bytecode_buffer *buffer,\n"
    "        const struct hlsl_block *block)\n"
)
if content.count(old) != 1:
    raise SystemExit(f"unexpected pinned vkd3d source layout: {source}")
content = content.replace(old, new, 1)

old_case = (
    "            case HLSL_IR_LOOP:\n"
    "                write_sm4_loop(ctx, buffer, hlsl_ir_loop(instr));\n"
    "                break;\n"
)
new_case = old_case + (
    "\n"
    "            case HLSL_IR_JUMP:\n"
    "                write_sm4_jump(buffer, hlsl_ir_jump(instr));\n"
    "                break;\n"
)
if content.count(old_case) != 1:
    raise SystemExit(f"unexpected pinned vkd3d jump insertion point: {source}")
source.write_text(content.replace(old_case, new_case, 1))
