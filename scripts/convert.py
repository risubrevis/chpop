#!/usr/bin/env python3
"""
Convert any GIF into per-frame ASCII art text files + a metadata file
that the Cargo build script (build.rs) auto-discovers.

Automatically detects the background tone:
  • Light background (white/transparent) → invert brightness
    so the background becomes spaces on a dark terminal.
  • Dark background (black) → keep brightness as-is
    so the background becomes spaces on a dark terminal.

Supports transparent GIFs: transparent pixels are rendered as spaces.

Usage:
    python3 convert.py <gif_path> <output_dir> [--cols N] [--invert|--no-invert]

Example:
    python3 scripts/convert.py assets/beer/beer.gif assets/beer/
    python3 scripts/convert.py assets/beer/beer.gif assets/beer/ --cols 60
"""

import argparse
import json
import os
import subprocess
import sys

# ── ASCII brightness ramp ─────────────────────────────────────────────
# Ordered from lightest (space) to densest ($).
# For dark backgrounds:  dark pixel → low index → space (invisible).
# For light backgrounds: dark pixel → high index → dense  (visible),
#                        after inversion.
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

ALPHA_THRESHOLD = 128  # Pixels with alpha below this are treated as transparent


def brightness_to_char(b: int, invert: bool) -> str:
    """Map 0-255 brightness to an ASCII character."""
    if invert:
        b = 255 - b
    idx = min(int(b * len(RAMP) / 256), len(RAMP) - 1)
    return RAMP[idx]


def rgba_to_char(r: int, g: int, b: int, a: int, invert: bool) -> str:
    """Convert RGBA pixel to ASCII char. Transparent pixels become spaces."""
    if a < ALPHA_THRESHOLD:
        return " "
    gray = round(0.299 * r + 0.587 * g + 0.114 * b)
    return brightness_to_char(gray, invert)


def detect_invert(frame_data: bytes, cols: int, rows: int) -> bool:
    """Sample corner pixels to decide whether to invert.

    Returns True if the background is light (invert → bg becomes spaces).
    Returns False if the background is dark (keep → bg becomes spaces).
    """
    # Sample a 5-pixel border around the frame edges
    samples = []
    for row in range(rows):
        for col in range(cols):
            # Only sample border pixels (top/bottom 2 rows, left/right 2 cols)
            if row < 2 or row >= rows - 2 or col < 2 or col >= cols - 2:
                off = (row * cols + col) * 4
                r, g, b, a = (
                    frame_data[off],
                    frame_data[off + 1],
                    frame_data[off + 2],
                    frame_data[off + 3],
                )
                if a >= ALPHA_THRESHOLD:  # Only count opaque pixels
                    gray = round(0.299 * r + 0.587 * g + 0.114 * b)
                    samples.append(gray)

    if not samples:
        return True  # Default to invert (light background convention)

    avg = sum(samples) / len(samples)
    # If average border brightness is high → light background → invert
    # If average border brightness is low  → dark background  → don't invert
    return avg >= 128


# ── ffprobe helpers ────────────────────────────────────────────────────


