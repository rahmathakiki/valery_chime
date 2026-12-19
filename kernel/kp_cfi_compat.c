// SPDX-License-Identifier: GPL-2.0
/*
 * Symbol-only compat for KernelPatch. CONFIG_CFI_CLANG is disabled, so
 * nothing calls these; they exist so KernelPatch can resolve a CFI
 * failure handler via kallsyms. Do not treat as a working CFI runtime.
 */
#include <linux/kernel.h>
#include <linux/types.h>

void __cfi_slowpath(uint64_t id, void *ptr)
{
	pr_err("kp-cfi: slowpath id=%llx ptr=%p\n", (unsigned long long)id, ptr);
}

void __cfi_slowpath_diag(uint64_t id, void *ptr, void *diag)
{
	pr_err("kp-cfi: slowpath_diag id=%llx ptr=%p diag=%p\n",
	       (unsigned long long)id, ptr, diag);
}

void report_cfi_failure(void *regs, unsigned long addr,
			unsigned long *target, unsigned int type)
{
	pr_err("kp-cfi: report_cfi_failure addr=%lx target=%p type=%u\n",
	       addr, target, type);
}
