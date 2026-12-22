#!/usr/bin/env python3
"""Turn the screencast frames into one captioned MP4."""
import json
import pathlib
import subprocess

REC = pathlib.Path("/tmp/rec")
OUT = pathlib.Path("/workspace/flowfair/docs/media")
OUT.mkdir(parents=True, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def frames_for(part):
    rows = []
    for line in (REC / f"{part}-frames.txt").read_text().splitlines():
        n, at = line.split()
        rows.append((REC / f"{part}-f{int(n):05d}.jpg", float(at)))
    rows.sort(key=lambda r: r[1])
    return rows


def time_map(part):
    """Map real seconds (from the frame log) onto the assembled video timeline."""
    rows = frames_for(part)
    mapping = []
    acc = 0.0
    for i, (path, at) in enumerate(rows):
        nxt = rows[i + 1][1] if i + 1 < len(rows) else at + 1.5
        dur = max(0.08, min(nxt - at, 1.5))
        mapping.append((at, acc))
        acc += dur
    return mapping, acc


def video_time(part, at, mapping):
    """The video time at which the frame showing real time `at` appears."""
    best = 0.0
    for frame_at, vid_at in mapping:
        if frame_at <= at + 0.001:
            best = vid_at
        else:
            break
    return best


def concat_block(part, start_index):
    rows = frames_for(part)
    lines = []
    durations = []
    for i, (path, at) in enumerate(rows):
        nxt = rows[i + 1][1] if i + 1 < len(rows) else at + 1.5
        dur = max(0.08, min(nxt - at, 1.5))
        lines.append(f"file '{path}'")
        lines.append(f"duration {dur:.3f}")
        durations.append(dur)
    return lines, durations, len(rows)


def main():
    marks = {}
    for part in ("a", "b"):
        m = json.loads((REC / f"{part}-marks.json").read_text())
        marks[part] = {entry["label"]: entry["at"] for entry in m}

    lines_a, dur_a, n_a = concat_block("a", 0)
    lines_b, dur_b, n_b = concat_block("b", n_a)
    total_a = sum(dur_a)
    offset_b = total_a

    concat_file = REC / "concat.txt"
    concat_file.write_text("\n".join(lines_a + lines_b) + "\n")

    map_a, dur_a_total = time_map("a")
    map_b, dur_b_total = time_map("b")

    def t(part, label):
        mapping = map_a if part == "a" else map_b
        base = 0.0 if part == "a" else dur_a_total
        return base + video_time(part, marks[part][label], mapping)

    starts = [
        (0.2, "FlowFair: pay for the water that arrives"),
        (t("a", "farmer"), "Book litres, not hours. The credit is held up front."),
        (t("a", "token"), "A one-time token unlocks that pump, for this session only."),
        (t("a", "metering"), "The meter counts litres. Every reading carries an event id."),
        (t("a", "receipt"), "Settled on litres delivered, unused credit returned."),
        (dur_a_total - 0.2, "A second session, this time with a fault."),
        (t("b", "owner"), "Owner dashboard: litres, revenue, faults, the ledger."),
        (t("b", "fault"), "A dry run trips the pump and bills only what flowed."),
        (dur_a_total + dur_b_total - 1.2, "Simulated pump, sensor and faults. Test-credit ledger. No real money."),
    ]
    starts.sort(key=lambda row: row[0])
    total = dur_a_total + dur_b_total
    caps = []
    for i, (start_at, text) in enumerate(starts):
        end_at = starts[i + 1][0] - 0.05 if i + 1 < len(starts) else total + 1.5
        caps.append((max(start_at, 0.0), end_at, text))

    filters = []
    for start, end, text in caps:
        safe = text.replace(":", "\\:").replace("'", "")
        filters.append(
            f"drawtext=fontfile={FONT}:text='{safe}':fontcolor=white:fontsize=27:"
            f"box=1:boxcolor=0x0c2f30@0.82:boxborderw=16:x=(w-text_w)/2:y=h-96:"
            f"enable='between(t,{start:.2f},{end:.2f})'"
        )
    vf = ",".join(filters) + ",format=yuv420p"

    out = OUT / "flowfair-demo.mp4"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-vf", vf, "-r", "12", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-movflags", "+faststart", str(out),
    ]
    subprocess.run(cmd, check=True)
    size = out.stat().st_size
    print(f"wrote {out} ({size/1e6:.1f} MB), part A {total_a:.1f}s, part B {sum(dur_b):.1f}s")


if __name__ == "__main__":
    main()
