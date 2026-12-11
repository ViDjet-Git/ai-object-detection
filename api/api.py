from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
from werkzeug.utils import secure_filename

import os
import cv2
import numpy as np
import sys
import glob
import random
import importlib.util
from tensorflow.lite.python.interpreter import Interpreter

import matplotlib
import matplotlib.pyplot as plt

PATH_TO_IMAGES='./images/test'   # Path to test images folder
PATH_TO_MODEL='./custom_model_lite/detect.tflite'   # Path to .tflite model file
PATH_TO_LABELS='./labelmap.txt'   # Path to labelmap.txt file
PATH_TO_TEMP = './temp'
heightVid = 0
widthVid = 0
framesCount = 0


os.makedirs(PATH_TO_IMAGES, exist_ok=True)
os.makedirs(PATH_TO_TEMP, exist_ok=True)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = './images/test'
app.config['DOWNLOAD_FOLDER'] = './temp'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'mp4'}

def extractImages(filename):
    global heightVid
    global widthVid
    global framesCount
    parent_dir = PATH_TO_IMAGES
    pathToVideo = os.path.join(parent_dir, filename)
    directory = filename.rsplit('.', 1)[0]
    pathOut = os.path.join(parent_dir, directory)
    if os.path.exists(pathOut):
        print("1")
        #for file in pathOut:   
        #    os.remove(os.path.join(pathOut, file))
    else:
        os.mkdir(pathOut)
    count = 0
    vidcap = cv2.VideoCapture(pathToVideo)
    heightVid = vidcap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    widthVid = vidcap.get(cv2.CAP_PROP_FRAME_WIDTH)
    success,image = vidcap.read()
    success = True
    while success:
        success,image = vidcap.read()
        if success:
            #print ('New frame: ', success)
            cv2.imwrite( pathOut + "\\frame%d.jpg" % count, image)
            count = count + 1
    framesCount = count
    return pathOut

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/uploads/<path:name>")
def download_file(name):
    return send_from_directory(app.config['DOWNLOAD_FOLDER'],
                               name, as_attachment=True)

