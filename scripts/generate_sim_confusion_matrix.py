#!/usr/bin/env python3
"""
Generates standalone confusion matrix for the Sim-to-Real model (uav_sim_to_real_model.pt)
without any comparison bar chart.
Output: results/sim_to_real_confusion_matrix.png
"""

import os
import json
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

def main():
    metrics_path = 'results/sim_to_real_metrics.json'
    with open(metrics_path, 'r') as f:
        metrics = json.load(f)
        
    cm_dict = metrics['confusion_matrix']
    # cm: [[TN, FP], [FN, TP]]
    cm = np.array([
        [cm_dict['tn'], cm_dict['fp']],
        [cm_dict['fn'], cm_dict['tp']]
    ])
    
    acc = metrics['accuracy'] * 100
    recall = metrics['recall'] * 100
    
    plt.figure(figsize=(6, 5), dpi=300)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Reds', cbar=False,
                xticklabels=['Pred Benign', 'Pred Cyber Attack'],
                yticklabels=['Actual Benign', 'Actual Cyber Attack'],
                annot_kws={'size': 13, 'weight': 'bold'})
                
    plt.title(f'Sim-to-Real Model Confusion Matrix\n(Evaluated on Real Flights: Recall={recall:.1f}% | Acc={acc:.2f}%)',
              fontsize=11, fontweight='bold', pad=12)
    plt.xlabel('Predicted Flight State', fontsize=10, fontweight='semibold')
    plt.ylabel('Actual Real Flight Ground Truth', fontsize=10, fontweight='semibold')
    
    # Add annotation pointing out 1,380 missed attacks
    plt.annotate('1,380 Real Attacks Missed\n(Sim-to-Real Reality Gap)',
                 xy=(0.5, 1.5), xytext=(0.5, 1.15),
                 ha='center', fontsize=9.5, fontweight='bold', color='#991b1b',
                 bbox=dict(boxstyle='round,pad=0.4', facecolor='#fee2e2', edgecolor='#dc2626', lw=1.2))
                 
    plt.tight_layout()
    output_png = 'results/sim_to_real_confusion_matrix.png'
    plt.savefig(output_png)
    plt.close()
    print(f" -> Successfully saved standalone Sim-to-Real Confusion Matrix: file://{os.path.abspath(output_png)}")

if __name__ == '__main__':
    main()
