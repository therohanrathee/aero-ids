#!/usr/bin/env python3
"""
Generates the continuous flight detection timeline for the Sim-to-Real Model (uav_sim_to_real_model.pt).
Streams real physical UAV flight telemetry (from t=0 sec to end) through the simulator-trained model.
Outputs: results/sim_to_real_flight_detection_timeline.png
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pyulog import ULog
import torch
import torch.nn as nn
import joblib

# Device configuration
DEVICE = torch.device('mps' if torch.backends.mps.is_available() else ('cuda' if torch.cuda.is_available() else 'cpu'))

# Model Architecture definition
class SimToRealDetector(nn.Module):
    def __init__(self, input_dim):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(input_dim, 64, kernel_size=3, padding=1),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        self.lstm = nn.LSTM(
            input_size=64,
            hidden_size=64,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.3
        )
        self.fc = nn.Sequential(
            nn.Linear(64 * 2, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, 1)
        )
        
    def forward(self, x):
        c = self.conv(x)
        c = c.permute(0, 2, 1)
        l_out, _ = self.lstm(c)
        last_step = l_out[:, -1, :]
        out = self.fc(last_step)
        return out.squeeze(-1)

def extract_aligned_ulog(ulg_path, attack_window=None, dt_us=50000):
    print(f" -> Decoding real flight log: {os.path.basename(ulg_path)}")
    ulog = ULog(ulg_path)
    topics = ['sensor_combined', 'vehicle_attitude', 'vehicle_local_position', 'vehicle_gps_position']
    dfs = {}
    for t in topics:
        matches = [d for d in ulog.data_list if d.name == t]
        if matches:
            d = matches[0]
            df = pd.DataFrame(d.data)
            df['timestamp'] = df['timestamp'].astype(np.uint64)
            df = df.sort_values('timestamp').drop_duplicates('timestamp')
            dfs[t] = df
            
    t_min = max(df['timestamp'].min() for df in dfs.values())
    t_max = min(df['timestamp'].max() for df in dfs.values())
    grid = np.arange(t_min, t_max, dt_us, dtype=np.uint64)
    merged = pd.DataFrame({'timestamp': grid})
    
    for name, df in dfs.items():
        prefix = name.replace('vehicle_', '').replace('position', 'pos').replace('combined', '')
        cols = [c for c in df.columns if c != 'timestamp' and np.issubdtype(df[c].dtype, np.number)]
        rename_map = {c: f'{prefix}_{c}' for c in cols}
        df_renamed = df[['timestamp'] + cols].rename(columns=rename_map)
        merged = pd.merge_asof(merged, df_renamed, on='timestamp', direction='nearest')
        
    if attack_window is not None:
        t0, t1 = attack_window
        merged['label'] = ((merged['timestamp'] >= t0) & (merged['timestamp'] <= t1)).astype(int)
    else:
        merged['label'] = 0
        
    return merged

def main():
    print("=" * 75)
    print(" GENERATING CONTINUOUS FLIGHT TIMELINE: SIM-TO-REAL MODEL (t=0 to end)")
    print("=" * 75)
    
    # Load model and artifacts
    model_path = 'models/uav_sim_to_real_model.pt'
    scaler_path = 'models/uav_sim_to_real_scaler.joblib'
    features_path = 'models/uav_sim_to_real_features.joblib'
    
    if not os.path.exists(model_path):
        print(f"Error: {model_path} not found!")
        sys.exit(1)
        
    features = joblib.load(features_path)
    scaler = joblib.load(scaler_path)
    
    model = SimToRealDetector(input_dim=len(features)).to(DEVICE)
    model.load_state_dict(torch.load(model_path, map_location=DEVICE))
    model.eval()
    print(f"Loaded Sim-to-Real model with {len(features)} input channels on {DEVICE}.\n")
    
    # 3 Real flight paths
    real_spoof_path = 'UAVAttackData/Live GPS Spoofing and Jamming/GPS Spoofing/ace-spoofing-hackrf-log_5_2033-8-19-17-14-18.ulg'
    real_jam_path   = 'UAVAttackData/Live GPS Spoofing and Jamming/GPS Jamming/ace-jamming-log_1_2033-8-19-16-46-46.ulg'
    real_benign_path= 'UAVAttackData/Live GPS Spoofing and Jamming/Benign Flight/ace-benign-log_0_2033-8-19-16-27-30.ulg'
    
    spoof_win = (375744085, 395149388)
    jam_win   = (504844877, 555396912)
    
    # Extract
    df_s = extract_aligned_ulog(real_spoof_path, spoof_win)
    df_j = extract_aligned_ulog(real_jam_path, jam_win)
    df_b = extract_aligned_ulog(real_benign_path, None)
    
    def predict_stream(df):
        X = df[features].values.astype(np.float32)
        X = np.nan_to_num(X, nan=0.0, posinf=1e5, neginf=-1e5)
        X_scaled = scaler.transform(X)
        X_scaled = np.clip(X_scaled, -5.0, 5.0)
        
        # Batch inference
        tensors = torch.tensor(X_scaled, dtype=torch.float32).unsqueeze(-1).to(DEVICE)
        probs = []
        with torch.no_grad():
            for i in range(0, len(tensors), 256):
                batch = tensors[i:i+256]
                out = model(batch)
                p = torch.sigmoid(out).cpu().numpy()
                probs.extend(p)
        return np.array(probs), df['label'].values, df['timestamp'].values
        
    print("\nStreaming real flights through Sim-to-Real model...")
    prob_s, yt_s, ts_s = predict_stream(df_s)
    prob_j, yt_j, ts_j = predict_stream(df_j)
    prob_b, yt_b, ts_b = predict_stream(df_b)
    
    # 3-Panel Visual Figure (Exact match to pure_dl_flight_detection_timeline.png)
    print("\nPlotting Sim-to-Real Flight Timeline...")
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(13, 9), dpi=300, sharex=False)
    
    # Subplot 1: Spoofing Flight
    time_s_sec = (ts_s - ts_s[0]) / 1e6
    ax1.plot(time_s_sec, prob_s, color='#9333ea', lw=2.2, label='Sim-Trained Model Probability P(Attack)')
    ax1.fill_between(time_s_sec, 0, yt_s, color='#FCA5A5', alpha=0.45, label='Actual Ground-Truth HackRF Spoofing Active')
    ax1.axhline(0.5, color='black', linestyle='--', lw=1.2, label='Decision Threshold (0.50)')
    ax1.set_title('Scenario 1: Live HackRF One GPS Spoofing Flight (Sim-Trained Model on Real Data)', fontsize=11, fontweight='semibold')
    ax1.set_ylabel('Attack Prob. [0..1]', fontsize=10)
    ax1.set_xlabel('Flight Time (seconds)', fontsize=10)
    ax1.set_ylim(-0.05, 1.05)
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='upper right', fontsize=9)
    
    # Subplot 2: Jamming Flight
    time_j_sec = (ts_j - ts_j[0]) / 1e6
    ax2.plot(time_j_sec, prob_j, color='#9333ea', lw=2.2, label='Sim-Trained Model Probability P(Attack)')
    ax2.fill_between(time_j_sec, 0, yt_j, color='#FDBA74', alpha=0.45, label='Actual Ground-Truth Broadband Jamming Active')
    ax2.axhline(0.5, color='black', linestyle='--', lw=1.2, label='Decision Threshold (0.50)')
    ax2.set_title('Scenario 2: Live Broadband GPS Jamming Flight (Sim-Trained Model on Real Data)', fontsize=11, fontweight='semibold')
    ax2.set_ylabel('Attack Prob. [0..1]', fontsize=10)
    ax2.set_xlabel('Flight Time (seconds)', fontsize=10)
    ax2.set_ylim(-0.05, 1.05)
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc='upper right', fontsize=9)
    
    # Subplot 3: Benign Flight
    time_b_sec = (ts_b - ts_b[0]) / 1e6
    ax3.plot(time_b_sec, prob_b, color='#9333ea', lw=2.2, label='Sim-Trained Model Probability (Silent Baseline)')
    ax3.axhline(0.5, color='black', linestyle='--', lw=1.2, label='Decision Threshold (0.50)')
    ax3.set_title('Scenario 3: Nominal Benign Flight Baseline (Zero Attacks Injected)', fontsize=11, fontweight='semibold')
    ax3.set_ylabel('Attack Prob. [0..1]', fontsize=10)
    ax3.set_xlabel('Flight Time (seconds)', fontsize=10)
    ax3.set_ylim(-0.05, 1.05)
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc='upper right', fontsize=9)
    
    plt.tight_layout()
    output_png = 'results/sim_to_real_flight_detection_timeline.png'
    plt.savefig(output_png)
    plt.close()
    
    print(f" -> Successfully saved Sim-to-Real Flight Timeline Plot: file://{os.path.abspath(output_png)}")
    print("=" * 75)

if __name__ == '__main__':
    main()
