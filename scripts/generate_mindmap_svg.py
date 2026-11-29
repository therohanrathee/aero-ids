#!/usr/bin/env python3
"""
Generates the comprehensive vector SVG mindmap:
  docs/system_architecture_mindmap.svg
Updates:
  - Clean, high-contrast LIGHT background for Layer 4 (eliminates dark background for print visibility)
  - Color-coded decision logic (soft red for Sim failure, soft green for Live fail-safe trigger)
"""

import os

SVG_CONTENT = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 620" width="100%" height="100%">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
    </marker>
    <marker id="arrow-blue" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7" />
    </marker>
    <marker id="arrow-purple" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#7c3aed" />
    </marker>
    <marker id="arrow-red" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626" />
    </marker>
    <marker id="arrow-green" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#16a34a" />
    </marker>
    <filter id="shadow" x="-3%" y="-4%" width="106%" height="108%" filterUnits="userSpaceOnUse">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.06"/>
    </filter>
  </defs>

  <style>
    .title-text { font-family: 'Inter', -apple-system, sans-serif; font-size: 11px; font-weight: 700; }
    .body-text  { font-family: 'Inter', -apple-system, sans-serif; font-size: 9.5px; fill: #334155; }
    .bold-text  { font-family: 'Inter', -apple-system, sans-serif; font-size: 9.5px; font-weight: 700; }
    .mono-text  { font-family: 'JetBrains Mono', monospace; font-size: 8.5px; }
    .badge-text { font-family: 'Inter', -apple-system, sans-serif; font-size: 8px; font-weight: 700; text-transform: uppercase; }
  </style>

  <!-- Background Base -->
  <rect width="960" height="620" fill="#f8fafc" rx="8" stroke="#e2e8f0" stroke-width="1.5"/>

  <!-- ======================================================================== -->
  <!-- LAYER 1: DATA SOURCES (Top Row)                                          -->
  <!-- ======================================================================== -->

  <!-- Top Container: Raw Telemetry Logs -->
  <rect x="25" y="20" width="910" height="110" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1" filter="url(#shadow)"/>
  <rect x="25" y="20" width="910" height="24" rx="6" fill="#f1f5f9"/>
  <text x="40" y="36" class="title-text" fill="#0f172a">LAYER 1: RAW FLIGHT TELEMETRY DATASET (.ulg BINARY LOGS DIRECTLY FROM STORAGE)</text>

  <!-- Left Source: Simulated SITL Data -->
  <rect x="40" y="52" width="420" height="68" rx="5" fill="#f5f3ff" stroke="#c4b5fd" stroke-width="1.2"/>
  <rect x="50" y="60" width="130" height="16" rx="3" fill="#7c3aed"/>
  <text x="56" y="72" class="badge-text" fill="#ffffff">SIMULATED SITL LOGS</text>
  <text x="190" y="72" class="bold-text" fill="#6b21a8">41,385 Synchronized Epochs</text>
  <text x="52" y="90" class="body-text">• Airframes: PX4 VTOL Standard, Tailsitter, Standard Plane (10 SITL flights)</text>
  <text x="52" y="105" class="body-text">• Attack Modeling: Discrete coordinate step offsets with ideal Gaussian noise</text>

  <!-- Right Source: Real Physical Data -->
  <rect x="500" y="52" width="420" height="68" rx="5" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1.2"/>
  <rect x="510" y="60" width="135" height="16" rx="3" fill="#0284c7"/>
  <text x="516" y="72" class="badge-text" fill="#ffffff">REAL PHYSICAL LOGS</text>
  <text x="655" y="72" class="bold-text" fill="#0369a1">12,074 Synchronized Epochs</text>
  <text x="512" y="90" class="body-text">• Physical Quadcopter: Benign (4,919 ep), HackRF Spoofing (2,718 ep), Jamming (4,437 ep)</text>
  <text x="512" y="105" class="body-text">• Real RF Physics: RF phase shift, 0.2 m/s micro-drifts, 10–15 m/s² motor vibrations</text>

  <!-- Connectors Layer 1 -> Layer 2 -->
  <path d="M 250 120 L 250 155 L 430 155 L 430 170" fill="none" stroke="#7c3aed" stroke-width="2" marker-end="url(#arrow-purple)"/>
  <path d="M 710 120 L 710 155 L 530 155 L 530 170" fill="none" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-blue)"/>


  <!-- ======================================================================== -->
  <!-- LAYER 2: 20 Hz RESAMPLING & FEATURE SYNCHRONIZATION ENGINE               -->
  <!-- ======================================================================== -->
  <rect x="140" y="172" width="680" height="96" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="1.8" filter="url(#shadow)"/>
  <rect x="140" y="172" width="680" height="22" rx="6" fill="#e0f2fe"/>
  <text x="155" y="187" class="title-text" fill="#0369a1">LAYER 2: 20 Hz MULTI-RATE SYNCHRONIZATION ENGINE (pyulog Binary Parser)</text>

  <!-- Four Topic Bubbles -->
  <rect x="155" y="202" width="150" height="56" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="162" y="217" class="bold-text" fill="#0f172a">sensor_combined</text>
  <text x="162" y="230" class="body-text">Native: ~250 Hz (IMU)</text>
  <text x="162" y="244" class="mono-text" fill="#64748b">accel (a_xyz), gyro (w_xyz)</text>

  <rect x="315" y="202" width="150" height="56" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="322" y="217" class="bold-text" fill="#0f172a">vehicle_attitude</text>
  <text x="322" y="230" class="body-text">Native: ~100 Hz</text>
  <text x="322" y="244" class="mono-text" fill="#64748b">q0..q3, roll/pitch/yaw</text>

  <rect x="475" y="202" width="160" height="56" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="482" y="217" class="bold-text" fill="#0f172a">vehicle_local_position</text>
  <text x="482" y="230" class="body-text">Native: ~50 Hz (EKF2)</text>
  <text x="482" y="244" class="mono-text" fill="#64748b">local x,y,z, vx,vy,vz</text>

  <rect x="645" y="202" width="165" height="56" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>
  <text x="652" y="217" class="bold-text" fill="#0f172a">vehicle_gps_position</text>
  <text x="652" y="230" class="body-text">Native: ~10 Hz (GNSS)</text>
  <text x="652" y="244" class="mono-text" fill="#64748b">lat, lon, alt, eph, epv</text>

  <!-- Connectors Layer 2 -> Layer 3 -->
  <path d="M 330 268 L 330 300 L 250 300 L 250 315" fill="none" stroke="#7c3aed" stroke-width="2" marker-end="url(#arrow-purple)"/>
  <path d="M 630 268 L 630 300 L 710 300 L 710 315" fill="none" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow-blue)"/>


  <!-- ======================================================================== -->
  <!-- LAYER 3: PARALLEL TRAINING & EVALUATION PIPELINES                        -->
  <!-- ======================================================================== -->

  <!-- PIPELINE 1 (LEFT): SIM-TO-REAL BENCHMARK (uav_sim_to_real_model.pt) -->
  <rect x="25" y="318" width="440" height="185" rx="6" fill="#ffffff" stroke="#c4b5fd" stroke-width="1.5" filter="url(#shadow)"/>
  <rect x="25" y="318" width="440" height="24" rx="6" fill="#ede9fe"/>
  <text x="35" y="334" class="title-text" fill="#5b21b6">PIPELINE 1: SIM-TO-REAL MODEL (uav_sim_to_real_model.pt)</text>

  <rect x="35" y="350" width="420" height="42" rx="4" fill="#f5f3ff" stroke="#ddd6fe" stroke-width="1"/>
  <text x="42" y="364" class="bold-text" fill="#6b21a8">1. Model Training (100% Simulated Data):</text>
  <text x="42" y="377" class="body-text">• Trained on 41,385 simulated epochs using 1D-CNN + BiLSTM (55 shared features)</text>
  <text x="42" y="388" class="body-text">• In-Domain Sim Test Result: Accuracy = 99.67% | F1-Score = 99.50% (High Confidence)</text>

  <rect x="35" y="398" width="420" height="95" rx="4" fill="#fef2f2" stroke="#fecaca" stroke-width="1"/>
  <text x="42" y="412" class="bold-text" fill="#991b1b">2. Zero-Shot Evaluation on Real Physical UAV Flights:</text>
  <text x="42" y="426" class="body-text">• Tested on 12,074 physical epochs (nominal benign, HackRF spoofing, jamming)</text>
  <text x="42" y="440" class="bold-text" fill="#dc2626">• ATTACK RECALL: 0.00% (Missed 1,380 out of 1,380 physical attack epochs!)</text>
  <text x="42" y="454" class="body-text">• Root Cause: Simulators lack real motor vibration harmonics and inject clean steps,</text>
  <text x="42" y="467" class="body-text">  failing to register gradual SDR carrier phase-shift spoofing.</text>
  <text x="42" y="482" class="bold-text" fill="#b91c1c">❌ SCIENTIFIC PROOF OF THE SIM-TO-REAL REALITY GAP</text>


  <!-- PIPELINE 2 (RIGHT): PRODUCTION REAL-TRAINED DETECTOR (uav_live.pt) -->
  <rect x="495" y="318" width="440" height="185" rx="6" fill="#ffffff" stroke="#7dd3fc" stroke-width="1.5" filter="url(#shadow)"/>
  <rect x="495" y="318" width="440" height="24" rx="6" fill="#e0f2fe"/>
  <text x="505" y="334" class="title-text" fill="#0369a1">PIPELINE 2: PRODUCTION MODEL (uav_live.pt)</text>

  <rect x="505" y="350" width="420" height="42" rx="4" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1"/>
  <text x="512" y="364" class="bold-text" fill="#0369a1">1. Model Training (Real Flight Logs):</text>
  <text x="512" y="377" class="body-text">• Trained on real outdoor quadcopter logs (65 physical channels, 5-step rolling window)</text>
  <text x="512" y="388" class="body-text">• Architecture: 1D-CNN (temporal feature extractor) + 2-layer BiLSTM + Dense Classifier</text>

  <rect x="505" y="398" width="420" height="95" rx="4" fill="#f0fdf4" stroke="#bbf7d0" stroke-width="1"/>
  <text x="512" y="412" class="bold-text" fill="#166534">2. Evaluation on Unseen Real Flights (t = 0 to End):</text>
  <text x="512" y="426" class="body-text">• HackRF One GPS Spoofing Flight: Accuracy = 99.89% | Attack Recall = 100.00%</text>
  <text x="512" y="440" class="body-text">• Broadband GPS Jamming Flight: Accuracy = 100.00% | Attack Recall = 100.00%</text>
  <text x="512" y="454" class="body-text">• Nominal Benign Flight: 0 False Alarms across 4,915 epochs (0.000% FAR)</text>
  <text x="512" y="468" class="body-text">• Inference Latency: 0.146 ms / packet (~6,850 packets / second)</text>
  <text x="512" y="482" class="bold-text" fill="#15803d">✔ 100% RECALL ON REAL PHYSICAL HARDWARE ATTACKS</text>


  <!-- ======================================================================== -->
  <!-- LAYER 4: EDGE INTEGRATION & AUTOPILOT FAIL-SAFE TRIGGER (HIGH CONTRAST)   -->
  <!-- ======================================================================== -->
  <path d="M 715 503 L 715 528" fill="none" stroke="#16a34a" stroke-width="2" marker-end="url(#arrow-green)"/>
  <path d="M 245 503 L 245 528" fill="none" stroke="#dc2626" stroke-width="2" marker-end="url(#arrow-red)"/>

  <!-- Outer Container (Clean White with Slate Header) -->
  <rect x="25" y="530" width="910" height="74" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2" filter="url(#shadow)"/>
  <rect x="25" y="530" width="910" height="22" rx="6" fill="#f1f5f9"/>
  <text x="40" y="545" class="title-text" fill="#0f172a">LAYER 4: FLIGHT-LINE DECISION LOGIC &amp; EMBEDDED FAIL-SAFE MITIGATION</text>

  <!-- Left: Sim Model Failure (High-Contrast Soft Red Card) -->
  <rect x="40" y="556" width="420" height="40" rx="4" fill="#fef2f2" stroke="#fecaca" stroke-width="1"/>
  <text x="50" y="571" class="bold-text" fill="#b91c1c">Decision Output: P(Attack) &lt; 0.50 (Sim Model Silent Failure)</text>
  <text x="50" y="586" class="body-text" fill="#991b1b">Sim-trained model stays silent during physical attacks -&gt; Drone crashes or drifts off-course.</text>

  <!-- Right: uav_live Success & Fail-Safe Action (High-Contrast Soft Green Card) -->
  <rect x="500" y="556" width="420" height="40" rx="4" fill="#f0fdf4" stroke="#bbf7d0" stroke-width="1"/>
  <text x="510" y="571" class="bold-text" fill="#15803d">Decision Output: P(Attack) &gt;= 0.50 (uav_live Instant Trigger)</text>
  <text x="510" y="586" class="body-text" fill="#166534">Action: Disable EKF2 GPS fusion (EKF2_AID_MASK = 0) -&gt; Switch to Dead Reckoning / Emergency RTL</text>

</svg>
'''

with open('docs/system_architecture_mindmap.svg', 'w') as f:
    f.write(SVG_CONTENT.strip())

print(" -> Saved high-contrast system architecture mindmap: file:///Users/rohan/Projects/Drone%20Sim/docs/system_architecture_mindmap.svg")
