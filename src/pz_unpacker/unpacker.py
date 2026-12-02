"""Unpack Project Zomboid texture packs using Pillow and PyYAML."""

from __future__ import annotations, print_function

import hashlib
import io
from multiprocessing.dummy import Pool
import os
from pathlib import Path
import struct
from typing import Iterable, Optional, Sequence, Union

from PIL import Image
from PIL.PngImagePlugin import PngInfo
import yaml


def read_uint32(data: bytes, pos: int) -> tuple[int, int]:
    return struct.unpack_from('<I', data, pos)[0], pos + 4


def read_int32(data: bytes, pos: int) -> tuple[int, int]:
    return struct.unpack_from('<i', data, pos)[0], pos + 4


def read_bytes_with_length(data: bytes, pos: int) -> tuple[bytes, int]:
    length, pos = read_uint32(data, pos)
    end = pos + length
    if end > len(data):
        raise ValueError('Truncated pack data')
    return data[pos:end], end


def read_texture(data: bytes, pos: int) -> tuple[dict[str, Union[str, int]], int]:
    texture = {}
    name, pos = read_bytes_with_length(data, pos)
    texture['name'] = name.decode('utf8')
    for key in ('x', 'y', 'w', 'h', 'ox', 'oy', 'ow', 'oh'):
        texture[key], pos = read_int32(data, pos)
    return texture, pos


def read_page(data: bytes, pos: int, version: int):
    page = {}
    page['name'], pos = read_bytes_with_length(data, pos)
    count, pos = read_uint32(data, pos)
    page['has_alpha'], pos = read_uint32(data, pos)
    textures = []
    for _ in range(count):
        texture, pos = read_texture(data, pos)
        textures.append(texture)
    page['textures'] = textures
    if version == 0:
        end = data.index(b'\xef\xbe\xad\xde', pos) + 4
        page['png'], pos = data[pos:end], end
    elif version == 1:
        page['png'], pos = read_bytes_with_length(data, pos)
    else:
        raise ValueError('Unsupported pack version {}'.format(version))
    return page, pos


def load_pack(path: Union[str, os.PathLike[str]]):
    data = Path(path).read_bytes()
    if data.startswith(b'PZPK'):
        version, pos = read_uint32(data, 4)
    else:
        version, pos = 0, 0
    if version not in (0, 1):
        raise ValueError('Unsupported pack version {}'.format(version))
    page_num, pos = read_uint32(data, pos)
    print('{}: version {}, {} pages'.format(path, version, page_num))
    pages = []
    for _ in range(page_num):
        page, pos = read_page(data, pos, version)
        pages.append(page)
    return pages


def color_sum(pixels: Sequence[tuple[int, int, int, int]]) -> tuple[int, int, int, int]:
    total = len(pixels)
    if total > 0:
        r, g, b, _ = map(sum, zip(*pixels))
        return r, g, b, total
    return 0, 0, 0, 1


def gethash(path: Union[str, os.PathLike[str]], method: str = 'md5') -> str:
    data = Path(path).read_bytes()
    hasher = getattr(hashlib, method)()
    hasher.update(data)
    return ':'.join((method, hasher.hexdigest()))


class Texture(object):
    def __init__(self, im: Image.Image, offset: Optional[tuple[int, int]] = None) -> None:
        if offset:
            ox, oy = offset
        else:
            ox = int(im.info.get('ox', 0))
            oy = int(im.info.get('oy', 0))
        bbox = im.getbbox()
        if bbox is None:
            self.im = Image.new('RGBA', (0, 0))
            self.ox = 0
            self.oy = 0
        elif bbox != (0, 0) + im.size:
            self.im = im.crop(bbox)
            self.ox = bbox[0] + ox
            self.oy = bbox[1] + oy
        else:
            self.im = im
            self.ox = ox
            self.oy = oy
        self.color_sum: Optional[tuple[int, int, int, int]] = None

    def save(self, path: Union[str, os.PathLike[str]]) -> None:
        metadata = PngInfo()
        metadata.add_text('ox', str(self.ox))
        metadata.add_text('oy', str(self.oy))
        # PNG cannot represent a 0x0 image; reloading this remains an empty texture.
        im = self.im if all(self.im.size) else Image.new('RGBA', (1, 1))
        im.save(Path(path), pnginfo=metadata)


def unpack(
    packs: Iterable[Union[str, os.PathLike[str]]],
    output: Union[str, os.PathLike[str]] = '.',
    debug: bool = False,
    parallel: int = 1,
    page_mode: bool = False,
) -> None:
    if parallel < 1:
        raise ValueError('Worker count must be at least 1')
    textures = {}
    pages = []
    mapping = {}
    hashes = {}
    for path in packs:
        pack_pages = load_pack(path)
        hashes[os.fspath(path)] = gethash(path)
        for page in pack_pages:
            im = Image.open(io.BytesIO(page['png']))
            page_id = len(pages)
            if page_mode:
                pages.append(im)
            for entry in page['textures']:
                name = entry['name']
                x, y, w, h = (entry[key] for key in ('x', 'y', 'w', 'h'))
                ox = entry['ox'] - (entry['ow'] >> 1)
                oy = entry['oy'] - entry['oh']
                if debug and name in textures:
                    print('Conflict texture: {}'.format(name))
                textures[name] = Texture(im.crop((x, y, x + w, y + h)), (ox, oy))
                if page_mode:
                    mapping[name] = (page_id, x, y, w, h, ox, oy)

    output_path = Path(output)
    output_path.mkdir(parents=True, exist_ok=True)
    tasks = list(enumerate(pages)) if page_mode else list(textures.items())

    def save_image(task: tuple[Union[int, str], Union[Image.Image, Texture]]) -> None:
        name, image = task
        image.save(output_path / '{}.png'.format(name))

    pool = Pool(parallel)
    try:
        pool.map(save_image, tasks)
    finally:
        pool.close()
        pool.join()
    if tasks:
        if page_mode:
            with (output_path / 'mapping.yaml').open('w') as f:
                yaml.safe_dump(mapping, f)
        with (output_path / 'hash.yaml').open('w') as f:
            yaml.safe_dump(hashes, f)
