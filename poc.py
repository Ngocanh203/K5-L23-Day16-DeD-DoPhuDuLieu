"""Compare frame counts, SHA-256, and dHash with source recording IDs."""
import csv
import hashlib
from itertools import combinations, product

from PIL import Image, ImageDraw, ImageFont

from bdd100k_data import (CAPTURE_METADATA_URL, FIRST_FRAME, FRAME_STEP, LICENSE,
                          label_url, load_clips, video_url)
from fetch_data import DRIVES, FRAME_COUNT, ROOT, source_url

OUT = ROOT / 'results'
THRESHOLD = 8
TARGET_DRIVES = 3


def dhash(image):
    values = list(image.convert('L').resize((9, 8), Image.Resampling.LANCZOS).get_flattened_data())
    return sum(
        (values[row * 9 + col + 1] > values[row * 9 + col]) << (row * 8 + col)
        for row in range(8) for col in range(8)
    )


def write_csv(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def load_samples():
    rows = []
    for drive in DRIVES:
        for frame in range(FRAME_COUNT):
            name = f'{frame:010d}.png'
            rows.append(dict(id=f'{drive}/{name}', drive=drive, frame=frame, time='day', weather='dry',
                             source_zip=source_url(drive),
                             zip_member=f'2011_09_26/2011_09_26_drive_{drive}_sync/image_02/data/{name}',
                             license='CC BY-NC-SA 3.0', split='audit', dataset='KITTI', clip=drive,
                             source_frame=frame, label_url='', capture_metadata_url='',
                             capture_metadata_member=''))
    for clip in load_clips():
        clip_id = clip['clip_id']
        time = {'daytime': 'day', 'night': 'night'}[clip['timeofday']]
        weather = {'rainy': 'rain', 'clear': 'dry'}[clip['weather']]
        for frame in range(FRAME_COUNT):
            rows.append(dict(id=f'bdd100k/{clip_id}/{frame:010d}.png', drive=clip['ride_id'], frame=frame,
                             time=time, weather=weather, source_zip=video_url(clip), clip=clip_id,
                             zip_member=clip['member'], license=LICENSE, split='audit', dataset='BDD100K',
                             source_frame=FIRST_FRAME + frame * FRAME_STEP, label_url=label_url(clip),
                             capture_metadata_url=CAPTURE_METADATA_URL,
                             capture_metadata_member=f'100k/val/{clip_id}.json'))
    for row in rows:
        path = ROOT / 'data' / row['id']
        with Image.open(path) as image:
            row['dhash'] = f'{dhash(image):016x}'
        row['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rows


def distance(left, right):
    return (int(left['dhash'], 16) ^ int(right['dhash'], 16)).bit_count()


def condition(row):
    return row['time'], row['weather']


def group_by_representative(rows):
    """Keep the first representative per group and compare new frames against it."""
    representatives = []
    assignments = []
    for row in rows:
        eligible = [rep for rep in representatives if condition(rep) == condition(row)]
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


def select_examples(consecutive, different):
    accepted = [(a, b) for a, b in consecutive if distance(a, b) <= THRESHOLD]
    rejected = [(a, b) for a, b in consecutive if distance(a, b) > THRESHOLD]
    collisions = [(a, b) for a, b in different if distance(a, b) <= THRESHOLD]
    examples = []
    if accepted:
        examples.append(('Accepted consecutive pair', *min(accepted, key=lambda p: distance(*p))))
    if rejected:
        examples.append(('Missed consecutive pair', *max(rejected, key=lambda p: distance(*p))))
    if collisions:
        examples.append(('Cross-drive pair flagged by dHash', *min(collisions, key=lambda p: distance(*p))))
    else:
        examples.append(("Closest cross-drive pair (threshold stress test)",
                         *min(different, key=lambda p: distance(*p))))
    return examples


def supplemental_sheet(rows):
    samples = [row for row in rows if row['dataset'] == 'BDD100K' and row['frame'] == 10]
    cell_width, cell_height = 384, 230
    footer_y = (len(samples) + 2) // 3 * cell_height
    sheet = Image.new('RGB', (3 * cell_width + 16, footer_y + 61), '#f4f7fa')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for index, row in enumerate(samples):
        x = 12 + index % 3 * cell_width
        y = 12 + index // 3 * cell_height
        with Image.open(ROOT / 'data' / row['id']) as image:
            image.thumbnail((368, 198))
            sheet.paste(image, (x, y + 22))
        draw.text((x, y), f"{row['time']}/{row['weather']} | {row['clip']} | frame {row['source_frame']}",
                  fill='#172641', font=font)
    draw.text((12, footer_y + 10),
              'BDD100K (Yu et al.) | resized and annotated | Copyright 2018 The Regents of the University of California',
              fill='#172641', font=font)
    draw.text((12, footer_y + 32), 'BDD100K Data License: see BDD100K_LICENSE.rst in the project.',
              fill='#172641', font=font)
    sheet.save(OUT / 'supplemental_examples.jpg', quality=93)


def main():
    OUT.mkdir(exist_ok=True)
    rows = load_samples()
    representatives, assignments = group_by_representative(rows)
    consecutive = []
    different = []
    for left, right in combinations(rows, 2):
        if condition(left) != condition(right):
            continue
        if left['drive'] != right['drive']:
            different.append((left, right))
        elif left['clip'] == right['clip'] and right['frame'] - left['frame'] == 1:
            consecutive.append((left, right))
    # Keep the documented KITTI pairs for the baseline demonstration.
    examples = select_examples([pair for pair in consecutive if pair[0]['dataset'] == 'KITTI'],
                               [pair for pair in different if pair[0]['dataset'] == pair[1]['dataset'] == 'KITTI'])
    cells = []
    for time, weather in product(('day', 'night'), ('dry', 'rain')):
        members = [row for row in rows if condition(row) == (time, weather)]
        drives = len({row['drive'] for row in members})
        cells.append(dict(time=time, weather=weather, frames=len(members),
                          unique_sha256=len({row['sha256'] for row in members}),
                          dhash_groups=sum(condition(rep) == (time, weather) for rep in representatives),
                          drives=drives, target_drives=TARGET_DRIVES,
                          gap=max(0, TARGET_DRIVES-drives)))
    consecutive_distances = [distance(a, b) for a, b in consecutive]
    cross_distances = [distance(a, b) for a, b in different]
    metrics = [dict(metric='consecutive_flagged', count=sum(d <= THRESHOLD for d in consecutive_distances),
                    total=len(consecutive)),
               dict(metric='cross_drive_flagged', count=sum(d <= THRESHOLD for d in cross_distances),
                    total=len(different)),
               dict(metric='cross_drive_group_assignments',
                    count=sum(not x['same_drive'] for x in assignments),
                    total=len(rows)-len(representatives))]
    write_csv('thresholds.csv', [
        dict(threshold=cutoff,
             consecutive_flagged=sum(d <= cutoff for d in consecutive_distances),
             consecutive_total=len(consecutive),
             cross_drive_flagged=sum(d <= cutoff for d in cross_distances),
             cross_drive_total=len(different))
        for cutoff in sorted({4, THRESHOLD, 12, 16, min(cross_distances)})
    ])
    write_csv('manifest.csv', rows)
    write_csv('coverage.csv', cells)
    write_csv('assignments.csv', assignments)
    write_csv('pair_metrics.csv', metrics)
    write_csv('examples.csv', [dict(example=label, left=a['id'], right=b['id'],
                                    distance=distance(a, b)) for label, a, b in examples])
    pair_sheet(examples)
    supplemental_sheet(rows)
    for row in cells + metrics:
        print(row)


if __name__ == '__main__':
    main()