@app.route('/api/upload', methods=['POST'])
def predict(modelpath=PATH_TO_MODEL, imgpath=PATH_TO_IMAGES, lblpath=PATH_TO_LABELS, temppath=PATH_TO_TEMP):
  d = {}
  isVideo = False
  isFolder = False

  if 'file' not in request.files:
      d['error'] = "Couldn't upload file"
      d['status'] = 0
      return jsonify(d)
  file = request.files['file']
  if file.filename == '':
      d['error'] = "Couldn't upload file"
      d['status'] = 0
      return jsonify(d)
  if file and allowed_file(file.filename):
      filename = secure_filename(file.filename)
      if filename.rsplit('.', 1)[1].lower() == 'mp4':
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        PATH_TO_CREATED_FRAMES = extractImages(filename)
        isVideo = True
        min_conf = 0.75
      else:
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        min_conf = 0.6
  else:
      d['error'] = "Incorect file type"
      d['status'] = 0
      return jsonify(d)
  
  if isVideo:
    # Grab frames in test folder
    images = glob.glob(PATH_TO_CREATED_FRAMES + '/*.jpg') + glob.glob(PATH_TO_CREATED_FRAMES + '/*.jpeg') + glob.glob(PATH_TO_CREATED_FRAMES + '/*.png') + glob.glob(PATH_TO_CREATED_FRAMES + '/*.bmp')
  else:
    # Grab filename of image in test folder
    images = glob.glob(imgpath + '/' + filename)

  # Load the label map into memory
  with open(lblpath, 'r') as f:
    labels = [line.strip() for line in f.readlines()]

  # Load the Tensorflow Lite model into memory
  interpreter = Interpreter(model_path=modelpath)
  interpreter.allocate_tensors()

  # Get model details
  input_details = interpreter.get_input_details()
  output_details = interpreter.get_output_details()
  height = input_details[0]['shape'][1]
  width = input_details[0]['shape'][2]

  float_input = (input_details[0]['dtype'] == np.float32)

  input_mean = 127.5
  input_std = 127.5

  # Loop over every image and perform detection
  #for image_path in images_to_test:
  for image_path in images:

      # Load image and resize to expected shape [1xHxWx3]
      image = cv2.imread(image_path)
      image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
      imH, imW, _ = image.shape
      image_resized = cv2.resize(image_rgb, (width, height))
      input_data = np.expand_dims(image_resized, axis=0)

      # Normalize pixel values if using a floating model (i.e. if model is non-quantized)
      if float_input:
          input_data = (np.float32(input_data) - input_mean) / input_std

      # Perform the actual detection by running the model with the image as input
      interpreter.set_tensor(input_details[0]['index'],input_data)
      interpreter.invoke()

      # Retrieve detection results
      boxes = interpreter.get_tensor(output_details[1]['index'])[0] # Bounding box coordinates of detected objects
      classes = interpreter.get_tensor(output_details[3]['index'])[0] # Class index of detected objects
      scores = interpreter.get_tensor(output_details[0]['index'])[0] # Confidence of detected objects

      detections = []

      # Loop over all detections and draw detection box if confidence is above minimum threshold
      for i in range(len(scores)):
          if ((scores[i] > min_conf) and (scores[i] <= 1.0)):

              # Get bounding box coordinates and draw box
              # Interpreter can return coordinates that are outside of image dimensions, need to force them to be within image using max() and min()
              ymin = int(max(1,(boxes[i][0] * imH)))
              xmin = int(max(1,(boxes[i][1] * imW)))
              ymax = int(min(imH,(boxes[i][2] * imH)))
              xmax = int(min(imW,(boxes[i][3] * imW)))

              cv2.rectangle(image, (xmin,ymin), (xmax,ymax), (10, 255, 0), 2)

              # Draw label
              object_name = labels[int(classes[i])] # Look up object name from "labels" array using class index
              label = '%s: %d%%' % (object_name, int(scores[i]*100)) # Example: 'person: 72%'
              labelSize, baseLine = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2) # Get font size
              label_ymin = max(ymin, labelSize[1] + 10) # Make sure not to draw label too close to top of window
              cv2.rectangle(image, (xmin, label_ymin-labelSize[1]-10), (xmin+labelSize[0], label_ymin+baseLine-10), (255, 255, 255), cv2.FILLED) # Draw white box to put label text in
              cv2.putText(image, label, (xmin, label_ymin-7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2) # Draw label text

              detections.append([object_name, scores[i], xmin, ymin, xmax, ymax])


      # All the results have been drawn on the image, now save the image
      #image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
      if isVideo:
        PATH_TO_RESULT = filename.rsplit('.', 1)[0]
        resVid = os.path.join(temppath, PATH_TO_RESULT)
        detectName = os.path.split(image_path)[-1]
        if os.path.exists(resVid) and (not isFolder):
            isFolder = True
            #for file in pathOut:
            #    os.remove(os.path.join(resVid, file))
        elif (not isFolder):
            os.mkdir(resVid)
            isFolder = True
        cv2.imwrite(os.path.join(resVid, detectName), image)
      else:
        detectName = filename.rsplit('.', 1)[0] + '_detected.' + filename.rsplit('.', 1)[1]
        cv2.imwrite(os.path.join(temppath, detectName), image)
        d['status'] = 1
        d['image'] = '/uploads/' + detectName
        return jsonify(d)

  #Frames to video
  if widthVid and heightVid and framesCount:
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    downloadName = filename.rsplit('.', 1)[0] + '_detected.' + 'mp4'
    sizeVid = (int(widthVid), int(heightVid))
    downloadLink = os.path.join(temppath, downloadName)
    videoDownload = cv2.VideoWriter(downloadLink, fourcc, 15, sizeVid)
    frameName = '/frame'
    for j in range(0, framesCount):
       tempFrame = cv2.imread(resVid + frameName + str(j) + '.jpg')
       videoDownload.write(tempFrame)

    videoDownload.release()
    cv2.destroyAllWindows()

    d['video'] = '/uploads/' + downloadName
    d['status'] = 1
    return jsonify(d)
  else:
    d['error'] = widthVid
    d['status'] = 0
    return jsonify(d)

# cause backend and frontend use different ports, we have to enable cross-origin requests
cors = CORS(app, resources={'/*':{'origins': 'http://localhost:3000'}}) 

if __name__ == "__main__":
    app.run()