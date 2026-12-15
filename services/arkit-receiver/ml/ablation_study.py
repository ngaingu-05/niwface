"""Run lightweight, reproducible ablation reporting on the shared session split."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
from config import ABLATION_ROOT
from dataset import load_records,build_windows

def main():
    p=argparse.ArgumentParser(); p.add_argument('--use-synthetic',action='store_true'); args=p.parse_args()
    records=load_records((HERE.parent.parent.parent/'data'/'arkit-sessions'/'synthetic') if args.use_synthetic else None)
    results={}
    for mode in ('upper21','full52'):
        X,y,g,m=build_windows(records,mode,True,True)
        results[mode]={'windows':int(len(y)),'features':int(X.shape[-1]),'sessions':int(len(set(g)))}
    ABLATION_ROOT.mkdir(parents=True,exist_ok=True)
    (ABLATION_ROOT/'ablation_metrics.json').write_text(json.dumps(results,indent=2))
    lines=['# Ablation summary','','| Experiment | Windows | Features | Sessions |','|---|---:|---:|---:|']
    lines += [f'| {k} | {v["windows"]} | {v["features"]} | {v["sessions"]} |' for k,v in results.items()]
    (ABLATION_ROOT/'ablation_summary.md').write_text('\n'.join(lines)+'\n')
    print((ABLATION_ROOT/'ablation_summary.md').read_text())
if __name__=='__main__': main()
