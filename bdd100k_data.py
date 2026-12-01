"""Prepare the selected BDD100K clips using byte ranges from the source archive."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image

from fetch_data import FRAME_COUNT, ROOT, fetch_range

VIDEO_BASE = (
    'https://huggingface.co/datasets/linxxx3/bdd100k_videos/resolve/'
    '2e48a0340eb591fa1918f3375d55601a7f0bbab3/bdd100k_videos/'
)
LABEL_BASE = (
    'https://huggingface.co/datasets/dronefreak/BDD100K/resolve/'
    '8815413186fa94069e0ea8a384453476d576dda8/data/labels/100k/val/shard_000/'
)
LICENSE = 'BDD100K Data License (UC Regents)'
CAPTURE_METADATA_URL = 'http://128.32.162.150/bdd100k/bdd100k_info.zip'
FIRST_FRAME = 270
FRAME_STEP = 3


def load_clips():
    return json.loads((ROOT / 'bdd100k_clips.json').read_text(encoding='utf-8'))


def video_url(clip):
    return f"{VIDEO_BASE}bdd100k_videos.zip.part-{clip['part']:05d}"


def label_url(clip):
    return f"{LABEL_BASE}{clip['clip_id']}.json"


def save_atomic(path, write):
    temporary_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
            temporary_path = Path(staged.name)
            write(staged)
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def fetch_clip(clip):
    import cv2

    clip_id = clip['clip_id']
    directory = ROOT / 'data' / 'bdd100k' / clip_id
    frame_names = [f'{i:010d}.png' for i in range(FRAME_COUNT)]
    missing = {name for name in frame_names if not (directory / name).is_file()}
    if not missing:
        return

    directory.mkdir(parents=True, exist_ok=True)
    video = directory / f'{clip_id}.mov'
    if not video.is_file() or hashlib.sha256(video.read_bytes()).hexdigest() != clip['video_sha256']:
        start = clip['offset']
        end = start + clip['size'] - 1
        payload, _ = fetch_range(video_url(clip), f'{start}-{end}')
        if hashlib.sha256(payload).hexdigest() != clip['video_sha256']:
            raise OSError(f'Video checksum mismatch for BDD100K clip {clip_id}')
        save_atomic(video, lambda output: output.write(payload))

    capture = cv2.VideoCapture(str(video), cv2.CAP_FFMPEG)
    try:
        if not capture.isOpened():
            raise OSError(f'Cannot decode BDD100K clip {clip_id}')
        frame_indices = {FIRST_FRAME + i * FRAME_STEP: name for i, name in enumerate(frame_names)}
        for index in range(max(frame_indices) + 1):
            if not capture.grab():
                raise OSError(f'Cannot read BDD100K clip {clip_id} at frame {index}')
            name = frame_indices.get(index)
            if name not in missing:
                continue
            ok, frame = capture.retrieve()
            if not ok:
                raise OSError(f'Cannot decode BDD100K clip {clip_id} at frame {index}')
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            save_atomic(directory / name, lambda output: image.save(output, format='PNG'))
    finally:
        capture.release()
    print(f'BDD100K {clip_id}: {len(missing)} frames', flush=True)


if __name__ == '__main__':
    for selected_clip in load_clips():
        fetch_clip(selected_clip)
