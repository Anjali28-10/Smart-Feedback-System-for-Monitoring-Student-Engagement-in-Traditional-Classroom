# 📊 Smart Student Engagement Monitoring System

A comprehensive Django-based web application that uses AI and computer vision to analyze classroom CCTV footage and monitor student engagement in real-time.

## ✨ Features

- **🎥 Video Upload & Processing**: Upload classroom videos for automated analysis
- **🤖 AI-Powered Detection**: Detect behaviors like:
  - Mobile phone usage
  - Sleeping/Head down
  - Walking
  - Talking
  - Attentiveness
- **📊 Beautiful Analytics Dashboard**: Real-time statistics with Chart.js visualizations
- **👥 Student Management**: Add and manage students via Django admin
- **📑 Report Generation**: Generate PDF and Excel reports with detailed analytics
- **💎 Premium UI**: Glassmorphism design with smooth animations
- **📱 Responsive Design**: Works on all devices

## 🛠️ Tech Stack

- **Backend**: Django 4.2
- **Frontend**: HTML, CSS, JavaScript, Chart.js
- **AI/ML**: YOLOv8, MediaPipe, OpenCV
- **Database**: SQLite (default) / PostgreSQL
- **Task Queue**: Celery + Redis (for async processing)

## 📋 Prerequisites

- Python 3.8+
- pip (Python package manager)
- (Optional) Redis server for background processing

## 🚀 Quick Start

### 1. Clone & Navigate
```bash
cd "c:\Users\Admin\Desktop\cccoddee\students Emgaments Detection"
```

### 2. Activate Virtual Environment
```bash
.\venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Migrations
```bash
python manage.py migrate
```

### 5. Create Superuser
```bash
python manage.py createsuperuser
```
Follow the prompts to create an admin account.

### 6. Run Development Server
```bash
python manage.py runserver
```

The application will be available at: **http://127.0.0.1:8000/**

## 📱 Usage Guide

### 1. Add Students
- Go to **Admin Panel**: http://127.0.0.1:8000/admin/
- Login with your superuser credentials
- Navigate to **Students** → **Add Student**
- Fill in student details (ID, Name, Photo)
- Optionally set seating position for better tracking

### 2. Upload Video
- Go to **Upload Video** page
- Provide a session title
- Drag & drop or select a classroom video file
- Supported formats: MP4, AVI, MOV, MKV (Max 500MB)
- Click **Start Analysis**

### 3. Monitor Processing
- You'll be redirected to the processing status page
- Progress updates in real-time
- Once complete, click **View Results**

### 4. View Results
- See comprehensive analytics:
  - Behavior distribution (pie chart)
  - Timeline of engagement
  - Student-wise breakdown
- Generate PDF/Excel reports

### 5. Generate Reports
- From the results page, generate detailed reports
- Download PDF or Excel format
- Share with stakeholders

## 🎨 Design System

The UI uses a premium design system with:
- **Glassmorphism effects**
- **Smooth micro-animations**
- **Vibrant gradient colors**
- **Inter & Outfit fonts** (Google Fonts)
- **Chart.js** for beautiful data visualizations

## 📁 Project Structure

```
students Emgaments Detection/
├── engagement_monitor/      # Django project settings
├── students/               # Student management app
├── monitoring/             # Video processing & detection
├── reports/                # Report generation
├── static/                 # CSS, JavaScript, images
│   ├── css/
│   │   ├── main.css       # Design system & global styles
│   │   ├── dashboard.css  # Dashboard styles
│   │   └── upload.css     # Upload/processing styles
│   └── js/
│       └── main.js        # JavaScript utilities
├── templates/              # HTML templates
│   ├── base.html          # Base template
│   ├── dashboard.html     # Main dashboard
│   ├── upload.html        # Video upload page
│   └── processing.html    # Processing status
├── media/                  # User uploads
│   ├── videos/            # Original videos
│   ├── processed/         # Processed videos
│   ├── students/          # Student photos
│   └── reports/           # Generated reports
└── ml_models/             # AI model files
```

## 🔧 Configuration

### Database
By default, SQLite is used. To use PostgreSQL:
1. Install `psycopg2-binary`
2. Update `DATABASES` in `engagement_monitor/settings.py`

### Media Files
- Max upload size: 500MB
- Configured in `settings.py`:
  - `DATA_UPLOAD_MAX_MEMORY_SIZE`
  - `FILE_UPLOAD_MAX_MEMORY_SIZE`

### Background Processing (Optional)
For production, set up Celery + Redis:

1. Install Redis
2. Start Redis server
3. Create `celery.py` in project root
4. Run Celery worker:
```bash
celery -A engagement_monitor worker -l info
```

## 📊 Detection System

### Computer Vision Pipeline
1. **Person Detection**: YOLOv8 detects students in frame
2. **Behavior Classification**:
   - **Mobile Phone**: YOLO phone detection
   - **Sleeping**: MediaPipe pose estimation (head angle)
   - **Walking/Talking**: Motion & gesture analysis
3. **Tracking**: Multi-frame person tracking
4. **Student Identification**: Position-based mapping

### Customization
- Adjust `process_every_n_frames` in session settings to optimize performance
- Fine-tune confidence thresholds in `monitoring/detector.py`

## 🎯 Future Enhancements

- [ ] Face recognition for automatic student identification
- [ ] Real-time CCTV streaming support
- [ ] Advanced analytics (attention heatmaps)
- [ ] Email notifications for reports
- [ ] Multi-language support
- [ ] Mobile app integration

## 🐛 Troubleshooting

### Issue: Video upload fails
- **Check**: File size under 500MB
- **Check**: Supported format (MP4, AVI, MOV, MKV)
- **Solution**: Compress video or try different format

### Issue: Processing stuck
- **Check**: Is video too long? (>30 mins may take time)
- **Solution**: Use shorter clips for testing

### Issue: Static files not loading
```bash
python manage.py collectstatic
```

### Issue: Database errors
```bash
python manage.py makemigrations
python manage.py migrate
```

## 📞 Support

For issues or questions:
1. Check the Admin Panel for logs
2. Review Django server console output
3. Check media folder permissions

## 📝 License

This project is for educational and monitoring purposes. Ensure compliance with privacy laws when recording classroom footage.

## 🎓 Credits

Developed using:
- Django Framework
- YOLOv8 by Ultralytics
- MediaPipe by Google
- Chart.js for visualizations

---

**Happy Monitoring! 📊✨**

For best results, ensure good lighting and camera positioning in classroom footage.
