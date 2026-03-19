## SmartFarming – AI-Based Multi-Plant & Multi-Disease Detection System

This repository implements the project described in `prd.doc`: a professional-grade, AI-powered agricultural diagnostic system for detecting plant diseases from leaf images and estimating stress from environmental sensors.

The system is split into four main parts:

- **backend**: FastAPI service for image inference and sensor-based stress estimation (online + offline/TFLite modes).
- **frontend**: React-based UI components for uploading images and streaming sensor data.
- **simulation**: Small Python scripts to simulate sensor readings and image uploads.
- **model_training**: Google Colab notebook for training and exporting the TensorFlow and TensorFlow Lite models.

---

### 1. Backend (FastAPI)

- Entry point: `backend/app/main.py`
- Image routes: `backend/app/routes/image.py`
- Sensor routes: `backend/app/routes/sensor.py`
- Prediction utilities:
  - `backend/app/utils/predict_h5.py` – online/cloud `.h5` model
  - `backend/app/utils/predict_tflite.py` – offline `.tflite` model (Raspberry Pi)
- Logging DB: `backend/app/database.py` (MongoDB via Motor)

**Install and run (local PC):**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run API:
./run_local.sh             # on macOS/Linux
# or (Windows):
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**MongoDB setup (local):**

- Start MongoDB locally (MongoDB Community Server) or via Docker.
- Configure:
  - `MONGODB_URI` (default: `mongodb://localhost:27017`)
  - `MONGODB_DB_NAME` (default: `smartfarming`)

The main endpoints are:

- `POST /image/predict?offline=false|true` – upload a leaf image and get disease + health metrics.
- `POST /sensor/ingest` – send sensor readings and get a stress level + health score.

---

### 2. Frontend (React)

The frontend focuses on two reusable components:

- `frontend/src/components/ImageUpload.js` – file picker + result display for leaf disease inference.
- `frontend/src/components/SensorFeed.js` – simple form/UI to send sensor readings and see stress estimation.

**Install dependencies:**

```bash
cd frontend
npm install
```

You can wire these components into any React app (e.g. create a small `App.js` that renders both). Configure the backend URL via `REACT_APP_API_BASE` or let it default to `http://localhost:8000`.

---

### 3. Simulation Scripts

Located in `simulation/`:

- `send_fake_sensor.py` – sends random but realistic sensor values to `/sensor/ingest`.
- `upload_image_sim.py` – uploads a local leaf image file to `/image/predict`.

Run them from the repo root (with the backend already running):

```bash
python simulation/send_fake_sensor.py
python simulation/upload_image_sim.py path/to/leaf.jpg
```

These scripts are useful for quick testing without the frontend.

---

### 4. Model Training (Google Colab)

The notebook `model_training/colab_notebook.ipynb` is designed for **Google Colab**:

- Uses transfer learning (e.g. EfficientNet/MobileNet) on your leaf dataset.
- Targets **>85%** validation accuracy as required in the PRD.
- Exports:
  - `leaf_model.h5` – full TensorFlow model for cloud/PC.
  - `leaf_model.tflite` – optimized TFLite model for Raspberry Pi.

**Integration with backend:**

1. Train and export models in Colab.
2. Download `leaf_model.h5` and `leaf_model.tflite`.
3. Create `backend/models/` (if not present) and copy both files there.
4. Update `predict_h5.py` / `predict_tflite.py` to load and run the real models instead of the current mock logic.

---

### 5. Online vs Offline (Edge) Inference

The system is designed to support:

- **Online mode** – backend running in the cloud or a powerful PC using the `.h5` model.
- **Offline mode** – Raspberry Pi or similar device using `.tflite`.

The `offline` query parameter in `/image/predict` selects between these modes, so the frontend and simulation tools can switch seamlessly, satisfying the PRD requirement for automatic offline fallback.

---

### 6. Next Steps / Customization

- Replace the mock prediction logic in `predict_h5.py` and `predict_tflite.py` with your trained models.
- Extend `database.py` and the routers to log predictions and sensor readings for analytics.
- Enhance the React UI into a full dashboard (multiple plants, history charts, multilingual support, etc.).

