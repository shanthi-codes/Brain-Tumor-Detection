import os
import torch
import torch.nn as nn
import torch.optim as optim

from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader

# Dataset paths
TRAIN_DIR = "dataset/Training"
TEST_DIR = "dataset/Testing"

# Image transformations
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# Load datasets
train_data = datasets.ImageFolder(
    TRAIN_DIR, transform=transform
)

test_data = datasets.ImageFolder(
    TEST_DIR, transform=transform
)

train_loader = DataLoader(
    train_data, batch_size=32, shuffle=True
)

test_loader = DataLoader(
    test_data, batch_size=32, shuffle=False
)

# Check classes
classes = train_data.classes
print("Classes:", classes)

# Check class matching
if train_data.classes != test_data.classes:
    raise ValueError("Training and testing classes do not match.")

# Load ResNet18
model = models.resnet18(
    weights=models.ResNet18_Weights.DEFAULT
)

model.fc = nn.Linear(
    model.fc.in_features, len(classes)
)

# Device
device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

model = model.to(device)

# Loss and optimizer
criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(
    model.parameters(), lr=0.0001
)

# Training
epochs = 5

for epoch in range(epochs):

    model.train()
    running_loss = 0

    for images, labels in train_loader:

        images = images.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()

        outputs = model(images)
        loss = criterion(outputs, labels)

        loss.backward()
        optimizer.step()

        running_loss += loss.item()

    print(
        f"Epoch {epoch+1}/{epochs}, "
        f"Loss: {running_loss / len(train_loader):.4f}"
    )

# Testing accuracy
model.eval()

correct = 0
total = 0

with torch.no_grad():

    for images, labels in test_loader:

        images = images.to(device)
        labels = labels.to(device)

        outputs = model(images)

        _, predicted = torch.max(outputs, 1)

        total += labels.size(0)
        correct += (predicted == labels).sum().item()

accuracy = 100 * correct / total

print("\n----- MODEL EVALUATION -----")
print("Total Testing Images:", total)
print("Correct Predictions:", correct)
print("Incorrect Predictions:", total - correct)
print(f"Testing Accuracy: {accuracy:.2f}%")

# Save model
os.makedirs("model", exist_ok=True)

torch.save({
    "model_state_dict": model.state_dict(),
    "classes": classes
}, "model/brain_tumor_model.pth")

print("\nModel training completed!")
print("Model saved successfully!")