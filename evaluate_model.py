import torch, torch.nn as nn
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader

tf = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(),
                         transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
test = datasets.ImageFolder("dataset/Testing", transform=tf)
loader = DataLoader(test, batch_size=32, shuffle=False)

dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
ck = torch.load("model/brain_tumor_model.pth", map_location=dev, weights_only=True)
classes = ck["classes"]
m = models.resnet18(weights=None); m.fc = nn.Linear(m.fc.in_features, len(classes))
m.load_state_dict(ck["model_state_dict"]); m.to(dev).eval()

n = len(classes); cm = [[0] * n for _ in range(n)]
with torch.no_grad():
    for x, y in loader:
        p = m(x.to(dev)).argmax(1).cpu()
        for t, q in zip(y, p): cm[t][q] += 1

print("Confusion matrix (rows = true, cols = predicted):", classes)
for c, row in zip(classes, cm): print(f"{c:12s}", row)
tot = sum(map(sum, cm)); ok = sum(cm[i][i] for i in range(n))
print(f"\nAccuracy: {100*ok/tot:.2f}%  ({ok}/{tot})\n")
f1s = []
for i, c in enumerate(classes):
    tp = cm[i][i]; fp = sum(cm[r][i] for r in range(n)) - tp; fn = sum(cm[i]) - tp
    pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0; f1s.append(f1)
    print(f"{c:12s} precision {pr:.4f}  recall {rc:.4f}  f1 {f1:.4f}")
print(f"\nMacro F1: {sum(f1s)/n:.4f}")