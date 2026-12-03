import streamlit as st
import pandas as pd
import numpy as np

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)


# ============================================================
# PAGE TITLE
# ============================================================

def show(go=None):

    st.title("📊 Anomaly Detection Evaluation")

    st.write(
        "Evaluate the anomaly detection system using a ground-truth "
        "anomaly label."
    )

    # --------------------------------------------------------
    # CHECK DATA
    # --------------------------------------------------------

    if "cleaned_df" in st.session_state:
        df = st.session_state.cleaned_df.copy()
    elif "original_df" in st.session_state:
        df = st.session_state.original_df.copy()
    else:
        st.warning("⚠️ Please upload a dataset first.")
        return

    if df.empty:
        st.warning("⚠️ The dataset is empty.")
        return

    st.subheader("📁 Dataset Information")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Rows", f"{len(df):,}")

    with col2:
        st.metric("Columns", len(df.columns))

    st.divider()

    # ========================================================
    # GROUND-TRUTH COLUMN
    # ========================================================

    st.subheader("🎯 Ground-Truth Anomaly Label")

    st.write(
        "Select the column that contains the actual anomaly/normal label "
        "for each record."
    )

    label_column = st.selectbox(
        "Select anomaly label column",
        ["-- Select Column --"] + list(df.columns)
    )

    if label_column == "-- Select Column --":
        st.info(
            "ℹ️ Please select a ground-truth anomaly column to calculate "
            "Accuracy, Precision, Recall and F1-score."
        )

        st.warning(
            "⚠️ Do not use the system's own detected-anomaly column as "
            "ground truth. Ground truth should represent the actual known "
            "anomaly status."
        )

        return

    # ========================================================
    # CONVERT GROUND TRUTH
    # ========================================================

    y_true_raw = df[label_column].copy()

    st.write("### Ground-Truth Values")

    unique_values = y_true_raw.dropna().unique()

    st.write(
        f"Number of unique values: **{len(unique_values)}**"
    )

    st.write(
        "Detected values:",
        list(unique_values[:20])
    )

    # --------------------------------------------------------
    # User selects which value represents ANOMALY
    # --------------------------------------------------------

    anomaly_value = st.selectbox(
        "Select the value representing ANOMALY",
        list(unique_values)
    )

    y_true = (
        y_true_raw.astype(str)
        == str(anomaly_value)
    ).astype(int)

    # ========================================================
    # CHECK WHETHER ANOMALIES EXIST
    # ========================================================

    actual_anomalies = int(y_true.sum())
    actual_normal = int(len(y_true) - actual_anomalies)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Actual Anomalies",
            f"{actual_anomalies:,}"
        )

    with col2:
        st.metric(
            "Actual Normal Records",
            f"{actual_normal:,}"
        )

    if actual_anomalies == 0:
        st.error(
            "❌ No anomaly records were found using the selected label."
        )
        return

    if actual_normal == 0:
        st.error(
            "❌ No normal records were found. Ground truth must contain "
            "both normal and anomaly records."
        )
        return

    st.divider()

    # ========================================================
    # GET ENSEMBLE RESULTS
    # ========================================================

    ensemble_available = False

    # Different session-state names are supported so that this page
    # can work with the cleaning module versions.

    ensemble_mask = None

    if "ensemble_anomaly_mask" in st.session_state:

        ensemble_mask = st.session_state.ensemble_anomaly_mask
        ensemble_available = True

    elif "ensemble_anomalies" in st.session_state:

        ensemble_mask = st.session_state.ensemble_anomalies
        ensemble_available = True

    elif "ensemble_result" in st.session_state:

        ensemble_mask = st.session_state.ensemble_result
        ensemble_available = True

    if not ensemble_available:

        st.warning(
            "⚠️ Ensemble anomaly results are not available yet."
        )

        st.info(
            "Please go to the Cleaning page and run the anomaly "
            "detection/cleaning process first."
        )

        return

    # ========================================================
    # PREPARE PREDICTIONS
    # ========================================================

    try:

        ensemble_mask = np.asarray(
            ensemble_mask
        ).astype(bool)

        if len(ensemble_mask) != len(df):

            st.error(
                "❌ The anomaly result length does not match the dataset."
            )

            return

        y_pred = ensemble_mask.astype(int)

    except Exception as e:

        st.error(
            f"❌ Unable to process ensemble anomaly results: {e}"
        )

        return

    # ========================================================
    # MODEL RESULTS
    # ========================================================

    st.subheader("🤖 Anomaly Detection Results")

    predicted_anomalies = int(y_pred.sum())
    predicted_normal = int(len(y_pred) - predicted_anomalies)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Predicted Anomalies",
            f"{predicted_anomalies:,}"
        )

    with col2:
        st.metric(
            "Predicted Normal",
            f"{predicted_normal:,}"
        )

    st.divider()

    # ========================================================
    # CONFUSION MATRIX VALUES
    # ========================================================

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1]
    ).ravel()

    # ========================================================
    # METRICS
    # ========================================================

    accuracy = accuracy_score(
        y_true,
        y_pred
    )

    precision = precision_score(
        y_true,
        y_pred,
        zero_division=0
    )

    recall = recall_score(
        y_true,
        y_pred,
        zero_division=0
    )

    f1 = f1_score(
        y_true,
        y_pred,
        zero_division=0
    )

    # ========================================================
    # DISPLAY METRICS
    # ========================================================

    st.subheader("📈 Evaluation Metrics")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Accuracy",
            f"{accuracy * 100:.2f}%"
        )

    with c2:
        st.metric(
            "Precision",
            f"{precision * 100:.2f}%"
        )

    with c3:
        st.metric(
            "Recall",
            f"{recall * 100:.2f}%"
        )

    with c4:
        st.metric(
            "F1-Score",
            f"{f1 * 100:.2f}%"
        )

    st.divider()

    # ========================================================
    # TP / TN / FP / FN
    # ========================================================

    st.subheader("🔢 Confusion Matrix Values")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "True Positive (TP)",
            f"{tp:,}"
        )

    with c2:
        st.metric(
            "True Negative (TN)",
            f"{tn:,}"
        )

    with c3:
        st.metric(
            "False Positive (FP)",
            f"{fp:,}"
        )

    with c4:
        st.metric(
            "False Negative (FN)",
            f"{fn:,}"
        )

    # ========================================================
    # CONFUSION MATRIX TABLE
    # ========================================================

    st.subheader("📊 Confusion Matrix")

    cm_df = pd.DataFrame(
        [
            [tn, fp],
            [fn, tp]
        ],
        index=[
            "Actual Normal",
            "Actual Anomaly"
        ],
        columns=[
            "Predicted Normal",
            "Predicted Anomaly"
        ]
    )

    st.dataframe(
        cm_df,
        width="stretch"
    )

    # ========================================================
    # INTERPRETATION
    # ========================================================

    st.subheader("📝 Interpretation")

    st.write(
        f"""
        **Accuracy:** {accuracy * 100:.2f}% of all records were
        classified correctly.

        **Precision:** {precision * 100:.2f}% of the records predicted
        as anomalies were actually anomalies.

        **Recall:** {recall * 100:.2f}% of the actual anomalies were
        successfully detected.

        **F1-Score:** {f1 * 100:.2f}% represents the harmonic mean of
        precision and recall.
        """
    )

    # ========================================================
    # SAVE RESULTS
    # ========================================================

    st.session_state.evaluation_results = {
        "label_column": label_column,
        "anomaly_value": str(anomaly_value),
        "true_positives": int(tp),
        "true_negatives": int(tn),
        "false_positives": int(fp),
        "false_negatives": int(fn),
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "actual_anomalies": int(actual_anomalies),
        "predicted_anomalies": int(predicted_anomalies)
    }

    st.success(
        "✅ Anomaly detection evaluation completed successfully."
    )


# ============================================================
# RUN PAGE
# ============================================================

if __name__ == "__main__":
    show()