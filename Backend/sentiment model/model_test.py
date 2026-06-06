import pandas as pd
import matplotlib.pyplot as plt

# Import your custom sentiment analyzer module
import sentiment_model

def main():
    test_data_path = "test_data.csv"
    print(f"Loading test dataset: {test_data_path}...")
    
    try:
        df = pd.read_csv(test_data_path)
    except FileNotFoundError:
        print(f"Error: Could not find '{test_data_path}' in the current working directory.")
        return

    # Column Validation Check
    if 'review' not in df.columns or 'sentiment_result' not in df.columns:
        print("Error: The CSV must contain 'review' and 'sentiment_result' columns.")
        return

    print("Computing model predictions across the test dataset...")
    # Map the text values into your processing rule pipeline
    df['predicted_result'] = df['review'].astype(str).apply(sentiment_model.analyze_text_sentiment)

    # Core performance classification counters
    total_records = 0
    true_positives = 0   # Actual 1, Predicted 1
    true_negatives = 0   # Actual 0, Predicted 0
    false_positives = 0  # Actual 0, Predicted 1
    false_negatives = 0  # Actual 1, Predicted 0

    actual_pos_count = 0
    actual_neg_count = 0
    pred_pos_count = 0
    pred_neg_count = 0

    print("Calculating evaluation metrics...")
    for _, row in df.iterrows():
        try:
            y_true = int(float(row['sentiment_result']))
        except ValueError:
            continue  # Handle corrupt labels safely
            
        y_pred = int(row['predicted_result'])
        total_records += 1

        # Track distributions
        if y_true == 1: actual_pos_count += 1
        else: actual_neg_count += 1
            
        if y_pred == 1: pred_pos_count += 1
        else: pred_neg_count += 1

        # Evaluate performance matrices 
        if y_true == 1 and y_pred == 1:
            true_positives += 1
        elif y_true == 0 and y_pred == 0:
            true_negatives += 1
        elif y_true == 0 and y_pred == 1:
            false_positives += 1
        elif y_true == 1 and y_pred == 0:
            false_negatives += 1

    if total_records == 0:
        print("Error: No valid records were processed.")
        return

    # --- Manual Statistics Calculations ---
    accuracy = (true_positives + true_negatives) / total_records

    # Safe division helpers for classification report metrics
    precision_0 = true_negatives / (true_negatives + false_negatives) if (true_negatives + false_negatives) > 0 else 0.0
    recall_0 = true_negatives / (true_negatives + false_positives) if (true_negatives + false_positives) > 0 else 0.0
    f1_0 = 2 * (precision_0 * recall_0) / (precision_0 + recall_0) if (precision_0 + recall_0) > 0 else 0.0

    precision_1 = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
    recall_1 = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
    f1_1 = 2 * (precision_1 * recall_1) / (precision_1 + recall_1) if (precision_1 + recall_1) > 0 else 0.0

    # Macro averages
    macro_precision = (precision_0 + precision_1) / 2
    macro_recall = (recall_0 + recall_1) / 2
    macro_f1 = (f1_0 + f1_1) / 2

    # --- Textual Statistics Generation ---
    print("\n" + "="*60)
    print("                    MODEL PERFORMANCE REPORT                 ")
    print("="*60)
    print(f"Overall Dataset Accuracy: {accuracy:.2%}\n")
    print("Detailed Classification Analysis:")
    print("              precision    recall  f1-score   support")
    print(f"Negative (0)       {precision_0:.2f}      {recall_0:.2f}      {f1_0:.2f}       {actual_neg_count}")
    print(f"Positive (1)       {precision_1:.2f}      {recall_1:.2f}      {f1_1:.2f}       {actual_pos_count}")
    print("")
    print(f"   macro avg       {macro_precision:.2f}      {macro_recall:.2f}      {macro_f1:.2f}       {total_records}")
    print("="*60)

    # --- Graphical Visualizations using standard Matplotlib ---
    fig, axes = plt.subplots(1, 2, figsize=(15, 6))

    # Plot 1: Confusion Matrix Heatmap (Built without Seaborn)
    cm_data = [[true_negatives, false_positives], 
               [false_negatives, true_positives]]
    
    # Render matrix background color scale
    cax = axes[0].imshow(cm_data, cmap=plt.cm.Blues, alpha=0.7, aspect='auto')
    
    # Overlay individual value labels inside matrix quadrates
    for i in range(2):
        for j in range(2):
            axes[0].text(x=j, y=i, s=f"{cm_data[i][j]}", va='center', ha='center', fontsize=14, fontweight='bold')

    axes[0].set_title("Confusion Matrix Heatmap", fontsize=14, fontweight='bold', pad=12)
    axes[0].set_xticks([0, 1])
    axes[0].set_yticks([0, 1])
    axes[0].set_xticklabels(['Negative (0)', 'Positive (1)'])
    axes[0].set_yticklabels(['Negative (0)', 'Positive (1)'])
    axes[0].set_xlabel("Predicted Model Output", fontsize=12)
    axes[0].set_ylabel("Original Ground Truth", fontsize=12)
    axes[0].grid(False) # Turn off grid lines over matrix fields

    # Plot 2: Original Data vs Model Predictions Class Skew Distribution Chart
    categories = ['Negative (0)', 'Positive (1)']
    x_positions = [0, 1]
    bar_width = 0.35

    axes[1].bar([x - bar_width/2 for x in x_positions], [actual_neg_count, actual_pos_count], bar_width, label='Original Truth', color='#4C72B0', edgecolor='black', alpha=0.85)
    axes[1].bar([x + bar_width/2 for x in x_positions], [pred_neg_count, pred_pos_count], bar_width, label='Model Predicted', color='#55A868', edgecolor='black', alpha=0.85)

    axes[1].set_title("Distribution Discrepancy (Original vs Predicted)", fontsize=14, fontweight='bold', pad=12)
    axes[1].set_xticks(x_positions)
    axes[1].set_xticklabels(categories)
    axes[1].set_xlabel("Sentiment Category", fontsize=12)
    axes[1].set_ylabel("Total Reviews Count", fontsize=12)
    axes[1].legend(frameon=True, shadow=True)
    axes[1].yaxis.grid(True, linestyle='--', alpha=0.5)

    plt.tight_layout()
    
    # Save chart and render
    output_filename = "model_efficiency_metrics.png"
    plt.savefig(output_filename, dpi=300)
    print(f"\nGraphical visualizations successfully saved as '{output_filename}'. Displaying charts...")
    plt.show()

if __name__ == "__main__":
    main()