from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image
from delivery.experiment import restore_city, load_solution
from delivery.models import Instance
from delivery.validation import replay
from delivery.plots import route_map, SCENARIOS
root=Path('results/experiment_03')
cfg=json.loads((root/'effective_config.json').read_text())
city=restore_city(root/'map.json')
out=Path('docs/images/experiment_03')
out.mkdir(parents=True,exist_ok=True)
for i in [26,31,8]:
    instance=Instance.load(root/'instances'/f'{i:03}.json')
    panels=[]
    for scenario in SCENARIOS:
        solution=load_solution(root/'solutions'/f'{i:03}_{scenario}.json')
        replay(instance,solution,cfg['vehicles']['endurance_s'])
        target=out/f'{i:03}_{scenario}.png'
        route_map(city,instance,solution,cfg,target)
        with Image.open(target) as im:
            panels.append(im.convert('RGB').resize((850,850)))
    canvas=Image.new('RGB',(1700,1700),'white')
    for k,panel in enumerate(panels):
        canvas.paste(panel,((k%2)*850,(k//2)*850))
    canvas.save(out/f'{i:03}_comparison.png')
    print(f'Validated and rendered instance {i}: four routes and comparison')
