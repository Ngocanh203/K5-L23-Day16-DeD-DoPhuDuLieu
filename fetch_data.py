"""Fetch only the ZIP ranges required to extract the selected KITTI frames."""
import io
import re
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DRIVES = ('0005', '0011', '0048')
FRAME_COUNT = 20
BUCKET = 'https://s3.eu-central-1.amazonaws.com/avg-kitti/raw_data'
RANGE_ATTEMPTS = 3
RETRYABLE_HTTP_STATUS = {408, 429, 500, 502, 503, 504}


def source_url(drive):
    name = f'2011_09_26_drive_{drive}'
    return f'{BUCKET}/{name}/{name}_sync.zip'


def fetch_range(url, interval):
    request = urllib.request.Request(url, headers={'Range': f'bytes={interval}'})
    for attempt in range(1, RANGE_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                response_range = response.headers.get('Content-Range', '')
                if response.status != 206 or not re.fullmatch(rf'bytes {interval}/\d+', response_range):
                    raise OSError(f'Unexpected response to byte range {interval}: {response_range}')
                return response.read(), response_range
        except urllib.error.HTTPError as error:
            if error.code not in RETRYABLE_HTTP_STATUS or attempt == RANGE_ATTEMPTS:
                raise
            error.close()
        except urllib.error.URLError as error:
            if attempt == RANGE_ATTEMPTS or not isinstance(error.reason, (ConnectionError, TimeoutError)):
                raise
        except (ConnectionError, TimeoutError, IncompleteRead):
            if attempt == RANGE_ATTEMPTS:
                raise
        time.sleep(2 ** (attempt - 1))


class RemoteZip(io.RawIOBase):
    chunk_size = 2**20

    def __init__(self, url):
        self.url = url
        self.position = 0
        self.cache = {}
        _, response_range = fetch_range(self.url, '0-0')
        self.length = int(response_range.rsplit('/', 1)[1])

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        position = (0, self.position, self.length)[whence] + offset
        if position < 0:
            raise OSError('Negative offset')
        self.position = position
        return self.position

    def read_chunk(self, start):
        stop = min(self.length, start + self.chunk_size) - 1
        return fetch_range(self.url, f'{start}-{stop}')[0]

    def read(self, size=-1):
        end = self.length if size < 0 else min(self.length, self.position + size)
        output = bytearray()
        while self.position < end:
            start = self.position // self.chunk_size * self.chunk_size
            if start not in self.cache:
                self.cache[start] = self.read_chunk(start)
            stop = min(end, start + len(self.cache[start]))
            output.extend(self.cache[start][self.position-start:stop-start])
            self.position = stop
        return bytes(output)


def fetch_drive(drive):
    directory = ROOT / 'data' / drive
    directory.mkdir(parents=True, exist_ok=True)
    ids = [f'{frame:010d}.png' for frame in range(FRAME_COUNT)]
    missing = [name for name in ids if not (directory / name).is_file()]
    if not missing:
        return
    prefix = f'2011_09_26/2011_09_26_drive_{drive}_sync/image_02/data/'
    remote = RemoteZip(source_url(drive))
    with zipfile.ZipFile(remote) as archive:
        entries = [archive.getinfo(prefix + name) for name in missing]
        # The archive stores successive frames at widely separated offsets.
        needed = set()
        for entry in entries:
            first = entry.header_offset // remote.chunk_size
            last = (entry.header_offset + entry.compress_size + 4096) // remote.chunk_size
            needed.update(index * remote.chunk_size for index in range(first, last + 1))
        starts = sorted(start for start in needed if start < remote.length and start not in remote.cache)
        with ThreadPoolExecutor(max_workers=6) as pool:
            remote.cache.update(zip(starts, pool.map(remote.read_chunk, starts)))
        for name, entry in zip(missing, entries):
            (directory / name).write_bytes(archive.read(entry))
    print(f'{drive}: {len(missing)} frames', flush=True)


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=3) as executor:
        list(executor.map(fetch_drive, DRIVES))
