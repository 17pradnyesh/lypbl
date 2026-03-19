import React, { useState } from "react";
import ImageUpload from "./components/ImageUpload";
import SensorFeed from "./components/SensorFeed";

export default function App() {
  const [sensorSnapshot, setSensorSnapshot] = useState(null);

  return (
    <div
      style={{
        minHeight: "100vh",
        fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        background: "linear-gradient(135deg, #f8fafc, #eef2ff)",
        padding: "28px 16px",
      }}
    >
      <div
        style={{
          maxWidth: 1040,
          margin: "0 auto",
          background: "rgba(255, 255, 255, 0.9)",
          borderRadius: 18,
          boxShadow: "0 18px 60px rgba(15, 23, 42, 0.08)",
          padding: 22,
          border: "1px solid rgba(15, 23, 42, 0.08)",
          backdropFilter: "blur(8px)",
        }}
      >
        <header style={{ marginBottom: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "baseline" }}>
            <h1 style={{ margin: 0, fontSize: 22, letterSpacing: "-0.02em" }}>
              SmartFarming
            </h1>
            <span style={{ fontSize: 12, color: "#64748b" }}>
              Image diagnosis + IoT sensor health
            </span>
          </div>
          <p style={{ margin: "10px 0 0", color: "#475569", fontSize: 13 }}>
            Upload a leaf image anytime. Sensor health is retrieved on demand from the latest IoT reading.
          </p>
        </header>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
            gap: 16,
          }}
        >
          {/* ImageUpload will call onSensorSnapshot when a prediction contains sensor data */}
          <ImageUpload onSensorSnapshot={(s) => setSensorSnapshot(s)} />
          {/* SensorFeed displays latest snapshot and also accepts external updates */}
          <SensorFeed externalSnapshot={sensorSnapshot} />
        </div>
      </div>
    </div>
  );
}

