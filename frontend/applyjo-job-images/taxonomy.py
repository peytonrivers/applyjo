"""Read the master taxonomy and derive image folder names."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MASTER = ROOT.parents[1] / 'industries_niches.json'


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def load_taxonomy():
    data = json.loads(MASTER.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or not data:
        raise ValueError('Expected a nonempty industry-to-niches mapping')
    seen = set()
    for industry, niches in data.items():
        if not industry.strip() or not isinstance(niches, list) or not niches:
            raise ValueError(f'Invalid industry: {industry}')
        for niche in niches:
            if not isinstance(niche, str) or not niche.strip() or niche.casefold() in seen:
                raise ValueError(f'Invalid or duplicate niche: {niche}')
            seen.add(niche.casefold())
    return data


def image_entries():
    entries = []
    folders = set()
    for i, (industry, niches) in enumerate(load_taxonomy().items(), 1):
        for niche in niches:
            folder = f'{i:02d}-{slug(industry)}/{slug(niche)}'
            if folder in folders:
                raise ValueError(f'Duplicate image folder: {folder}')
            folders.add(folder)
            entries.append(dict(industry=industry, niche=niche, folder=folder))
    return entries
