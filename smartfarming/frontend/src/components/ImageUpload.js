import React, { useState } from "react";
import axios from "axios";

// In this simple Webpack setup we don't have `process.env` in the browser bundle,
// so we just default to the local backend URL. Change this if you deploy elsewhere.
const API_BASE = "http://localhost:8000";

export function ImageUpload({ onSensorSnapshot }) {
  const [file, setFile] = useState(null);
  const [offline, setOffline] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handlePiCapture = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await axios.get(
        `${API_BASE}/image/pi/plant-health?offline=${offline}&demo_sensor=true&include_image=true`
      );
      setResult(response.data);
      if (onSensorSnapshot && response.data && response.data.sensor_snapshot) {
        try {
          onSensorSnapshot(response.data.sensor_snapshot);
        } catch (e) {
          // ignore
        }
      }
    } catch (err) {
      console.error(err);
      setError("Failed to capture from Raspberry Pi. Check PI_CAMERA_SNAPSHOT_URL and backend.");
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (event) => {
    setFile(event.target.files?.[0] ?? null);
    setResult(null);
    setError(null);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (!file) {
      setError("Please select a leaf image first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    setError(null);

    try {
      const response = await axios.post(
        `${API_BASE}/image/plant-health?offline=${offline}&demo_sensor=true`,
        formData,
        {
          headers: { "Content-Type": "multipart/form-data" },
        }
      );
      setResult(response.data);
      if (onSensorSnapshot && response.data && response.data.sensor_snapshot) {
        try {
          onSensorSnapshot(response.data.sensor_snapshot);
        } catch (e) {
          // ignore
        }
      }
    } catch (err) {
      console.error(err);
      setError("Failed to get plant health. Check backend and network.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section
      style={{
        border: "1px solid rgba(15, 23, 42, 0.08)",
        padding: 18,
        borderRadius: 14,
        background: "white",
      }}
    >
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>Leaf Disease Detection</h2>
          <p style={{ margin: "6px 0 0", color: "#475569", fontSize: 13 }}>
            Upload a leaf image. The backend returns disease, confidence, severity, and health score.
          </p>
        </div>
        <span
          style={{
            alignSelf: "center",
            padding: "6px 10px",
            borderRadius: 999,
            background: offline ? "#eef2ff" : "#f1f5f9",
            color: offline ? "#4338ca" : "#334155",
            fontSize: 12,
            border: "1px solid rgba(15, 23, 42, 0.08)",
            whiteSpace: "nowrap",
          }}
        >
          {offline ? "Offline (TFLite)" : "Online (.h5)"}
        </span>
      </div>

      <form onSubmit={handleSubmit}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 10, marginTop: 14 }}>
          <div
            style={{
              padding: 12,
              borderRadius: 12,
              border: "1px dashed rgba(15, 23, 42, 0.18)",
              background: "linear-gradient(180deg, rgba(241, 245, 249, 0.6), rgba(255, 255, 255, 1))",
            }}
          >
            <input type="file" accept="image/*" onChange={handleFileChange} />
            {file && (
              <div style={{ marginTop: 8, fontSize: 12, color: "#64748b" }}>
                Selected: <strong style={{ color: "#0f172a" }}>{file.name}</strong>
              </div>
            )}
          </div>

          <label style={{ display: "flex", gap: 10, alignItems: "center", color: "#334155", fontSize: 13 }}>
            <input
              type="checkbox"
              checked={offline}
              onChange={(e) => setOffline(e.target.checked)}
            />
            Use offline (TensorFlow Lite) model
          </label>

          <button
            type="submit"
            disabled={loading}
            style={{
              cursor: loading ? "not-allowed" : "pointer",
              border: "1px solid rgba(15, 23, 42, 0.12)",
              background: loading ? "#f1f5f9" : "#0f172a",
              color: loading ? "#334155" : "white",
              padding: "10px 12px",
              borderRadius: 10,
              fontWeight: 600,
              fontSize: 13,
              width: "fit-content",
            }}
          >
            {loading ? "Predicting…" : "Predict"}
          </button>

          <button
            type="button"
            disabled={loading}
            onClick={handlePiCapture}
            style={{
              cursor: loading ? "not-allowed" : "pointer",
              border: "1px solid rgba(15, 23, 42, 0.12)",
              background: "white",
              color: "#0f172a",
              padding: "10px 12px",
              borderRadius: 10,
              fontWeight: 700,
              fontSize: 13,
              width: "fit-content",
            }}
            title="Requires backend env PI_CAMERA_SNAPSHOT_URL"
          >
            {loading ? "Working…" : "Capture from Pi"}
          </button>
        </div>
      </form>

      {error && (
        <div
          style={{
            marginTop: 12,
            padding: 10,
            borderRadius: 10,
            background: "#fef2f2",
            border: "1px solid rgba(185, 28, 28, 0.18)",
            color: "#991b1b",
            fontSize: 13,
          }}
        >
          {error}
        </div>
      )}

      {result && (
        <div style={{ marginTop: 14 }}>
          {result.image && result.image.base64 && (
            <div style={{ marginBottom: 12 }}>
              <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>Captured / Uploaded Image</div>
              <img
                src={`data:${result.image.content_type};base64,${result.image.base64}`}
                alt="Leaf"
                style={{
                  width: "100%",
                  maxHeight: 280,
                  objectFit: "cover",
                  borderRadius: 12,
                  border: "1px solid rgba(15, 23, 42, 0.08)",
                  background: "#fff",
                }}
              />
            </div>
          )}

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              marginBottom: 10,
            }}
          >
            <div>
              <div style={{ fontSize: 12, color: "#64748b", marginBottom: 4 }}>Overall Plant Health</div>
              <div style={{ fontSize: 26, fontWeight: 800, color: "#0f172a" }}>
                {result.overall.overall_health_score.toFixed(1)} / 100
              </div>
              <div style={{ fontSize: 13, color: "#475569", fontWeight: 600 }}>
                {result.overall.overall_status}
              </div>
            </div>

            <Metric
              label="Plant health score (disease + sensors)"
              value={`${result.overall.overall_health_score.toFixed(1)} / 100`}
              accent
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 10 }}>
            <Metric label="Plant" value={result.disease_prediction.plant} />
            <Metric label="Disease" value={result.disease_prediction.disease} />
            <Metric label="Confidence" value={`${(result.disease_prediction.confidence * 100).toFixed(1)}%`} />
            <Metric label="Severity" value={result.disease_prediction.severity} />
          </div>
          <div style={{ marginTop: 10 }}>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 10 }}>
              <Metric
                label="Disease health score"
                value={`${result.disease_prediction.disease_health_score.toFixed(1)} / 100`}
                accent
              />
              <Metric
                label="Sensor stress"
                value={result.sensor_snapshot ? result.sensor_snapshot.stress_level : "No sensor data"}
              />
              <Metric
                label="Sensor health score"
                value={
                  result.sensor_snapshot
                    ? `${result.sensor_snapshot.sensor_health_score.toFixed(1)} / 100`
                    : "—"
                }
              />
              <Metric
                label="Recommendation"
                value={result.sensor_snapshot ? result.sensor_snapshot.recommendation : "—"}
              />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

export default ImageUpload;

function Metric({ label, value, accent = false }) {
  return (
    <div
      style={{
        padding: 12,
        borderRadius: 12,
        border: "1px solid rgba(15, 23, 42, 0.08)",
        background: "white",
      }}
    >
      <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 16, fontWeight: 700, color: accent ? "#0f766e" : "#0f172a" }}>{value}</div>
    </div>
  );
}

