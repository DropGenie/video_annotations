"""
Sample droplet tracker for digital microfluidics (grayscale, ring-only droplets).

Pipeline
  1. Crop each chip (fixed ROIs, overlay text excluded)
  2. Average frames in blocks (~1 step each) to cut noise
  3. Edge-energy map (high-pass -> Sobel magnitude)
  4. Background = low percentile of edge energy over sampled blocks
  5. Evidence = edges ADDED relative to background
  6. Threshold -> dilate -> contours -> fitEllipse
  7. Greedy nearest-neighbour tracking, CSV + annotated video out

Usage
  python track_droplets.py video.mp4 --preview            # check ROIs first
  python track_droplets.py video.mp4 --frames-per-step 7
"""

import argparse, csv, os
import cv2
import numpy as np

# (x0, y0, x1, y1) in full-res pixels, estimated from a 2346x1568 frame.
# ADJUST these after running --preview.
CHIP_ROIS = {
    "T1": (375, 190, 780, 790),
    "T2": (845, 195, 1170, 795),
    "T3": (1205, 200, 1535, 800),
    "T4": (1600, 210, 2005, 810),
    "B1": (365, 900, 770, 1470),
    "B2": (830, 910, 1160, 1470),
    "B3": (1195, 915, 1530, 1470),
    "B4": (1590, 920, 2000, 1470),
}


