"""PyTorch temporal models for upper-face expression recognition."""
from __future__ import annotations
try:
    import torch
    from torch import nn
except ImportError as exc:  # pragma: no cover
    raise ImportError("Install torch to use ML models: pip install torch") from exc

class UpperFaceTemporalNet(nn.Module):
    def __init__(self, input_features: int, num_classes: int = 5):
        super().__init__()
        self.conv=nn.Sequential(nn.Conv1d(input_features,64,3,padding=1),nn.BatchNorm1d(64),nn.GELU(),nn.Dropout(.2))
        self.gru=nn.GRU(64,64,batch_first=True,bidirectional=True)
        self.attn=nn.Sequential(nn.Linear(128,64),nn.Tanh(),nn.Linear(64,1))
        self.head=nn.Sequential(nn.Linear(128,64),nn.GELU(),nn.Dropout(.3),nn.Linear(64,num_classes))
    def forward(self,x):
        x=self.conv(x.transpose(1,2)).transpose(1,2)
        h,_=self.gru(x); energy=self.attn(h).squeeze(-1); weights=torch.softmax(energy,dim=1)
        context=(h*weights.unsqueeze(-1)).sum(dim=1)
        return self.head(context),weights

class MLPBaseline(nn.Module):
    def __init__(self,input_features:int,num_classes:int=5):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(3*input_features,128),nn.BatchNorm1d(128),nn.GELU(),nn.Dropout(.3),nn.Linear(128,64),nn.GELU(),nn.Linear(64,num_classes))
    def forward(self,x):
        summary=torch.cat([x.mean(1),x.std(1),x.amax(1)-x.amin(1)],dim=1)
        return self.net(summary)
