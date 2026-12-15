"""Train, export, and verify the temporal attention model."""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
from config import ABLATION_ROOT, MODEL_ROOT, CLASS_NAMES, UPPER21
from dataset import load_records, build_windows, split_groups


def main():
    p=argparse.ArgumentParser(); p.add_argument('--use-synthetic',action='store_true'); p.add_argument('--epochs',type=int,default=60); p.add_argument('--batch-size',type=int,default=32); p.add_argument('--lr',type=float,default=1e-3); args=p.parse_args()
    try: import torch
    except ImportError: raise SystemExit('PyTorch is not installed; install torch before training.')
    from model import UpperFaceTemporalNet
    records=load_records((HERE.parent.parent.parent/'data'/'arkit-sessions'/'synthetic') if args.use_synthetic else None)
    X,y,g,m=build_windows(records,'upper21',True,True)
    train,val,test,seed=split_groups(g,y); masks={"train":train,"val":val,"test":test}
    ABLATION_ROOT.mkdir(parents=True,exist_ok=True); (MODEL_ROOT).mkdir(parents=True,exist_ok=True)
    (ABLATION_ROOT/'split_manifest.json').write_text(json.dumps({k:sorted(v) for k,v in masks.items()}|{'seed':seed},indent=2))
    device='cpu'; model=UpperFaceTemporalNet(X.shape[-1]).to(device); opt=torch.optim.AdamW(model.parameters(),lr=args.lr); loss_fn=torch.nn.CrossEntropyLoss()
    best=0.; best_state=None
    for epoch in range(args.epochs):
        model.train(); idx=np.isin(g,list(train)); xb=torch.from_numpy(X[idx]); yb=torch.from_numpy(y[idx]); opt.zero_grad(); logits,_=model(xb); loss=loss_fn(logits,yb); loss.backward(); opt.step()
        model.eval(); vi=np.isin(g,list(val));
        with torch.no_grad(): pred=model(torch.from_numpy(X[vi]))[0].argmax(1).numpy()
        f1=float(__import__('sklearn.metrics',fromlist=['f1_score']).f1_score(y[vi],pred,average='macro'))
        if f1>best: best=f1; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
    if best_state: model.load_state_dict(best_state)
    checkpoint=MODEL_ROOT/'upper_face_attn.pt'; torch.save(model.state_dict(),checkpoint)
    (MODEL_ROOT/'feature_config.json').write_text(json.dumps({'features':UPPER21,'classes':CLASS_NAMES,'window_size':30,'baseline_frames':150,'majority_vote_window':5},indent=2))
    dummy=torch.zeros(1,30,X.shape[-1]); onnx_path=MODEL_ROOT/'upper_face_attn.onnx'
    try:
        torch.onnx.export(model,dummy,onnx_path,opset_version=17,input_names=['input'],output_names=['logits','attention'],dynamic_axes={'input':{0:'batch'},'logits':{0:'batch'},'attention':{0:'batch'}})
        print(f'Exported {onnx_path}')
    except Exception as exc: print(f'ONNX export skipped: {exc}')
    print(f'best validation macro-F1={best:.4f}; checkpoint={checkpoint}')

if __name__=='__main__': main()
