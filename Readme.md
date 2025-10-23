# Flask 画像アップロードサンプル

## 1. ローカル保存版

### 必要なもの
```bash
pip install flask
```

### プログラム (app_local.py)
```python
from flask import Flask, render_template, request
import os

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' in request.files:
            file = request.files['file']
            if file.filename != '':
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], file.filename))
                return 'アップロード成功！'
    
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
```

### 起動方法
```bash
python app_local.py
```
ブラウザで `http://localhost:5000` にアクセス

---

## 2. S3保存 + Rekognition解析版

### 必要なもの
```bash
pip install flask boto3
```

### AWS設定
- AWS credentialsが設定済みであること
- S3バケットが作成済みであること

### プログラム (app_rekognition.py)
```python
from flask import Flask, render_template, request
import boto3

app = Flask(__name__)

rekognition_client = boto3.client('rekognition')

@app.route('/', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' in request.files:
            file = request.files['file']
            if file.filename != '':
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
```

### 起動方法
```bash
python app_rekognition.py
```

---

## 3. Lambda: S3保存画像をRekognition解析してラベル保存

### 構成
- S3バケット: `your-bucket-name`
- アップロード先: `images/`
- ラベル結果保存先: `labelresult/`

### Lambda関数 (lambda_function.py)
```python
import boto3
import json
from urllib.parse import unquote_plus

s3_client = boto3.client('s3')
rekognition_client = boto3.client('rekognition')

# 結果保存用バケット
RESULT_BUCKET = 'your-result-bucket-name'

def lambda_handler(event, context):
    # S3イベントから情報取得
    source_bucket = event['Records'][0]['s3']['bucket']['name']
    key = unquote_plus(event['Records'][0]['s3']['object']['key'])
    
    # Rekognition解析
    response = rekognition_client.detect_labels(
        Image={
            'S3Object': {
                'Bucket': source_bucket,
                'Name': key
            }
        },
        MaxLabels=10,
        MinConfidence=70
    )
    
    # 結果をJSON形式で準備
    labels = [
        {
            'Name': label['Name'],
            'Confidence': label['Confidence']
        }
        for label in response['Labels']
    ]
    
    result = {
        'source_bucket': source_bucket,
        'image': key,
        'labels': labels
    }
    
    # 別バケットに保存
    result_key = f"{key.split('/')[-1]}.json"
    s3_client.put_object(
        Bucket=RESULT_BUCKET,
        Key=result_key,
        Body=json.dumps(result, ensure_ascii=False, indent=2),
        ContentType='application/json'
    )
    
    return {
        'statusCode': 200,
        'body': json.dumps(f'Success: {result_key}')
    }
```

### Lambda設定手順

1. **Lambda関数作成**
   - ランタイム: Python 3.12
   - 上記コードを貼り付け

2. **IAMロール権限追加**
```json
   {
       "Version": "2012-10-17",
       "Statement": [
           {
               "Effect": "Allow",
               "Action": [
                   "s3:GetObject",
                   "s3:PutObject"
               ],
               "Resource": "arn:aws:s3:::your-bucket-name/*"
           },
           {
               "Effect": "Allow",
               "Action": [
                   "rekognition:DetectLabels"
               ],
               "Resource": "*"
           },
           {
               "Effect": "Allow",
               "Action": [
                   "logs:CreateLogGroup",
                   "logs:CreateLogStream",
                   "logs:PutLogEvents"
               ],
               "Resource": "*"
           }
       ]
   }
```

3. **S3トリガー設定**
   - イベントタイプ: `s3:ObjectCreated:*`
   - プレフィックス: `images/`
   - サフィックス: `.jpg` (必要に応じて)

### 動作確認
1. S3の`images/`フォルダに画像をアップロード
2. Lambdaが自動実行
3. `labelresult/`フォルダに`画像名.json`が作成される

### 結果JSONの例
```json
{
  "image": "images/sample.jpg",
  "labels": [
    {
      "Name": "Person",
      "Confidence": 99.8
    },
    {
      "Name": "Smile",
      "Confidence": 95.3
    }
  ]
}
```

---

## templates/index.html (共通)
```html
<!DOCTYPE html>
<html>
<head>
    <title>画像アップロード</title>
</head>
<body>
    <h1>画像アップロード</h1>
    <form method="POST" enctype="multipart/form-data">
        <input type="file" name="file" accept="image/*" required>
        <button type="submit">アップロード</button>
    </form>
</body>
</html>
```

---

## CSS設定方法

### プロジェクト構造
```
project/
├── app.py
├── templates/
│   └── index.html
└── static/
    └── style.css
```

### 1. staticフォルダ作成
プロジェクトルートに`static`フォルダを作成

### 2. CSSファイル配置
`static/style.css`を作成
```css
/* static/style.css */
body {
    font-family: sans-serif;
    max-width: 600px;
    margin: 50px auto;
    padding: 20px;
}

h1 {
    color: #333;
}

form {
    border: 2px solid #ddd;
    padding: 20px;
    border-radius: 5px;
}

button {
    background-color: #4CAF50;
    color: white;
    padding: 10px 20px;
    border: none;
    border-radius: 4px;
    cursor: pointer;
}

button:hover {
    background-color: #45a049;
}
```

### 3. HTMLでCSS読み込み
`templates/index.html`のheadタグ内に追加
```html
<link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
```

**ポイント:**
- CSSは必ず`static`フォルダに配置
- `url_for('static', filename='style.css')`で読み込み
- 複数CSSファイルも同様に読み込み可能