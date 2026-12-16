# valery_chime

Linux kernel untuk Xiaomi chime (Qualcomm SM6115, arm64).

Source: branch android16 dari https://github.com/frstprjkt/valeryn_xiaomi_sm6115

Defconfig: bengal-perf_defconfig
Lisensi: GPL-2.0

## Build

    make O=out LLVM=1 LLVM_IAS=1 ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- bengal-perf_defconfig
    make O=out LLVM=1 LLVM_IAS=1 ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc)

Hasil: out/arch/arm64/boot/

## CI

Workflow di .github/workflows/build.yml, artifact: kernel-valery-chime.

## Status

Belum diuji di perangkat nyata.
