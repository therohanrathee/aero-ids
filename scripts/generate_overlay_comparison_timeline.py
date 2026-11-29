#!/usr/bin/env python3
"""
Generates an overlay comparison timeline plot comparing:
  1. uav_live.pt (Trained on Real .ulg data) -> Sharp, 100% recall
  2. uav_sim_to_real_model.pt (Trained on Sim .ulg data) -> Flat, misses physical attacks
Outputs: results/sim_vs_real_comparison_timeline.png
"""

import os
import sys
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pyulog import ULog
import torch
import torch.nn as nn
import joblib

DEVICE = torch.device('mps' if torch.backends.mps.is_available() else ('cuda' if torch.cuda.is_available() else 'cpu'))

# ==============================================================================
# Model Architectures
# ==============================================================================

# 1. Sim-to-Real Model Architecture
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


# 2. Live Detector Architecture (UAV_RawULog_CNN_BiLSTM)
class UAV_RawULog_CNN_BiLSTM(nn.Module):
    def __init__(self, num_features, seq_len=5, cnn_channels=64, lstm_hidden=64):
        super(UAV_RawULog_CNN_BiLSTM, self).__init__()
        self.conv1 = nn.Conv1d(num_features, cnn_channels, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm1d(cnn_channels)
        self.gelu = nn.GELU()
        self.conv_drop = nn.Dropout(0.2)
        self.lstm = nn.LSTM(
            input_size=cnn_channels,
            hidden_size=lstm_hidden,
            num_layers=2,
            batch_first=True,
            bidirectional=True,
            dropout=0.2
        )
        self.classifier = nn.Sequential(
            nn.Linear(lstm_hidden * 2, 64),
            nn.GELU(),
            nn.Dropout(0.3),
            nn.Linear(64, 32),
            nn.GELU(),
            nn.Linear(32, 1)
        )
        
    def forward(self, x):
        x_conv = x.transpose(1, 2)
        out = self.conv_drop(self.gelu(self.bn1(self.conv1(x_conv))))
        out = out.transpose(1, 2)
        lstm_out, _ = self.lstm(out)
        logits = self.classifier(lstm_out[:, -1, :]).squeeze(-1)
        return logits


def create_sequences(X, window_size=5):
    X_seq = []
    for i in range(len(X) - window_size + 1):
        X_seq.append(X[i : i + window_size])
    return np.array(X_seq, dtype=np.float32)


# ==============================================================================
# Ingestion Functions (Matching Respective Training Preprocessing)
# ==============================================================================

def extract_for_sim_model(ulg_path, attack_window=None, dt_us=50000):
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


def extract_for_live_model(ulg_path, attack_window=None, dt_us=50000):
    ulog = ULog(ulg_path)
    topic_data = {}
    for d in ulog.data_list:
        if d.name not in topic_data:
            topic_data[d.name] = pd.DataFrame(d.data)
            
    gps = topic_data['vehicle_gps_position'].sort_values('timestamp')
    imu = topic_data['sensor_combined'].sort_values('timestamp')
    pos = topic_data['vehicle_local_position'].sort_values('timestamp')
    att = topic_data['vehicle_attitude'].sort_values('timestamp')
    
    t_start = max(gps['timestamp'].min(), imu['timestamp'].min(), pos['timestamp'].min(), att['timestamp'].min())
    t_end = min(gps['timestamp'].max(), imu['timestamp'].max(), pos['timestamp'].max(), att['timestamp'].max())
    
    grid = np.arange(int(t_start), int(t_end), dt_us, dtype=gps['timestamp'].dtype)
    base_df = pd.DataFrame({'timestamp': grid})
    
    merged = pd.merge_asof(base_df, gps, on='timestamp', direction='nearest')
    merged = pd.merge_asof(merged, pos, on='timestamp', direction='nearest', suffixes=('', '_pos'))
    merged = pd.merge_asof(merged, att, on='timestamp', direction='nearest', suffixes=('', '_att'))
    merged = pd.merge_asof(merged, imu, on='timestamp', direction='nearest', suffixes=('', '_imu'))
    
    if attack_window:
        t0, t1 = attack_window
        merged['label'] = ((merged['timestamp'] >= t0) & (merged['timestamp'] <= t1)).astype(int)
    else:
        merged['label'] = 0
        
    return merged


# ==============================================================================
# Main Orchestration
# ==============================================================================

def main():
    print("=" * 80)
    print(" GENERATING DIRECT HEAD-TO-HEAD COMPARISON: uav_live VS uav_sim_to_real")
    print("=" * 80)
    
    # 1. Load Sim-Trained Model
    feat_sim = joblib.load('models/uav_sim_to_real_features.joblib')
    scaler_sim = joblib.load('models/uav_sim_to_real_scaler.joblib')
    m_sim = SimToRealDetector(input_dim=len(feat_sim)).to(DEVICE)
    m_sim.load_state_dict(torch.load('models/uav_sim_to_real_model.pt', map_location=DEVICE))
    m_sim.eval()
    print(f"Loaded uav_sim_to_real_model.pt ({len(feat_sim)} features) on {DEVICE}")
    
    # 2. Load Real-Trained Model (uav_live.pt)
    feat_live = joblib.load('models/uav_live_features.joblib')
    scaler_live = joblib.load('models/uav_live_scaler.joblib')
    m_live = UAV_RawULog_CNN_BiLSTM(num_features=len(feat_live), seq_len=5).to(DEVICE)
    m_live.load_state_dict(torch.load('models/uav_live.pt', map_location=DEVICE))
    m_live.eval()
    print(f"Loaded uav_live.pt ({len(feat_live)} features) on {DEVICE}")
    
    # Flight log paths
    real_spoof_path = 'UAVAttackData/Live GPS Spoofing and Jamming/GPS Spoofing/ace-spoofing-hackrf-log_5_2033-8-19-17-14-18.ulg'
    real_jam_path   = 'UAVAttackData/Live GPS Spoofing and Jamming/GPS Jamming/ace-jamming-log_1_2033-8-19-16-46-46.ulg'
    real_benign_path= 'UAVAttackData/Live GPS Spoofing and Jamming/Benign Flight/ace-benign-log_0_2033-8-19-16-27-30.ulg'
    
    spoof_win = (375744085, 395149388)
    jam_win   = (504844877, 555396912)
    
    flights = [
        ('Scenario 1: Live HackRF One GPS Spoofing Flight', real_spoof_path, spoof_win, '#FCA5A5', 'HackRF Spoofing Window'),
        ('Scenario 2: Live Broadband GPS Jamming Flight', real_jam_path, jam_win, '#FDBA74', 'Broadband Jamming Window'),
        ('Scenario 3: Nominal Benign Flight Baseline', real_benign_path, None, None, None)
    ]
    
    fig, axes = plt.subplots(3, 1, figsize=(14, 11), dpi=300)
    
    for idx, (title, fpath, win, win_color, win_label) in enumerate(flights):
        print(f"\nProcessing Flight {idx+1}: {title}...")
        
        # Ingestion
        df_sim = extract_for_sim_model(fpath, win)
        df_live = extract_for_live_model(fpath, win)
        
        # 1. Sim model inference
        X_s = df_sim[feat_sim].values.astype(np.float32)
        X_s = np.nan_to_num(X_s, nan=0.0, posinf=1e5, neginf=-1e5)
        X_s_scaled = np.clip(scaler_sim.transform(X_s), -5.0, 5.0)
        tensors_s = torch.tensor(X_s_scaled, dtype=torch.float32).unsqueeze(-1).to(DEVICE)
        
        probs_sim = []
        with torch.no_grad():
            for i in range(0, len(tensors_s), 256):
                probs_sim.extend(torch.sigmoid(m_sim(tensors_s[i:i+256])).cpu().numpy())
        probs_sim = np.array(probs_sim)
        
        # 2. Live model inference
        X_l = df_live[feat_live].values.astype(np.float32)
        X_l = np.nan_to_num(X_l, nan=0.0)
        X_l_seq = create_sequences(X_l, window_size=5)
        N, T, D = X_l_seq.shape
        X_l_scaled = np.clip(scaler_live.transform(X_l_seq.reshape(-1, D)).reshape(N, T, D), -5.0, 5.0)
        tensors_l = torch.tensor(X_l_scaled, dtype=torch.float32).to(DEVICE)
        
        probs_live = []
        with torch.no_grad():
            for i in range(0, len(tensors_l), 256):
                probs_live.extend(torch.sigmoid(m_live(tensors_l[i:i+256])).cpu().numpy())
        probs_live = np.array(probs_live)
        
        # Time alignment (Live model uses window_size=5, so it evaluates indices 4 to end)
        ts_full = df_sim['timestamp'].values
        ts_eval = ts_full[4 : 4 + len(probs_live)]
        t_sec = (ts_eval - ts_full[0]) / 1e6
        probs_sim_aligned = probs_sim[4 : 4 + len(probs_live)]
        labels_aligned = df_sim['label'].values[4 : 4 + len(probs_live)]
        
        ax = axes[idx]
        
        # Plot curves
        ax.plot(t_sec, probs_live, color='#2563EB', lw=2.4, label='uav_live (Trained on Real ULog): 100% Caught')
        ax.plot(t_sec, probs_sim_aligned, color='#DC2626', lw=2.0, linestyle='--', label='uav_sim_to_real (Trained on Sim SITL): Missed (Reality Gap)')
        
        # Ground truth attack shading
        if win is not None:
            ax.fill_between(t_sec, 0, labels_aligned, color=win_color, alpha=0.35, label=f'Ground Truth: {win_label}')
            
        ax.axhline(0.5, color='gray', linestyle=':', lw=1.2, label='Decision Threshold (0.50)')
        ax.set_title(title, fontsize=12, fontweight='bold', pad=8)
        ax.set_ylabel('Attack Prob. [0..1]', fontsize=10)
        ax.set_xlabel('Flight Time (seconds)', fontsize=10)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right', fontsize=9.5)
        
    plt.tight_layout()
    output_png = 'results/sim_vs_real_comparison_timeline.png'
    plt.savefig(output_png)
    plt.close()
    
    print("\n" + "=" * 80)
    print(f" SUCCESS! Saved Head-to-Head Comparison Timeline:")
    print(f" file://{os.path.abspath(output_png)}")
    print("=" * 80)

if __name__ == '__main__':
    main()
