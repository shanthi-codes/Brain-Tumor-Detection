import io
import streamlit as st
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt
import numpy as np

from torchvision import models, transforms
from PIL import Image
from database import create_table, save_prediction

# Four tumor classes
CLASS_NAMES = [
    "glioma",
    "meningioma",
    "notumor",
    "pituitary"
]

MODEL_PATH = "model/brain_tumor_model.pth"

# Image preprocessing
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(
        [0.485, 0.456, 0.406],
        [0.229, 0.224, 0.225]
    )
])

# Load trained model
@st.cache_resource
def load_model():

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device,
        weights_only=True
    )

    classes = checkpoint["classes"]

    model = models.resnet18(weights=None)

    model.fc = nn.Linear(
        model.fc.in_features,
        len(classes)
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.to(device)
    model.eval()

    return model, device, classes

# Predict MRI image
def predict_image(uploaded_file):

    model, device, classes = load_model()

    image = Image.open(uploaded_file).convert("RGB")

    input_tensor = transform(image).unsqueeze(0)
    input_tensor = input_tensor.to(device)

    with torch.no_grad():

        outputs = model(input_tensor)

        probabilities = torch.softmax(
            outputs, dim=1
        )

    confidence, predicted = torch.max(
        probabilities, dim=1
    )

    predicted_class = classes[predicted.item()]

    percentages = {
        classes[i]: probabilities[0][i].item() * 100
        for i in range(len(classes))
    }

    confidence_score = confidence.item() * 100

    return (
        image,
        predicted_class,
        confidence_score,
        percentages
    )

# Generate Grad-CAM heatmap
def generate_gradcam(image):

    model, device, classes = load_model()

    target_layer = model.layer4[-1]

    activations = []
    gradients = []

    def forward_hook(module, input, output):
        activations.append(output)

    def backward_hook(module, grad_input, grad_output):
        gradients.append(grad_output[0])

    forward_handle = target_layer.register_forward_hook(
        forward_hook
    )

    backward_handle = target_layer.register_full_backward_hook(
        backward_hook
    )

    try:

        input_tensor = transform(image).unsqueeze(0)
        input_tensor = input_tensor.to(device)

        model.zero_grad()

        output = model(input_tensor)

        predicted_index = output.argmax(dim=1).item()

        score = output[0, predicted_index]

        score.backward()

        activation = activations[0]
        gradient = gradients[0]

        weights = gradient.mean(
            dim=(2, 3),
            keepdim=True
        )

        cam = (weights * activation).sum(dim=1)

        cam = F.relu(cam)

        cam = F.interpolate(
            cam.unsqueeze(1),
            size=(224, 224),
            mode="bilinear",
            align_corners=False
        )

        cam = cam.squeeze().detach().cpu().numpy()

        cam = cam - cam.min()

        if cam.max() > 0:
            cam = cam / cam.max()

        heatmap = plt.get_cmap("jet")(cam)[:, :, :3]

        heatmap = (heatmap * 255).astype(np.uint8)

        heatmap_image = Image.fromarray(heatmap)

        original = image.resize((224, 224))

        overlay = Image.blend(
            original.convert("RGB"),
            heatmap_image,
            alpha=0.4
        )

        return overlay

    finally:

        forward_handle.remove()
        backward_handle.remove()

# Main prediction page
def prediction_page():

    st.title("MRI Brain Tumor Detection")

    st.write(
        "Upload an MRI image for four-class model classification."
    )

    create_table()

    patient_name = st.text_input("Patient Name")

    uploaded_file = st.file_uploader(
        "Upload MRI Image",
        type=["jpg", "jpeg", "png"]
    )

    if uploaded_file is not None:

        original_image = Image.open(
            uploaded_file
        ).convert("RGB")

        st.image(
            original_image,
            caption="Uploaded MRI Image",
            width=300
        )

        if st.button("Predict Tumor"):

            if not patient_name.strip():

                st.warning("Please enter patient name.")

            else:

                try:

                    uploaded_file.seek(0)

                    image, result, confidence, percentages = (
                        predict_image(uploaded_file)
                    )

                    # Prediction result
                    st.success(
                        f"Predicted Class: {result.title()}"
                    )

                    st.info(
                        f"Model Confidence: {confidence:.2f}%"
                    )

                    # Four-class percentage table
                    st.subheader("Four-Class Percentages")

                    percentage_data = {
                        "Tumor Class": [
                            name.title()
                            for name in percentages.keys()
                        ],
                        "Percentage": [
                            f"{value:.2f}%"
                            for value in percentages.values()
                        ]
                    }

                    st.table(percentage_data)

                   
                    # Small four-class bar graph
                    st.subheader("Class Percentage Graph")

                    fig, ax = plt.subplots(figsize=(6, 3))

                    fig.patch.set_alpha(0)
                    ax.set_facecolor("none")

                    ax.tick_params(axis="x", colors="white")
                    ax.tick_params(axis="y", colors="white")

                    for spine in ax.spines.values():
                        spine.set_color("white")

                    classes = [
                        name.title() for name in percentages.keys()
                    ]

                    values = list(percentages.values())

                    # Minimum visual height for small percentages
                    display_values = [
                        max(value, 1.5) for value in values
                    ]

                    bars = ax.bar(
                        classes,
                        display_values,
                        width=0.5
                    )

                    # Display actual percentage above each bar
                    for bar, value in zip(bars, values):

                        ax.text(
                        bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + 0.8,
                        f"{value:.2f}%",
                        ha="center",
                        fontsize=9,
                        fontweight="bold",
                        color="white"
                    )

                    ax.set_ylim(0, max(10, max(display_values) * 1.2))

                    ax.set_ylabel("Percentage", fontsize=9, color="white")

                    ax.tick_params(axis="x", labelsize=8)
                    ax.tick_params(axis="y", labelsize=8)

                    plt.tight_layout()

                    buf = io.BytesIO()

                    fig.savefig(
                        buf,
                        format="png",
                        transparent=True,
                        dpi=300,
                        bbox_inches="tight"
                    )

                    buf.seek(0)

                    st.image(buf)

                    plt.close(fig)
                    
                    # Grad-CAM
                    st.subheader("MRI Grad-CAM Visualization")

                    heatmap_image = generate_gradcam(image)

                    col1, col2 = st.columns(2)

                    with col1:

                        st.image(
                            image,
                            caption="Original MRI",
                            width=250
                        )

                    with col2:

                        st.image(
                            heatmap_image,
                            caption="Grad-CAM Overlay",
                            width=250
                        )

                    st.caption(
                        "Grad-CAM highlights image regions that "
                        "influenced the AI prediction. It does not "
                        "show confirmed tumor boundaries or tumor size."
                    )

                    # Save prediction history
                    st.session_state["last_prediction"] = result

                    # Get logged-in patient's username
                    owner_username = st.session_state.get("username")

                    if owner_username:
                        save_prediction(
                            patient_name,
                            uploaded_file.name,
                            result,
                            confidence,
                            owner_username
                        )

                        st.success(
                            "Prediction saved successfully!"
                        )

                    else:

                        st.error(
                            "Patient login information not found. "
                            "Please log in again."
                        )

                except Exception as e:

                    st.error(
                        f"Prediction error: {e}"
                    )