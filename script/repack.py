#!/usr/bin/env python3
"""Repack an Android boot image (header v1/v2) with a new kernel.

Keeps the stock header, ramdisk, second, recovery_dtbo and dtb sections.
Replaces the kernel (and optionally the dtb section), recomputes sizes,
offsets and the header id (SHA1, same as AOSP mkbootimg), then pads the
output to the stock image size.

Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import struct
import sys

MAGIC = b"ANDROID!"


def align(n, page):
    return (n + page - 1) // page * page


def read_header(data):
    if data[:8] != MAGIC:
        sys.exit("error: stock bukan boot image (magic ANDROID! tidak ada)")
    hver = struct.unpack_from("<I", data, 40)[0]
    page = struct.unpack_from("<I", data, 36)[0]
    if hver not in (1, 2):
        sys.exit(f"error: header_version {hver} belum didukung (hanya 1 dan 2)")
    if page == 0 or page & (page - 1):
        sys.exit(f"error: page_size tidak valid: {page}")
    hdr_size = struct.unpack_from("<I", data, 1644)[0]
    return {
        "hver": hver,
        "page": page,
        "hdr_size": hdr_size or 1660,
    }


def sections(data, h):
    """Return (kernel, ramdisk, second, recovery_dtbo, dtb) as bytes."""
    page = h["page"]
    ksz = struct.unpack_from("<I", data, 8)[0]
    rsz = struct.unpack_from("<I", data, 16)[0]
    ssz = struct.unpack_from("<I", data, 24)[0]
    rec_sz = struct.unpack_from("<I", data, 1632)[0]
    dtb_sz = struct.unpack_from("<I", data, 1648)[0] if h["hver"] >= 2 else 0

    pos = align(h["hdr_size"], page)
    out = []
    for size in (ksz, rsz, ssz, rec_sz, dtb_sz):
        out.append(data[pos:pos + size])
        pos = align(pos + size, page)
    return tuple(out)


def compute_id(kernel, ramdisk, second, rec, dtb, hver):
    h = hashlib.sha1()
    h.update(kernel)
    h.update(struct.pack("<I", len(kernel)))
    h.update(ramdisk)
    h.update(struct.pack("<I", len(ramdisk)))
    h.update(second)
    h.update(struct.pack("<I", len(second)))
    if hver > 0:
        h.update(rec)
        h.update(struct.pack("<I", len(rec)))
        if hver > 1:
            h.update(dtb)
            h.update(struct.pack("<I", len(dtb)))
    return h.digest()


def build(stock_hdr_bytes, h, kernel, ramdisk, second, rec, dtb, page):
    hdr = bytearray(stock_hdr_bytes)
    struct.pack_into("<I", hdr, 8, len(kernel))
    struct.pack_into("<I", hdr, 16, len(ramdisk))
    struct.pack_into("<I", hdr, 24, len(second))
    if h["hver"] >= 1:
        struct.pack_into("<I", hdr, 1632, len(rec))
    if h["hver"] >= 2:
        struct.pack_into("<I", hdr, 1648, len(dtb))

    digest = compute_id(kernel, ramdisk, second, rec, dtb, h["hver"])
    hdr[576:608] = digest + b"\x00" * (32 - len(digest))

    out = bytearray(align(h["hdr_size"], page))
    out[:h["hdr_size"]] = hdr[:h["hdr_size"]]

    rec_off = 0
    for idx, blob in enumerate((kernel, ramdisk, second, rec, dtb)):
        if idx == 3 and h["hver"] >= 1 and blob:
            rec_off = len(out)
        if blob:
            out += blob
            out += b"\x00" * (align(len(blob), page) - len(blob))
    if h["hver"] >= 1:
        struct.pack_into("<Q", out, 1636, rec_off)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stock", required=True, help="boot_stock.img")
    ap.add_argument("--kernel", required=True, help="Image.gz atau Image.gz-dtb")
    ap.add_argument("--dtb", help="opsional: ganti section dtb dengan file ini")
    ap.add_argument("--out", required=True, help="output boot.img")
    ap.add_argument("--no-pad", action="store_true",
                    help="jangan pad ke ukuran stock")
    ap.add_argument("--info", help="opsional: tulis ringkasan ke file .txt")
    args = ap.parse_args()

    with open(args.stock, "rb") as f:
        stock = f.read()
    with open(args.kernel, "rb") as f:
        kernel = f.read()

    h = read_header(stock)
    _, ramdisk, second, rec, dtb = sections(stock, h)

    if args.dtb:
        with open(args.dtb, "rb") as f:
            dtb = f.read()

    hdr_bytes = stock[:h["hdr_size"]]
    img = build(hdr_bytes, h, kernel, ramdisk, second, rec, dtb, h["page"])

    if not args.no_pad and len(img) < len(stock):
        img += b"\x00" * (len(stock) - len(img))
    if len(img) > len(stock) and not args.no_pad:
        print(f"peringatan: hasil {len(img)} byte melebihi stock {len(stock)} byte, tidak dipad")

    with open(args.out, "wb") as f:
        f.write(img)

    print(f"boot.img ditulis: {args.out} ({len(img)} byte)")
    print(f"kernel: {len(kernel)} byte, dtb: {len(dtb)} byte, ramdisk: {len(ramdisk)} byte")

    if args.info:
        cmdline = stock[64:576].split(b"\0")[0].decode(errors="replace")
        lines = [
            "Repack boot.img",
            f"header_version : {h['hver']}",
            f"page_size      : {h['page']}",
            f"stock sha256   : {hashlib.sha256(stock).hexdigest()}",
            f"kernel sha256  : {hashlib.sha256(kernel).hexdigest()} ({os.path.basename(args.kernel)}, {len(kernel)} byte)",
            f"dtb sha256     : {hashlib.sha256(dtb).hexdigest()} ({len(dtb)} byte)",
            f"boot.img sha256: {hashlib.sha256(img).hexdigest()} ({len(img)} byte)",
            f"cmdline        : {cmdline}",
        ]
        with open(args.info, "w") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