def edge_energy(gray, sigma_bg=12, sigma_dn=1.5):
    g = gray.astype(np.float32)
    hp = g - cv2.GaussianBlur(g, (0, 0), sigma_bg)  # remove glare/shading
    hp = cv2.GaussianBlur(hp, (0, 0), sigma_dn)  # denoise
    gx = cv2.Sobel(hp, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(hp, cv2.CV_32F, 0, 1)
    return cv2.magnitude(gx, gy)


def read_block(cap, start, n):
    """Mean grayscale image of n consecutive frames starting at `start`."""
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    acc, cnt = None, 0
    for _ in range(n):
        ok, f = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
        acc = g if acc is None else acc + g
        cnt += 1
    return None if cnt == 0 else acc / cnt


def crop(img, roi):
    x0, y0, x1, y1 = roi
    return img[y0:y1, x0:x1]


def build_background(cap, n_frames, fps_block, n_samples, percentile):
    n_blocks = n_frames // fps_block
    idx = np.linspace(0, n_blocks - 1, min(n_samples, n_blocks)).astype(int)
    stacks = {k: [] for k in CHIP_ROIS}
    for i, b in enumerate(idx):
        img = read_block(cap, int(b) * fps_block, fps_block)
        if img is None:
            continue
        for k, roi in CHIP_ROIS.items():
            stacks[k].append(edge_energy(crop(img, roi)))
        print(f"\rbackground: {i + 1}/{len(idx)}", end="")
    print()
    return {
        k: np.percentile(np.stack(v), percentile, axis=0) for k, v in stacks.items()
    }


def detect(gray_crop, bg_edge, k_sigma, min_abs, min_area, max_area):
    ev = np.clip(edge_energy(gray_crop) - bg_edge, 0, None)
    ev = cv2.GaussianBlur(ev, (0, 0), 2)
    thr = max(ev.mean() + k_sigma * ev.std(), min_abs)
    mask = (ev > thr).astype(np.uint8) * 255
    mask = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    mask = cv2.morphologyEx(
        mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    )
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cnts:
        area = cv2.contourArea(c)
        if len(c) < 5 or not (min_area < area < max_area):
            continue
        (cx, cy), (a, b), ang = cv2.fitEllipse(c)
        out.append((cx, cy, a, b, ang))
    return out, ev


class Tracker:
    """Greedy nearest-neighbour; keeps a track alive for `max_missed` steps."""

    def __init__(self, max_dist=120, max_missed=5):
        self.tracks, self.next_id = {}, 0
        self.max_dist, self.max_missed = max_dist, max_missed

    def update(self, dets):
        assigned = {}
        free = list(range(len(dets)))
        for tid, t in sorted(self.tracks.items()):
            if not free:
                break
            d = [
                np.hypot(dets[i][0] - t["pos"][0], dets[i][1] - t["pos"][1])
                for i in free
            ]
            j = int(np.argmin(d))
            if d[j] < self.max_dist:
                i = free.pop(j)
                assigned[tid] = dets[i]
        for tid in list(self.tracks):
            if tid in assigned:
                self.tracks[tid].update(pos=assigned[tid][:2], missed=0)
            else:
                self.tracks[tid]["missed"] += 1
                if self.tracks[tid]["missed"] > self.max_missed:
                    del self.tracks[tid]
        for i in free:
            self.tracks[self.next_id] = {"pos": dets[i][:2], "missed": 0}
            assigned[self.next_id] = dets[i]
            self.next_id += 1
        return assigned


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="out")
    ap.add_argument("--frames-per-step", type=int, default=7)
    ap.add_argument("--bg-samples", type=int, default=80)
    ap.add_argument("--bg-percentile", type=float, default=15)
    ap.add_argument("--k-sigma", type=float, default=3.0)
    ap.add_argument("--min-abs", type=float, default=4.0)
    ap.add_argument("--min-area", type=float, default=1500)
    ap.add_argument("--max-area", type=float, default=40000)
    ap.add_argument("--preview", action="store_true", help="save ROI preview and exit")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    cap = cv2.VideoCapture(args.video)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ok, first = cap.read()
    if not ok:
        raise SystemExit("cannot read video")
    H, W = first.shape[:2]

    if args.preview:
        vis = first.copy()
        for k, (x0, y0, x1, y1) in CHIP_ROIS.items():
            cv2.rectangle(vis, (x0, y0), (x1, y1), (0, 255, 0), 3)
            cv2.putText(
                vis,
                k,
                (x0 + 10, y0 + 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.2,
                (0, 255, 0),
                3,
            )
        cv2.imwrite(os.path.join(args.out, "roi_preview.png"), vis)
        print("wrote roi_preview.png - adjust CHIP_ROIS if needed")
        return

    n = args.frames_per_step
    bg = build_background(cap, n_frames, n, args.bg_samples, args.bg_percentile)

    writer = cv2.VideoWriter(
        os.path.join(args.out, "annotated.mp4"),
        cv2.VideoWriter_fourcc(*"mp4v"),
        5,
        (W, H),
    )
    trackers = {k: Tracker() for k in CHIP_ROIS}
    csv_f = open(os.path.join(args.out, "tracks.csv"), "w", newline="")
    cw = csv.writer(csv_f)
    cw.writerow(["step", "chip", "track_id", "cx", "cy", "major", "minor", "angle"])

    n_blocks = n_frames // n
    for step in range(n_blocks):
        if step > 200:
            break
        img = read_block(cap, step * n, n)
        if img is None:
            break
        vis = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        for k, roi in CHIP_ROIS.items():
            dets, ev = detect(
                crop(img, roi),
                bg[k],
                args.k_sigma,
                args.min_abs,
                args.min_area,
                args.max_area,
            )
            assigned = trackers[k].update(dets)
            x0, y0 = roi[0], roi[1]
            for tid, (cx, cy, a, b, ang) in assigned.items():
                cw.writerow(
                    [
                        step,
                        k,
                        tid,
                        round(cx + x0, 1),
                        round(cy + y0, 1),
                        round(max(a, b), 1),
                        round(min(a, b), 1),
                        round(ang, 1),
                    ]
                )
                cv2.ellipse(vis, ((cx + x0, cy + y0), (a, b), ang), (0, 0, 255), 3)
                cv2.putText(
                    vis,
                    str(tid),
                    (int(cx + x0), int(cy + y0)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.0,
                    (0, 255, 255),
                    2,
                )
            if step % 50 == 0:  # debug: look at the evidence map
                dbg = np.clip(ev / (ev.max() + 1e-6) * 255, 0, 255).astype(np.uint8)
                cv2.imwrite(os.path.join(args.out, f"evidence_{k}_{step:04d}.png"), dbg)
        writer.write(vis)
        print(f"\rstep {step + 1}/{n_blocks}", end="")
    print()
    writer.release()
    csv_f.close()
    print(f"done -> {args.out}/tracks.csv, annotated.mp4")


if __name__ == "__main__":
    main()
