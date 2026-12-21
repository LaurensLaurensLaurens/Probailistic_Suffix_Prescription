"""Minimalreproduktion der falschen monotonen Untergrenze für Eventabstände."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(ROOT/'probabilistic_suffix_prediction_U-ED-LSTM/src'))
import torch
from model.dropout_uncertainty_enc_dec_LSTM.dropout_uncertainty_model import DropoutUncertaintyEncoderDecoderLSTM as Net

net=Net.__new__(Net)
torch.nn.Module.__init__(net)
net.data_indices_dec=([0],[0,1])
means=[{'event_mean':torch.tensor([[0.,1.]])},
       {'elapsed_mean':torch.tensor([[12.]]),'gap_mean':torch.tensor([[1.]])}]
targets=[[torch.tensor([[1,1]])],
         [torch.tensor([[10.,11.]]),torch.tensor([[5.,2.]])]]
transform=net._DropoutUncertaintyEncoderDecoderLSTM__transform_pred_into_next_event
training=transform(means,pred_index=1,suffix=targets)
validation=transform(means)
result={'predicted_gap':1.,'previous_true_gap':5.,
    'gap_fed_back_during_training_predicted_step':float(training[1][1].item()),
    'gap_fed_back_during_validation':float(validation[1][1].item()),
    'scope':'Minimal reproduction in illustrative numeric units. The floor is independent of head conditioning; no model training or weight modification.'}
assert result['gap_fed_back_during_training_predicted_step']==5.
assert result['gap_fed_back_during_validation']==1.
(Path(__file__).parent/'training_feedback_floor_reproduction.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
