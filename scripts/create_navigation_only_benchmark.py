#!/usr/bin/env python3
"""Create a filtered InteractiveNav bundle containing only non-interaction episodes."""
import argparse, gzip, json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,required=True); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    for name in ('channel','container','mixed'):
        with gzip.open(a.source/f'{name}.json.gz','rt',encoding='utf-8') as f: data=json.load(f)
        episodes=data if isinstance(data,list) else data['episodes']
        kept=[e for e in episodes if str(e.get('interactive_nav',{}).get('interaction_requirement','unnecessary')) == 'unnecessary']
        with gzip.open(a.output/f'{name}.json.gz','wt',encoding='utf-8') as f: json.dump(kept,f,separators=(',',':'))
        print(f'{name}: {len(kept)}/{len(episodes)}')
    src=a.source/'pinned_assets.json'
    if src.exists(): (a.output/'pinned_assets.json').write_bytes(src.read_bytes())
if __name__=='__main__': main()
