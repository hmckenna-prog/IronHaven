"""Keying, baked-shadow removal and cell finding for the IronHaven sheets.

The nine sheets came out of JPEG originals, so the flat #FF00FF alpha key has a
1-2px chroma fringe around every sprite. An exact == #FF00FF match leaves pink
halos on grass, so everything here keys by a chroma predicate instead and then
erodes the resulting alpha edge by 1px.

Shared by tools/slice_sheets.py and the verification tools.
"""
import numpy as np
from PIL import Image

# The tolerance predicate from the prompt: magenta-ish means both red and blue
# channels are high and green sits well below both. This deliberately also
# catches the baked purple drop-shadow ellipses under most sprites, and the
# thin dark-magenta grid lines between cells, which is what we want - all three
# are background.
KEY_R_MIN = 110
KEY_B_MIN = 110
KEY_G_MARGIN = 35


def key_mask(rgb):
    """True where the pixel is background (key colour, its fringe, or a baked
    shadow). `rgb` is an int16 HxWx3 array."""
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return (r > KEY_R_MIN) & (b > KEY_B_MIN) & (g < r - KEY_G_MARGIN) & (g < b - KEY_G_MARGIN)


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def _shift(m, dy, dx):
    """Shift a boolean mask, filling the vacated edge with True (background)."""
    out = np.ones_like(m)
    h, w = m.shape
    ys = slice(max(0, dy), h + min(0, dy))
    xs = slice(max(0, dx), w + min(0, dx))
    yd = slice(max(0, -dy), h + min(0, -dy))
    xd = slice(max(0, -dx), w + min(0, -dx))
    out[yd, xd] = m[ys, xs]
    return out


def erode_alpha(bg, passes=1):
    """Grow the background mask by `passes` pixels, i.e. erode the sprite alpha.
    Kills the JPEG chroma fringe that survives the tolerance key."""
    for _ in range(passes):
        grown = bg.copy()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            grown |= _shift(bg, dy, dx)
        bg = grown
    return bg


def _thin_runs(idx, max_thickness):
    """Keep only indices that belong to a consecutive run no thicker than
    `max_thickness`."""
    keep = []
    run = []
    for i in list(idx) + [None]:
        if run and i is not None and i == run[-1] + 1:
            run.append(i)
            continue
        if run and len(run) <= max_thickness:
            keep.extend(run)
        run = [] if i is None else [i]
    return keep


def gridline_mask(rgb, bg, dark_max=130, span=0.90, max_thickness=4):
    """Rows/columns that are a thin dark line right across the sheet: the grid
    some sheets use instead of a magenta gutter.

    The thickness limit is load-bearing. Without it this also catches any dark
    band that happens to run the full width or height of a sheet - the demon
    door's dark arch interior is a 40px-wide column of near-black, and the dojo
    hall's roof is a 23px-tall row - and blanking those erases half the sprite.
    A real grid line is one to three pixels.
    """
    darkish = rgb.max(axis=2) < dark_max
    cand = darkish & (~bg)
    out = np.zeros(bg.shape, dtype=bool)
    rows = _thin_runs(np.where(cand.mean(axis=1) > span)[0], max_thickness)
    cols = _thin_runs(np.where(cand.mean(axis=0) > span)[0], max_thickness)
    if rows:
        out[rows, :] = True
    if cols:
        out[:, cols] = True
    return out


def background(path, erode=1):
    """Full background mask for a sheet: key colour + fringe + baked shadows +
    grid lines, with the sprite alpha eroded by `erode` pixels."""
    rgb = load_rgb(path)
    bg = key_mask(rgb)
    bg = bg | gridline_mask(rgb, bg)
    if erode:
        bg = erode_alpha(bg, erode)
    return rgb, bg


# ---------------------------------------------------------------------------
# cell finding
# ---------------------------------------------------------------------------

def components(fg, min_area=40):
    """8-connected component labelling over the foreground mask, iterative so
    it cannot blow the recursion limit on a 1024x1024 sheet. Returns a list of
    (y0, x0, y1, x1, area) bounding boxes."""
    h, w = fg.shape
    seen = np.zeros((h, w), dtype=bool)
    boxes = []
    ys, xs = np.nonzero(fg)
    for sy, sx in zip(ys, xs):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        y0 = y1 = sy
        x0 = x1 = sx
        area = 0
        while stack:
            cy, cx = stack.pop()
            area += 1
            if cy < y0:
                y0 = cy
            if cy > y1:
                y1 = cy
            if cx < x0:
                x0 = cx
            if cx > x1:
                x1 = cx
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if area >= min_area:
            boxes.append([y0, x0, y1, x1, area])
    return boxes


