"""Compare frame counts, SHA-256, and dHash with KITTI drive IDs."""
import csv
import hashlib
from itertools import combinations, product
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from fetch_data import DRIVES, FRAME_COUNT, ROOT, source_url

OUT = ROOT / 'results'
THRESHOLD = 8
TARGET_DRIVES = 3
# Visual audit of the selected clips. "dry" means no visible rain or wet road.
CONDITIONS = dict.fromkeys(DRIVES, ('day', 'dry'))


def dhash(image):
    values = list(image.convert('L').resize((9, 8), Image.Resampling.LANCZOS).get_flattened_data())
    return sum(
        (values[row * 9 + col + 1] > values[row * 9 + col]) << (row * 8 + col)
        for row in range(8) for col in range(8)
    )


def write_csv(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load_samples():
    rows = []
    for drive in DRIVES:
        for frame in range(FRAME_COUNT):
            name = f'{frame:010d}.png'
            path = ROOT / 'data' / drive / name
            with Image.open(path) as image:
                code = dhash(image)
            time, weather = CONDITIONS[drive]
            rows.append(dict(id=f'{drive}/{name}', drive=drive, frame=frame, time=time,
                             weather=weather, sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             dhash=f'{code:016x}', source_zip=source_url(drive),
                             zip_member=f'2011_09_26/2011_09_26_drive_{drive}_sync/image_02/data/{name}',
                             license='CC BY-NC-SA 3.0', split='audit'))
    return rows


def distance(left, right):
    return (int(left['dhash'], 16) ^ int(right['dhash'], 16)).bit_count()


def group_by_representative(rows):
    """Keep the first representative per group and compare new frames against it."""
    representatives = []
    assignments = []
    for row in rows:
        eligible = [rep for rep in representatives
                    if (rep['time'], rep['weather']) == (row['time'], row['weather'])]
        nearest = min(eligible, key=lambda rep: distance(rep, row), default=None)
        if nearest is None or distance(nearest, row) > THRESHOLD:
            nearest = row
            representatives.append(row)
        assignments.append(dict(id=row['id'], representative=nearest['id'],
                                distance=distance(nearest, row),
                                same_drive=row['drive'] == nearest['drive']))
    return representatives, assignments


def pair_sheet(examples):
    width, height = 1160, 222
    sheet = Image.new('RGB', (width, height * len(examples) + 58), '#f4f7fa')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=16)
    for index, (label, left, right) in enumerate(examples):
        y = index * height
        draw.text((16, y + 10), f'{label} | Hamming = {distance(left, right)} / 64',
                  fill='#172641', font=font)
        for x, row in ((16, left), (588, right)):
            with Image.open(ROOT / 'data' / row['id']) as image:
                image.thumbnail((552, 160))
                sheet.paste(image, (x, y + 42))
            draw.text((x, y + 200), row['id'], fill='#172641', font=small)
    draw.text((16, height * len(examples) + 12),
              'KITTI Vision Benchmark Suite (Geiger et al.) | resized and annotated | CC BY-NC-SA 3.0',
              fill='#172641', font=small)
    sheet.save(OUT / 'examples.jpg', quality=93)


def main():
    OUT.mkdir(exist_ok=True)
    rows = load_samples()
    representatives, assignments = group_by_representative(rows)
    pairs = list(combinations(rows, 2))
    same = [(a, b) for a, b in pairs if a['drive'] == b['drive']]
    different = [(a, b) for a, b in pairs if a['drive'] != b['drive']]
    consecutive = [(a, b) for a, b in same if b['frame'] - a['frame'] == 1]
    accepted = [(a, b) for a, b in consecutive if distance(a, b) <= THRESHOLD]
    rejected = [(a, b) for a, b in consecutive if distance(a, b) > THRESHOLD]
    collisions = [(a, b) for a, b in different if distance(a, b) <= THRESHOLD]
    examples = [('Accepted consecutive pair', *min(accepted, key=lambda p: distance(*p)))]
    if rejected:
        examples.append(('Missed consecutive pair', *max(rejected, key=lambda p: distance(*p))))
    if collisions:
        examples.append(('Cross-drive pair flagged by dHash', *min(collisions, key=lambda p: distance(*p))))
    else:
        examples.append(("Closest cross-drive pair (threshold stress test)",
                         *min(different, key=lambda p: distance(*p))))
    cells = []
    for time, weather in product(('day', 'night'), ('dry', 'rain')):
        members = [row for row in rows if (row['time'], row['weather']) == (time, weather)]
        drives = len({row['drive'] for row in members})
        cells.append(dict(time=time, weather=weather, frames=len(members),
                          unique_sha256=len({row['sha256'] for row in members}),
                          dhash_groups=sum((rep['time'], rep['weather']) == (time, weather)
                                           for rep in representatives),
                          drives=drives, target_drives=TARGET_DRIVES,
                          gap=max(0, TARGET_DRIVES-drives)))
    metrics = [dict(metric='consecutive_flagged', count=len(accepted), total=len(consecutive)),
               dict(metric='cross_drive_flagged', count=len(collisions), total=len(different)),
               dict(metric='cross_drive_group_assignments',
                    count=sum(not x['same_drive'] for x in assignments),
                    total=len(rows)-len(representatives))]
    cross_min = min(distance(a, b) for a, b in different)
    write_csv('thresholds.csv', [
        dict(threshold=cutoff,
             consecutive_flagged=sum(distance(a, b) <= cutoff for a, b in consecutive),
             consecutive_total=len(consecutive),
             cross_drive_flagged=sum(distance(a, b) <= cutoff for a, b in different),
             cross_drive_total=len(different))
        for cutoff in sorted({4, THRESHOLD, 12, 16, cross_min})
    ])
    write_csv('manifest.csv', rows)
    write_csv('coverage.csv', cells)
    write_csv('assignments.csv', assignments)
    write_csv('pair_metrics.csv', metrics)
    write_csv('examples.csv', [dict(example=label, left=a['id'], right=b['id'],
                                    distance=distance(a, b)) for label, a, b in examples])
    pair_sheet(examples)
    for row in cells + metrics:
        print(row)


if __name__ == '__main__':
    main()
