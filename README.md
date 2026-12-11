# ai-object-detection

Web-oriented tool for detection of media objects based on a modified neural network.

Upload an image or a video, and the app draws boxes with labels and confidence scores around the detected objects. The result can be downloaded.

## Stack

- Frontend: React, React-Bootstrap
- Backend: Python, Flask, OpenCV
- Model: TensorFlow Lite (`api/custom_model_lite/detect.tflite`)

## Supported files

PNG, JPG, JPEG, BMP and MP4, up to 10 MB.

## Run locally

Backend (Python 3.10, runs on http://localhost:5000):

```bash
cd api
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python api.py
```

Frontend (runs on http://localhost:3000):

```bash
npm install
npm start
```

Video processing currently builds frame paths for Windows.
