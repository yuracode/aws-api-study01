# app.py
from flask import Flask, render_template, request
import boto3

app = Flask(__name__)
app.config['S3_BUCKET'] = 'your-bucket-name'

s3_client = boto3.client('s3')

@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' in request.files:
            file = request.files['file']
            if file.filename != '':
                s3_client.upload_fileobj(file, app.config['S3_BUCKET'], file.filename)
                return 'アップロード成功！'
    
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)