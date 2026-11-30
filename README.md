# Cloud-Based Student Performance Prediction and Analytics System
Cloud Computing Lab – Project 25

## 1. Project overview
A Flask website that accepts a student's academic details, predicts final marks
with a Linear Regression model (scikit-learn), and shows statistical charts
(Chart.js). Developed on Ubuntu (VirtualBox) and hosted on Amazon EC2.
A "Resource Monitor" page shows live CPU / memory / disk usage to demonstrate
computational resource utilization.

**Architecture**

```
Browser  --HTTP-->  [EC2: Nginx :80] --> [Gunicorn :5000] --> Flask app
                                                         |--> model.pkl (ML model)
                                                         |--> students.csv (dataset)
                                                         |--> psutil (resource stats)
```

**Project files**

| File | Purpose |
|---|---|
| generate_data.py | Creates the dataset `students.csv` (600 records) |
| train_model.py | Preprocessing + training + evaluation, saves `model.pkl` |
| app.py | Flask web app + JSON API + resource monitor API |
| templates/ | HTML pages (predict, result, analytics, resources) |
| requirements.txt | Python dependencies |

---

## PART A – Develop on Ubuntu in VirtualBox

### Step 1: Create the VM
1. Install VirtualBox (virtualbox.org) and download the Ubuntu 22.04/24.04 Desktop ISO.
2. VirtualBox → **New** → Name: `ubuntu-lab`, select the ISO, RAM **2048 MB+**, 2 CPUs, disk **20 GB**.
3. Start the VM and install Ubuntu. (Take a screenshot of the running VM for your report.)

### Step 2: Install tools (Ubuntu terminal)
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git
```

### Step 3: Set up the project
Copy the `student_predictor` folder into the VM (drag-and-drop with Guest Additions, a shared folder, or `git clone`).
```bash
cd student_predictor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 4: Data preprocessing and model training
```bash
python generate_data.py     # creates students.csv
python train_model.py       # trains and saves model.pkl
```
Expected output: R² ≈ 0.87, MAE ≈ 3.4 marks. Screenshot this.

What the preprocessing does (explain in viva): removes duplicates and invalid
marks, fills missing values with the column mean (SimpleImputer), scales
features (StandardScaler), splits 80% train / 20% test.

### Step 5: Run locally and test
```bash
python app.py
```
Open `http://localhost:5000` in the VM's browser. Test:
- **Predict** page – enter values, see the prediction and charts.
- **Analytics** page – histogram, grade split, scatter plot, correlations.
- **Resource Monitor** page – live CPU/memory graph.

---

## PART B – Deploy on Amazon EC2

### Step 6: Launch the EC2 instance
1. AWS Console → **EC2 → Launch instance**.
2. Name: `student-predictor`. AMI: **Ubuntu Server 22.04 LTS** (Free tier eligible).
3. Instance type: **t2.micro** or **t3.micro** (free tier).
4. Key pair: **Create new** → `student-key` (.pem) → download and keep safe.
5. Network settings → **Edit** → Security group rules:
   - SSH (22) – source: **My IP**
   - HTTP (80) – source: Anywhere (0.0.0.0/0)
   - Custom TCP (5000) – source: Anywhere (optional, for quick testing)
6. Storage: 8–10 GB → **Launch instance**. Note the **Public IPv4 address**.

### Step 7: Connect via SSH
```bash
chmod 400 student-key.pem
ssh -i student-key.pem ubuntu@<EC2_PUBLIC_IP>
```

### Step 8: Install and upload
On EC2:
```bash
sudo apt update
sudo apt install -y python3-pip python3-venv nginx
```
From your VM (new terminal), upload the project:
```bash
scp -i student-key.pem -r student_predictor ubuntu@<EC2_PUBLIC_IP>:~/
```

### Step 9: Set up and test on EC2
```bash
cd ~/student_predictor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python generate_data.py && python train_model.py
python app.py
```
Visit `http://<EC2_PUBLIC_IP>:5000` – the site should load. Press Ctrl+C to stop.

### Step 10: Run the app as a service with Gunicorn
```bash
sudo tee /etc/systemd/system/student.service > /dev/null <<EOF
[Unit]
Description=Student Performance App
After=network.target

[Service]
User=$USER
WorkingDirectory=$HOME/student_predictor
ExecStart=$HOME/student_predictor/venv/bin/gunicorn -w 2 -b 127.0.0.1:5000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now student
sudo systemctl status student --no-pager
```
The service should show **active (running)**. Check that the app responds:
```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:5000/
```
Expected output: `200`.

### Step 11: Put Nginx in front
```bash
sudo tee /etc/nginx/sites-available/student > /dev/null <<'EOF'
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/student /etc/nginx/sites-enabled/student
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx
```
Open `http://<EC2_PUBLIC_IP>` – your cloud-hosted site is live.

### Step 12: Show resource utilization (the "computational resource" part)
- Open the **Resource Monitor** page on the live site.
- In the terminal: `htop` (install with `sudo apt install htop`), `free -m`, `df -h`.
- In the AWS Console → EC2 → your instance → **Monitoring** tab: CPU utilization, network in/out.
- Optional load test: `sudo apt install apache2-utils` then
  `ab -n 500 -c 20 http://<EC2_PUBLIC_IP>/analytics` and watch CPU rise.

### Step 13: JSON prediction API (service demo)
```bash
curl -X POST http://<EC2_PUBLIC_IP>/api/predict \
  -H "Content-Type: application/json" \
  -d '{"attendance":85,"study_hours":4,"previous_marks":70,"assignment_score":75,"sleep_hours":7}'
```

### Step 14: Stop to avoid charges
When finished: EC2 Console → Instance state → **Stop** (or **Terminate** when the project is graded).

---

## Screenshots to include in your report
1. VirtualBox VM running Ubuntu
2. Terminal showing training output (R², MAE)
3. Prediction page and result page with charts
4. Analytics page
5. EC2 instance launch / running state and security group
6. SSH session on EC2
7. Live site opened using the EC2 public IP
8. Resource Monitor page + EC2 Monitoring tab

## Likely viva questions
- **Why Linear Regression?** Simple, fast, interpretable; a good baseline for numeric prediction.
- **What is R²/MAE?** R² = share of variance explained; MAE = average prediction error in marks.
- **Why Nginx + Gunicorn?** Flask's dev server isn't for production; Gunicorn runs the app, Nginx handles web traffic.
- **Which cloud service model is this?** EC2 is IaaS.
- **Why a security group?** Virtual firewall controlling inbound/outbound traffic.
- **Limitations / future work:** synthetic data; try Random Forest; add login and database (RDS); use S3 for datasets; auto scaling.

## Note on the dataset
`generate_data.py` creates synthetic data so the project runs anywhere. For
better marks, download the real "Student Performance" dataset from the UCI
repository, map its columns to the five features, and re-run `train_model.py`.
