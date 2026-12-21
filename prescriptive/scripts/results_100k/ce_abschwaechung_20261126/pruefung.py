import torch
torch.manual_seed(0)
T = 20000
cases = {"richtig sicher": ([3.0, 0.0, 0.0], 0), "falsch sicher": ([3.0, 0.0, 0.0], 1), "unsicher": ([0.5, 0.0, 0.0], 1)}
print("sigma | " + " | ".join(f"{k}: PSP mean-CE / Kendall log-mean-p" for k in cases))
for sigma in [0.0, 0.05, 0.5, 1.0, 2.0, 4.0, 8.0]:
    row = []
    for name, (logits, c) in cases.items():
        f = torch.tensor(logits)
        eps = torch.randn(T, 3)
        x = f + sigma * eps
        logp = torch.log_softmax(x, dim=1)[:, c]
        psp = (-logp).mean().item()
        kendall = -(torch.logsumexp(logp, 0) - torch.log(torch.tensor(float(T)))).item()
        row.append(f"{psp:.3f} / {kendall:.3f}")
    print(f"{sigma:4.2f} | " + " | ".join(row))
