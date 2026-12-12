
# 🧠 MRI Brain Tumor Detection System

## About the Project
The MRI Brain Tumor Detection System is an educational project that uses Deep Learning to analyse MRI brain images and predict one of four classes:

- Glioma
- Meningioma
- No Tumor
- Pituitary

The project uses a ResNet18 model trained using MRI image datasets.

## Technologies Used
- Python
- Streamlit
- PyTorch
- Torchvision
- NumPy
- Pandas
- Matplotlib
- SQLite
- PIL

## Main Features
- Patient Registration and Login
- Doctor Login
- Admin Login
- MRI Image Prediction
- Prediction History
- Doctor Recommendation
- Appointment Booking (Demo)
- Patient Records Management
- Doctor Dashboard
- Consultation Records
- Admin Dashboard

## Project Structure
```text
MRI_Brain_Tumor_Detection/
│
├── dataset/
├── model/
├── database/
├── assets/
├── pages/
├── app.py
├── train_model.py
├── prediction.py
├── appointment.py
├── doctor.py
├── history.py
├── database.py
├── login.py
├── admin_dashboard.py
├── doctor_dashboard.py
├── sms_demo.py
├── doctors.csv
└── requirements.txt
```

## Installation

Install the required libraries:

```bash
pip install -r requirements.txt
```

## Run the Project

Open the project folder in VS Code and run:

```bash
streamlit run app.py --server.port 8502
```

Open your browser:

http://localhost:8502

## Model Training

To train the model, run:

```bash
python train_model.py
```

## Disclaimer
This project is developed for educational purposes only.

AI predictions are not medical diagnoses. The results should not replace professional medical evaluation.
Doctor details and appointment workflows are sample/demo data and are not verified real-world services.

## Developed Using
Python, Deep Learning, Streamlit and SQLite.
