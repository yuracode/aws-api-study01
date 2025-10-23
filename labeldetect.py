# app.py
from flask import Flask, render_template, request
import boto3
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB制限

rekognition_client = boto3.client('rekognition')

@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' in request.files:
            file = request.files['file']
            if file.filename != '':
                filename = secure_filename(file.filename)
                image_bytes = file.read()
                
                # Rekognitionでラベル検出
                response = rekognition_client.detect_labels(
                    Image={'Bytes': image_bytes},
                    MaxLabels=10,
                    MinConfidence=70
                )
                
                labels = [f"{label['Name']} ({label['Confidence']:.1f}%)" 
                         for label in response['Labels']]
                
                return f'検出結果: {", ".join(labels)}'
    
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)