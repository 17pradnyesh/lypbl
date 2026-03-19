import React, { useState, useEffect } from "react";
import axios from "axios";

// In this simple Webpack setup we don't have `process.env` in the browser bundle,
// so we just default to the local backend URL. Change this if you deploy elsewhere.
const API_BASE = "http://localhost:8000";

export function SensorFeed({ externalSnapshot = null }) {
  const [snapshot, setSnapshot] = useState(null);
  // Update local snapshot when parent provides an external snapshot (e.g., after prediction)
  useEffect(() => {
    if (externalSnapshot) {
      setSnapshot(externalSnapshot);
    }
  }, [externalSnapshot]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchLatest = async () => {
    setLoading(true);
    setError(null);
    try {
      // Show latest sensor snapshot from the backend.
      // After the user clicks "Predict", the backend inserts a (demo-correlated) snapshot
      // so this panel also becomes meaningful even without real IoT hardware.
      const response = await axios.get(`${API_BASE}/sensor/latest`);
      setSnapshot(response.data || null);
    } catch (err) {
      console.error(err);
      setError("Failed to fetch latest sensor data. Check backend and network.");
    } finally {
      setLoading(false);
    }
  };

  const badge = (() => {
    if (!snapshot) return { label: "No data", bg: "#f3f4f6", fg: "#374151" };
    if (snapshot.stress_level === "Low") return { label: "Low stress", bg: "#ecfdf3", fg: "#027a48" };
    if (snapshot.stress_level === "Moderate") return { label: "Moderate stress", bg: "#fffaeb", fg: "#b54708" };
    return { label: "Severe stress", bg: "#fef3f2", fg: "#b42318" };
  })();

  return (
    <section
      style={{
        border: "1px solid rgba(15, 23, 42, 0.08)",
        padding: 18,
        borderRadius: 14,
        background: "linear-gradient(180deg, rgba(241, 245, 249, 0.7), rgba(255, 255, 255, 1))",
      }}
    >
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 18 }}>Live Sensor Health (IoT)</h2>
          <p style={{ margin: "6px 0 0", color: "#475569", fontSize: 13 }}>
            This is read-only. Click to retrieve the latest sensor reading when needed.
          </p>
        </div>
        <span
          style={{
            alignSelf: "center",
            padding: "6px 10px",
            borderRadius: 999,
            background: badge.bg,
            color: badge.fg,
            fontSize: 12,
            border: "1px solid rgba(15, 23, 42, 0.08)",
            whiteSpace: "nowrap",
          }}
        >
          {badge.label}
        </span>
      </div>

      <div style={{ display: "flex", gap: 10, alignItems: "center", marginTop: 14 }}>
        <button
          type="button"
          onClick={fetchLatest}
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
          }}
        >
          {loading ? "Checking…" : "Check latest"}
        </button>
        {snapshot?.created_at && (
          <span style={{ fontSize: 12, color: "#64748b" }}>
            Last updated: {new Date(snapshot.created_at).toLocaleString()}
          </span>
        )}
      </div>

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

      {!snapshot && !error && (
        <div
          style={{
            marginTop: 14,
            padding: 14,
            borderRadius: 12,
            border: "1px dashed rgba(15, 23, 42, 0.18)",
            color: "#64748b",
            fontSize: 13,
          }}
        >
          No sensor data loaded yet. Click <strong>Check latest</strong>.
        </div>
      )}

      {snapshot && (
        <div style={{ marginTop: 14 }}>
          {/* Compute safe display values to avoid calling toFixed on undefined */}
          {(() => {
            const t = snapshot.temperature_c;
            const h = snapshot.humidity_percent;
            const s = snapshot.soil_moisture;
            const l = snapshot.light_lux;
            // backend uses sensor_health_score field name
            const health = snapshot.sensor_health_score ?? snapshot.health_score ?? null;

            const tempDisplay = typeof t === "number" ? `${t.toFixed(1)} °C` : "—";
            const humDisplay = typeof h === "number" ? `${h.toFixed(1)} %` : "—";
            const soilDisplay = typeof s === "number" ? s.toFixed(2) : "—";
            const lightDisplay = typeof l === "number" ? `${Math.round(l)} lux` : "—";
            const healthDisplay = typeof health === "number" ? `${health.toFixed(1)} / 100` : "—";

            return (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 10 }}>
                  <Metric label="Temperature" value={tempDisplay} />
                  <Metric label="Humidity" value={humDisplay} />
                  <Metric label="Soil moisture" value={soilDisplay} />
                  <Metric label="Light" value={lightDisplay} />
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 10, marginTop: 10 }}>
                  <Metric label="Plant health score" value={healthDisplay} accent />
                  <Metric label="Stress level" value={snapshot.stress_level ?? "—"} />
                </div>
              </>
            );
          })()}

          <div
            style={{
              marginTop: 10,
              padding: 12,
              borderRadius: 12,
              border: "1px solid rgba(15, 23, 42, 0.08)",
              background: "white",
            }}
          >
            <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>Recommendation</div>
            <div style={{ fontSize: 14, color: "#0f172a", fontWeight: 600 }}>
              {snapshot.recommendation}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

export default SensorFeed;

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