def _touch(a, b, pad):
    return not (a[3] + pad < b[1] or b[3] + pad < a[1] or
                a[2] + pad < b[0] or b[2] + pad < a[0])


def merge_boxes(boxes, pad=6):
    """Union boxes that overlap or sit within `pad` pixels of each other, so a
    sprite split into pieces by an internal gap - a staff crystal clear of the
    hand, sparks, a dropped shadow gap - comes back as one cell."""
    boxes = [list(b) for b in boxes]
    changed = True
    while changed:
        changed = False
        out = []
        while boxes:
            cur = boxes.pop()
            grew = True
            while grew:
                grew = False
                rest = []
                for b in boxes:
                    if _touch(cur, b, pad):
                        cur = [min(cur[0], b[0]), min(cur[1], b[1]),
                               max(cur[2], b[2]), max(cur[3], b[3]), cur[4] + b[4]]
                        grew = True
                        changed = True
                    else:
                        rest.append(b)
                boxes = rest
            out.append(cur)
        boxes = out
    return boxes


def rows_of(boxes, overlap=0.35):
    """Cluster cells into rows by vertical overlap, then sort each row left to
    right. Handles sheets whose last row has a different cell count (the
    villagers' 6 children) without being told the grid up front."""
    boxes = sorted(boxes, key=lambda b: (b[0], b[1]))
    rows = []
    for b in boxes:
        h = b[2] - b[0] + 1
        placed = False
        for row in rows:
            ry0 = min(x[0] for x in row)
            ry1 = max(x[2] for x in row)
            inter = min(ry1, b[2]) - max(ry0, b[0]) + 1
            if inter > 0 and inter >= overlap * min(h, ry1 - ry0 + 1):
                row.append(b)
                placed = True
                break
        if not placed:
            rows.append([b])
    rows.sort(key=lambda r: min(x[0] for x in r))
    for row in rows:
        row.sort(key=lambda b: b[1])
    return rows


# ---------------------------------------------------------------------------
# isolating a subject painted on an opaque background
# ---------------------------------------------------------------------------

def isolate_subject(rgb, y0, x0, y1, x1, wall_max=90, min_area=200):
    """Lift the main subject out of a cell that was painted on an opaque
    background, using its own outline rather than its colour.

    The fauna sheet's pond fish is the case this exists for: it is a little
    underwater diorama - one big fish on flat blue water with weeds, bubbles and
    a second small fish - and the fish is almost exactly the same hue as the
    water behind it, so any colour key either keeps the water or eats the fish.

    What works instead: these sprites all carry a closed dark outline. Flood fill
    inward from the cell border, treating outline pixels as walls; everything the
    fill reaches is background. What survives is the outline plus whatever it
    encloses - the fish, and also the weeds and bubbles - so keep only the largest
    connected piece and drop the rest.

    Returns a boolean keep-mask for the cell region, or None if it found nothing.
    """
    sub = rgb[y0:y1 + 1, x0:x1 + 1]
    h, w = sub.shape[0], sub.shape[1]
    wall = sub.max(axis=2) < wall_max

    # flood fill from the border across everything that is not wall
    outside = np.zeros((h, w), dtype=bool)
    stack = []
    for x in range(w):
        for y in (0, h - 1):
            if not wall[y, x] and not outside[y, x]:
                outside[y, x] = True
                stack.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not wall[y, x] and not outside[y, x]:
                outside[y, x] = True
                stack.append((y, x))
    while stack:
        cy, cx = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not wall[ny, nx] \
                    and not outside[ny, nx]:
                outside[ny, nx] = True
                stack.append((ny, nx))

    candidate = ~outside
    if not candidate.any():
        return None
    boxes = components(candidate, min_area=min_area)
    if not boxes:
        return None
    # largest by area
    boxes.sort(key=lambda b: -b[4])
    by0, bx0, by1, bx1 = boxes[0][0], boxes[0][1], boxes[0][2], boxes[0][3]

    # re-label just that box so we keep only its own pixels, not the whole rect
    keep = np.zeros((h, w), dtype=bool)
    region = candidate[by0:by1 + 1, bx0:bx1 + 1]
    seen = np.zeros_like(region)
    ys, xs = np.nonzero(region)
    # seed from the largest component's own pixels: walk it again
    start = (int(ys[0]), int(xs[0]))
    st = [start]
    seen[start] = True
    while st:
        cy, cx = st.pop()
        keep[by0 + cy, bx0 + cx] = True
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < region.shape[0] and 0 <= nx < region.shape[1] \
                        and region[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    st.append((ny, nx))
    return keep if keep.any() else None
