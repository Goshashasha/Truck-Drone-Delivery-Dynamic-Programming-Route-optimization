"""Render documentation comparisons from saved, validated solutions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

from delivery.experiment import load_solution, restore_city
from delivery.models import Instance
from delivery.plots import SCENARIOS, route_map
from delivery.validation import replay


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', type=Path, default=Path('results/experiment_03'))
    parser.add_argument('--output', type=Path, default=Path('docs/images/experiment_03'))
    parser.add_argument('--instances', type=int, nargs='+', default=[26, 31, 8])
    args = parser.parse_args()
    cfg = json.loads((args.experiment / 'effective_config.json').read_text(encoding='utf-8'))
    city = restore_city(args.experiment / 'map.json')
    args.output.mkdir(parents=True, exist_ok=True)
    for number in args.instances:
        instance = Instance.load(args.experiment / 'instances' / f'{number:03d}.json')
        panels = []
        for scenario in SCENARIOS:
            solution = load_solution(args.experiment / 'solutions' / f'{number:03d}_{scenario}.json')
            replay(instance, solution, cfg['vehicles']['endurance_s'])
            target = args.output / f'{number:03d}_{scenario}.png'
            route_map(city, instance, solution, cfg, target)
            with Image.open(target) as image:
                panels.append(image.convert('RGB').resize((850, 850)))
        canvas = Image.new('RGB', (1700, 1700), 'white')
        for index, panel in enumerate(panels):
            canvas.paste(panel, ((index % 2) * 850, (index // 2) * 850))
        canvas.save(args.output / f'{number:03d}_comparison.png')
        print(f'Validated and rendered instance {number}: four routes and comparison')


if __name__ == '__main__':
    main()