def probe_int(gif_path: str, field: str) -> int:
    """Query a single integer stream field from a GIF via ffprobe."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            f"stream={field}",
            "-of",
            "csv=p=0",
            gif_path,
        ],
        capture_output=True,
        text=True,
    )
    return int(result.stdout.strip())


def probe_fps(gif_path: str) -> float:
    """Return the frame rate as a float (parses fractions like '25/2')."""
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=r_frame_rate",
            "-of",
            "csv=p=0",
            gif_path,
        ],
        capture_output=True,
        text=True,
    )
    raw = result.stdout.strip()
    if "/" in raw:
        num, den = raw.split("/", 1)
        return float(num) / float(den)
    return float(raw)


# ── Main conversion ────────────────────────────────────────────────────


def convert(gif_path: str, out_dir: str, cols: int, invert: bool | None) -> dict:
    """Convert a GIF to ASCII frames + metadata.  Returns the metadata dict."""
    if not os.path.isfile(gif_path):
        print(f"Error: {gif_path} not found", file=sys.stderr)
        sys.exit(1)

    # ── Auto-detect GIF properties ──────────────────────────────────
    width = probe_int(gif_path, "width")
    height = probe_int(gif_path, "height")
    nb_frames = probe_int(gif_path, "nb_frames")
    fps = probe_fps(gif_path)

    rows = max(1, round(height * cols / width / 2))
    fps_ms = round(1000 / fps) if fps > 0 else 100

    anim_name = os.path.basename(os.path.normpath(out_dir))

    print(f"GIF      : {gif_path}")
    print(f"Size     : {width}×{height} px  →  {cols}×{rows} chars")
    print(f"Frames   : {nb_frames}")
    print(f"FPS      : {fps:.2f}  ({fps_ms} ms/frame)")

    # ── Extract all frames as raw RGBA ────────────────────────────
    result = subprocess.run(
        [
            "ffmpeg",
            "-i",
            gif_path,
            "-vf",
            f"scale={cols}:{rows}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "pipe:1",
        ],
        capture_output=True,
    )

    frame_size = cols * rows * 4
    total = len(result.stdout)
    if total < frame_size:
        print(f"Error: got {total} bytes, need at least {frame_size}", file=sys.stderr)
        sys.exit(1)

    extracted = total // frame_size
    if extracted < nb_frames:
        print(
            f"Warning: expected {nb_frames} frames, extracted {extracted}",
            file=sys.stderr,
        )
    nb_frames = min(nb_frames, extracted)

    # ── Auto-detect invert if not specified ───────────────────────
    if invert is None:
        invert = detect_invert(result.stdout[:frame_size], cols, rows)
    mode = "inverted (light bg)" if invert else "direct (dark bg)"
    print(f"Invert   : {mode}")

    # ── Convert each frame to ASCII ────────────────────────────────
    os.makedirs(out_dir, exist_ok=True)

    for fname in os.listdir(out_dir):
        if fname.startswith("frame_") and fname.endswith(".txt"):
            os.remove(os.path.join(out_dir, fname))

    print(f"Converting {nb_frames} frames …")

    for i in range(nb_frames):
        offset = i * frame_size
        frame_data = result.stdout[offset : offset + frame_size]

        lines = []
        for row in range(rows):
            start = row * cols * 4
            line = "".join(
                rgba_to_char(
                    frame_data[start + col * 4],
                    frame_data[start + col * 4 + 1],
                    frame_data[start + col * 4 + 2],
                    frame_data[start + col * 4 + 3],
                    invert,
                )
                for col in range(cols)
            ).rstrip()
            lines.append(line)

        while lines and not lines[-1].strip():
            lines.pop()

        fname = f"frame_{i + 1:03d}.txt"
        with open(os.path.join(out_dir, fname), "w") as f:
            f.write("\n".join(lines) + "\n")

    # ── Write metadata for build.rs ────────────────────────────────
    meta = {
        "name": anim_name,
        "fps_ms": fps_ms,
        "cols": cols,
        "rows": rows,
        "frames": nb_frames,
    }
    meta_path = os.path.join(out_dir, "anim.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")

    print(f"Done — {nb_frames} frames + anim.json → {out_dir}/")
    return meta


def main():
    parser = argparse.ArgumentParser(
        description="Convert a GIF into ASCII art frame files + metadata."
    )
    parser.add_argument("gif", help="Path to the source GIF file")
    parser.add_argument("outdir", help="Output directory (e.g. assets/beer/)")
    parser.add_argument(
        "--cols",
        type=int,
        default=70,
        help="ASCII art width in columns (default: 70).",
    )
    inv = parser.add_mutually_exclusive_group()
    inv.add_argument(
        "--invert",
        action="store_true",
        default=None,
        help="Force brightness inversion (for light-background GIFs).",
    )
    inv.add_argument(
        "--no-invert",
        action="store_true",
        default=None,
        help="Force no inversion (for dark-background GIFs).",
    )
    args = parser.parse_args()

    if args.no_invert:
        invert = False
    elif args.invert:
        invert = True
    else:
        invert = None  # auto-detect

    convert(args.gif, args.outdir, args.cols, invert)


if __name__ == "__main__":
    main()
