import streamlit as st
import pandas as pd
import numpy as np

from sklearn.impute import KNNImputer
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler


# ============================================================
# AI DATA CLEANING CORE
# ============================================================


# ============================================================
# QUALITY SCORE
# ============================================================

def calculate_quality(df):

    details = calculate_quality_details(df)

    return (
        round(float(details["overall_quality"]), 2),
        int(details["missing"]),
        int(details["duplicates"])
    )



# ============================================================
# QUALITY DETAILS
# ============================================================

def calculate_quality_details(df):

    if df is None or df.empty:
        return {
            "rows": 0,
            "columns": 0,
            "total_cells": 0,
            "missing": 0,
            "duplicates": 0,
            "complete_cells": 0,
            "unique_rows": 0,
            "completeness": 100.0,
            "uniqueness": 100.0,
            "consistency_checked": 0,
            "consistency_issues": 0,
            "consistency": 100.0,
            "iqr_rows_checked": 0,
            "iqr_outliers": 0,
            "iqr_quality": 100.0,
            "ensemble_rows_checked": 0,
            "ensemble_anomalies": 0,
            "ensemble_quality": 100.0,
            "weights": {
                "completeness": 0.30,
                "uniqueness": 0.20,
                "consistency": 0.20,
                "iqr_quality": 0.15,
                "ensemble_quality": 0.15
            },
            "overall_quality": 100.0
        }

    rows = int(df.shape[0])
    columns = int(df.shape[1])
    total_cells = rows * columns

    missing = int(df.isnull().sum().sum())
    duplicates = int(df.duplicated().sum())

    complete_cells = total_cells - missing
    unique_rows = rows - duplicates

    completeness = (
        complete_cells / total_cells * 100
        if total_cells > 0 else 100.0
    )

    uniqueness = (
        unique_rows / rows * 100
        if rows > 0 else 100.0
    )

    # --------------------------------------------------------
    # IQR / STATISTICAL CHECKS
    # --------------------------------------------------------
    try:
        bounds = calculate_iqr_bounds(df)
    except Exception:
        bounds = {}

    consistency_checked = 0
    for column in bounds:
        if column in df.columns:
            numeric_values = pd.to_numeric(
                df[column], errors="coerce"
            )
            consistency_checked += int(numeric_values.notna().sum())

    try:
        inconsistency_df = detect_statistical_inconsistencies(
            df, bounds
        )
        consistency_issues = int(
            inconsistency_df["Issues"].sum()
        ) if not inconsistency_df.empty else 0
    except Exception:
        consistency_issues = 0

    consistency_valid = max(
        consistency_checked - consistency_issues, 0
    )
    consistency = (
        consistency_valid / consistency_checked * 100
        if consistency_checked > 0 else 100.0
    )

    # IQR quality is row-based because detect_outliers()
    # returns one combined outlier decision per row.
    iqr_rows_checked = 0
    if bounds:
        eligible_mask = pd.Series(False, index=df.index)
        for column in bounds:
            if column in df.columns:
                eligible_mask = (
                    eligible_mask
                    | pd.to_numeric(
                        df[column], errors="coerce"
                    ).notna()
                )
        iqr_rows_checked = int(eligible_mask.sum())

    try:
        iqr_outliers, _ = detect_outliers(df, bounds)
    except Exception:
        iqr_outliers = 0

    iqr_valid_rows = max(iqr_rows_checked - int(iqr_outliers), 0)
    iqr_quality = (
        iqr_valid_rows / iqr_rows_checked * 100
        if iqr_rows_checked > 0 else 100.0
    )

    # --------------------------------------------------------
    # ENSEMBLE QUALITY
    # --------------------------------------------------------
    # Uses the actual Isolation Forest + LOF + DBSCAN
    # majority-vote result from detect_ensemble_anomalies().
    try:
        ensemble_count, _, _, _ = detect_ensemble_anomalies(df)
        ensemble_anomalies = int(ensemble_count)
    except Exception:
        ensemble_anomalies = 0

    ensemble_rows_checked = rows
    ensemble_normal_rows = max(
        ensemble_rows_checked - ensemble_anomalies, 0
    )
    ensemble_quality = (
        ensemble_normal_rows / ensemble_rows_checked * 100
        if ensemble_rows_checked > 0 else 100.0
    )

    # --------------------------------------------------------
    # WEIGHTED DATA QUALITY SCORE
    # --------------------------------------------------------
    weights = {
        "completeness": 0.30,
        "uniqueness": 0.20,
        "consistency": 0.20,
        "iqr_quality": 0.15,
        "ensemble_quality": 0.15
    }

    overall_quality = (
        completeness * weights["completeness"]
        + uniqueness * weights["uniqueness"]
        + consistency * weights["consistency"]
        + iqr_quality * weights["iqr_quality"]
        + ensemble_quality * weights["ensemble_quality"]
    )

    return {
        "rows": rows,
        "columns": columns,
        "total_cells": total_cells,
        "missing": missing,
        "duplicates": duplicates,
        "complete_cells": complete_cells,
        "unique_rows": unique_rows,
        "completeness": round(float(completeness), 2),
        "uniqueness": round(float(uniqueness), 2),
        "consistency_checked": consistency_checked,
        "consistency_issues": consistency_issues,
        "consistency": round(float(consistency), 2),
        "iqr_rows_checked": iqr_rows_checked,
        "iqr_outliers": int(iqr_outliers),
        "iqr_quality": round(float(iqr_quality), 2),
        "ensemble_rows_checked": ensemble_rows_checked,
        "ensemble_anomalies": ensemble_anomalies,
        "ensemble_quality": round(float(ensemble_quality), 2),
        "weights": weights,
        "overall_quality": round(float(overall_quality), 2)
    }



# ============================================================
# FIND INTEGER-LIKE COLUMNS
# ============================================================

def get_integer_columns(df):

    integer_columns = []

    numeric_columns = (
        df
        .select_dtypes(
            include=np.number
        )
        .columns
        .tolist()
    )

    for column in numeric_columns:

        values = (
            df[column]
            .dropna()
        )

        if values.empty:
            continue

        try:

            if np.all(
                np.isclose(
                    values.astype(float),
                    np.round(
                        values.astype(float)
                    )
                )
            ):

                integer_columns.append(
                    column
                )

        except Exception:
            pass

    return integer_columns


# ============================================================
# CLEAN MISSING VALUES
# ============================================================

def clean_missing_values(df):

    cleaned = df.copy()

    numeric_columns = (
        cleaned
        .select_dtypes(
            include=np.number
        )
        .columns
        .tolist()
    )

    categorical_columns = (
        cleaned
        .select_dtypes(
            exclude=np.number
        )
        .columns
        .tolist()
    )

    # ========================================================
    # NUMERICAL DATA
    # ========================================================

    if numeric_columns:

        numeric_data = (
            cleaned[
                numeric_columns
            ]
            .astype(float)
            .copy()
        )

        missing_count = int(
            numeric_data
            .isnull()
            .sum()
            .sum()
        )

        if missing_count > 0:

            # ------------------------------------------------
            # KNN IMPUTATION
            # ------------------------------------------------

            if len(numeric_data) >= 5:

                try:

                    neighbors = min(
                        5,
                        len(numeric_data) - 1
                    )

                    if neighbors >= 1:

                        imputer = KNNImputer(
                            n_neighbors=neighbors
                        )

                        imputed = (
                            imputer
                            .fit_transform(
                                numeric_data
                            )
                        )

                        cleaned[
                            numeric_columns
                        ] = pd.DataFrame(
                            imputed,
                            columns=numeric_columns,
                            index=cleaned.index
                        )

                except Exception:

                    # ------------------------------------------------
                    # MEDIAN FALLBACK
                    # ------------------------------------------------

                    for column in numeric_columns:

                        median = (
                            numeric_data[
                                column
                            ]
                            .median()
                        )

                        if pd.isna(median):
                            median = 0.0

                        cleaned[column] = (
                            cleaned[column]
                            .astype(float)
                            .fillna(median)
                        )

            else:

                # ------------------------------------------------
                # SMALL DATASET
                # ------------------------------------------------

                for column in numeric_columns:

                    median = (
                        numeric_data[
                            column
                        ]
                        .median()
                    )

                    if pd.isna(median):
                        median = 0.0

                    cleaned[column] = (
                        cleaned[column]
                        .astype(float)
                        .fillna(median)
                    )

    # ========================================================
    # CATEGORICAL DATA
    # ========================================================

    for column in categorical_columns:

        cleaned[column] = (
            cleaned[column]
            .fillna("Unknown")
        )

    return cleaned


# ============================================================
# CALCULATE IQR BOUNDS
# ============================================================

def calculate_iqr_bounds(df):

    bounds = {}

    numeric_columns = (
        df
        .select_dtypes(
            include=np.number
        )
        .columns
        .tolist()
    )

    for column in numeric_columns:

        values = (
            df[column]
            .dropna()
            .astype(float)
        )

        if len(values) < 4:
            continue

        q1 = values.quantile(
            0.25
        )

        q3 = values.quantile(
            0.75
        )

        iqr = q3 - q1

        if iqr == 0:
            continue

        lower = (
            q1 -
            1.5 * iqr
        )

        upper = (
            q3 +
            1.5 * iqr
        )

        bounds[column] = (
            float(lower),
            float(upper)
        )

    return bounds


# ============================================================
# DETECT IQR OUTLIERS
# ============================================================

def detect_outliers(
    df,
    bounds
):

    if df is None or df.empty:

        return (
            0,
            pd.Series(
                False,
                index=df.index
            )
        )

    combined_mask = pd.Series(
        False,
        index=df.index
    )

    for column, (
        lower,
        upper
    ) in bounds.items():

        if column not in df.columns:
            continue

        values = (
            df[column]
            .astype(float)
        )

        column_mask = (
            (values < lower)
            |
            (values > upper)
        )

        combined_mask = (
            combined_mask
            |
            column_mask.fillna(False)
        )

    # ========================================================
    # DUPLICATES ARE NOT CONSIDERED OUTLIERS
    # ========================================================

    duplicate_mask = (
        df
        .duplicated(
            keep=False
        )
    )

    combined_mask = (
        combined_mask
        &
        ~duplicate_mask
    )

    count = int(
        combined_mask.sum()
    )

    return (
        count,
        combined_mask
    )


# ============================================================
# TREAT OUTLIERS
# ============================================================

def treat_outliers(
    df,
    bounds
):

    cleaned = df.copy()

    numeric_columns = (
        cleaned
        .select_dtypes(
            include=np.number
        )
        .columns
        .tolist()
    )

    # ========================================================
    # CONVERT NUMERIC COLUMNS TO FLOAT
    # ========================================================

    for column in numeric_columns:

        cleaned[column] = (
            cleaned[column]
            .astype(float)
        )

    # ========================================================
    # IQR CAPPING
    # ========================================================

    for column, (
        lower,
        upper
    ) in bounds.items():

        if column not in cleaned.columns:
            continue

        cleaned[column] = (
            cleaned[column]
            .clip(
                lower=float(lower),
                upper=float(upper)
            )
        )

    return cleaned


# ============================================================
# RESTORE INTEGER COLUMNS
# ============================================================

def restore_integer_columns(
    cleaned,
    original_df
):

    result = cleaned.copy()

    integer_columns = (
        get_integer_columns(
            original_df
        )
    )

    for column in integer_columns:

        if column not in result.columns:
            continue

        try:

            result[column] = (
                pd.to_numeric(
                    result[column],
                    errors="coerce"
                )
                .round()
                .astype("Int64")
            )

        except Exception:
            pass

    return result


# ============================================================
# STATISTICAL INCONSISTENCIES
# ============================================================

def detect_statistical_inconsistencies(
    df,
    bounds
):

    results = []

    for column, (
        lower,
        upper
    ) in bounds.items():

        if column not in df.columns:
            continue

        values = (
            df[column]
            .astype(float)
        )

        count = int(
            (
                (values < lower)
                |
                (values > upper)
            )
            .fillna(False)
            .sum()
        )

        if count > 0:

            results.append({

                "Column": column,

                "Issues": count
            })

    if not results:

        return pd.DataFrame(
            columns=[
                "Column",
                "Issues"
            ]
        )

    return pd.DataFrame(
        results
    )


# ============================================================
# ENSEMBLE ANOMALY DETECTION
# ============================================================
#
# Three models are used:
#
# 1. Isolation Forest
# 2. Local Outlier Factor
# 3. DBSCAN
#
# Final decision:
#
# At least 2 out of 3 models
# must identify a record as
# anomalous.
#
# ============================================================

def detect_ensemble_anomalies(df):

    # ========================================================
    # EMPTY DATA
    # ========================================================

    if df is None or df.empty:

        index = (
            df.index
            if df is not None
            else []
        )

        empty_mask = pd.Series(
            False,
            index=index
        )

        empty_results = pd.DataFrame(
            index=index
        )

        return (
            0,
            empty_mask,
            empty_results,
            pd.DataFrame()
        )

    # ========================================================
    # NUMERICAL COLUMNS ONLY
    # ========================================================

    numeric_columns = (
        df
        .select_dtypes(
            include=np.number
        )
        .columns
        .tolist()
    )

    # Ensemble ML models require numerical
    # features.

    if not numeric_columns:

        result_df = pd.DataFrame(
            index=df.index
        )

        result_df[
            "Isolation Forest"
        ] = "Not Available"

        result_df[
            "LOF"
        ] = "Not Available"

        result_df[
            "DBSCAN"
        ] = "Not Available"

        result_df[
            "Votes"
        ] = 0

        result_df[
            "Ensemble Result"
        ] = "Normal"

        return (
            0,
            pd.Series(
                False,
                index=df.index
            ),
            result_df,
            pd.DataFrame()
        )

    # ========================================================
    # PREPARE DATA
    # ========================================================

    numeric_data = (
        df[
            numeric_columns
        ]
        .apply(
            pd.to_numeric,
            errors="coerce"
        )
        .astype(float)
    )

    # --------------------------------------------------------
    # Missing values are filled only for ML detection.
    #
    # This DOES NOT modify the actual dataset.
    # --------------------------------------------------------

    numeric_data = (
        numeric_data
        .fillna(
            numeric_data.median()
        )
    )

    numeric_data = (
        numeric_data
        .fillna(0.0)
    )

    # ========================================================
    # REMOVE CONSTANT COLUMNS
    # ========================================================

    usable_columns = []

    for column in numeric_data.columns:

        try:

            if (
                numeric_data[column]
                .nunique(
                    dropna=False
                )
                > 1
            ):

                usable_columns.append(
                    column
                )

        except Exception:
            pass

    if not usable_columns:

        result_df = pd.DataFrame(
            index=df.index
        )

        result_df[
            "Isolation Forest"
        ] = "Normal"

        result_df[
            "LOF"
        ] = "Normal"

        result_df[
            "DBSCAN"
        ] = "Normal"

        result_df[
            "Votes"
        ] = 0

        result_df[
            "Ensemble Result"
        ] = "Normal"

        return (
            0,
            pd.Series(
                False,
                index=df.index
            ),
            result_df,
            pd.DataFrame()
        )

    numeric_data = (
        numeric_data[
            usable_columns
        ]
    )

    # ========================================================
    # STANDARDIZATION
    # ========================================================

    try:

        scaler = StandardScaler()

        scaled_data = (
            scaler
            .fit_transform(
                numeric_data
            )
        )

    except Exception:

        scaled_data = (
            numeric_data
            .to_numpy(
                dtype=float
            )
        )

    n_samples = len(
        scaled_data
    )

    # ========================================================
    # TOO FEW RECORDS
    # ========================================================

    if n_samples < 3:

        result_df = pd.DataFrame(
            index=df.index
        )

        result_df[
            "Isolation Forest"
        ] = "Normal"

        result_df[
            "LOF"
        ] = "Normal"

        result_df[
            "DBSCAN"
        ] = "Normal"

        result_df[
            "Votes"
        ] = 0

        result_df[
            "Ensemble Result"
        ] = "Normal"

        return (
            0,
            pd.Series(
                False,
                index=df.index
            ),
            result_df,
            pd.DataFrame()
        )

    # ========================================================
    # MODEL 1
    # ISOLATION FOREST
    # ========================================================

    isolation_mask = np.zeros(
        n_samples,
        dtype=bool
    )

    try:

        isolation_model = (
            IsolationForest(
                n_estimators=200,
                contamination="auto",
                random_state=42
            )
        )

        isolation_prediction = (
            isolation_model
            .fit_predict(
                scaled_data
            )
        )

        # -1 = anomaly
        #  1 = normal

        isolation_mask = (
            isolation_prediction == -1
        )

    except Exception:

        isolation_mask = np.zeros(
            n_samples,
            dtype=bool
        )

    # ========================================================
    # MODEL 2
    # LOCAL OUTLIER FACTOR
    # ========================================================

    lof_mask = np.zeros(
        n_samples,
        dtype=bool
    )

    try:

        neighbors = min(
            20,
            n_samples - 1
        )

        if neighbors >= 2:

            lof_model = (
                LocalOutlierFactor(
                    n_neighbors=neighbors,
                    contamination="auto"
                )
            )

            lof_prediction = (
                lof_model
                .fit_predict(
                    scaled_data
                )
            )

            # -1 = anomaly
            #  1 = normal

            lof_mask = (
                lof_prediction == -1
            )

    except Exception:

        lof_mask = np.zeros(
            n_samples,
            dtype=bool
        )

    # ========================================================
    # MODEL 3
    # DBSCAN
    # ========================================================

    dbscan_mask = np.zeros(
        n_samples,
        dtype=bool
    )

    try:

        min_samples = min(
            5,
            n_samples
        )

        if min_samples >= 2:

            dbscan_model = DBSCAN(
                eps=1.5,
                min_samples=min_samples
            )

            dbscan_labels = (
                dbscan_model
                .fit_predict(
                    scaled_data
                )
            )

            # DBSCAN:
            # -1 = noise/anomaly

            dbscan_mask = (
                dbscan_labels == -1
            )

    except Exception:

        dbscan_mask = np.zeros(
            n_samples,
            dtype=bool
        )

    # ========================================================
    # DUPLICATES ARE NOT ANOMALIES
    # ========================================================

    duplicate_mask = (
        df
        .duplicated(
            keep=False
        )
        .to_numpy()
    )

    isolation_mask = (
        isolation_mask
        &
        ~duplicate_mask
    )

    lof_mask = (
        lof_mask
        &
        ~duplicate_mask
    )

    dbscan_mask = (
        dbscan_mask
        &
        ~duplicate_mask
    )

    # ========================================================
    # MAJORITY VOTING
    # ========================================================

    votes = (
        isolation_mask.astype(int)
        +
        lof_mask.astype(int)
        +
        dbscan_mask.astype(int)
    )

    # --------------------------------------------------------
    # 2 OR MORE MODELS = ENSEMBLE ANOMALY
    # --------------------------------------------------------

    ensemble_mask = (
        votes >= 2
    )

    # ========================================================
    # RESULT TABLE
    # ========================================================

    result_df = pd.DataFrame(
        index=df.index
    )

    result_df[
        "Isolation Forest"
    ] = np.where(
        isolation_mask,
        "Anomaly",
        "Normal"
    )

    result_df[
        "LOF"
    ] = np.where(
        lof_mask,
        "Anomaly",
        "Normal"
    )

    result_df[
        "DBSCAN"
    ] = np.where(
        dbscan_mask,
        "Anomaly",
        "Normal"
    )

    result_df[
        "Votes"
    ] = votes

    result_df[
        "Ensemble Result"
    ] = np.where(
        ensemble_mask,
        "Anomaly",
        "Normal"
    )

    # ========================================================
    # ANOMALY RECORDS
    # ========================================================

    anomaly_records = (
        df[
            ensemble_mask
        ]
        .copy()
    )

    if not anomaly_records.empty:

        detected_by = []

        anomaly_positions = np.where(
            ensemble_mask
        )[0]

        for position in anomaly_positions:

            models = []

            if isolation_mask[
                position
            ]:

                models.append(
                    "Isolation Forest"
                )

            if lof_mask[
                position
            ]:

                models.append(
                    "LOF"
                )

            if dbscan_mask[
                position
            ]:

                models.append(
                    "DBSCAN"
                )

            detected_by.append(
                ", ".join(models)
            )

        anomaly_records.insert(
            0,
            "Ensemble Votes",
            votes[
                ensemble_mask
            ]
        )

        anomaly_records.insert(
            1,
            "Detected By",
            detected_by
        )

    count = int(
        ensemble_mask.sum()
    )

    return (
        count,

        pd.Series(
            ensemble_mask,
            index=df.index
        ),

        result_df,

        anomaly_records
    )


# ============================================================
# DISPLAY QUALITY CALCULATION
# ============================================================

def show_quality_calculation(before_df, after_df):

    before_details = calculate_quality_details(before_df)
    after_details = calculate_quality_details(after_df)

    before_score = before_details["overall_quality"]
    after_score = after_details["overall_quality"]
    improvement = after_score - before_score

    st.subheader("📐 How Data Quality Score Is Calculated")
    st.caption(
        "Every percentage is calculated from the actual uploaded "
        "dataset and the actual statistical/ML detections. "
        "Nothing is hard-coded."
    )

    with st.expander("🔎 Show Detailed Before & After Calculation", expanded=False):

        st.markdown("### 📌 Scoring Formula")
        st.markdown(
            "The final Data Quality Score is a weighted combination "
            "of five measurable quality components."
        )
        st.latex(
            r"""
            Score = (Completeness × 0.30) + (Uniqueness × 0.20)
            + (Consistency × 0.20) + (IQR\ Quality × 0.15)
            + (Ensemble\ Quality × 0.15)
            """
        )

        def show_details(title, d):
            st.markdown(f"### {title}")

            st.markdown(
                f"**1️⃣ Completeness**  \n"
                f"Total cells = {d['rows']:,} × {d['columns']:,} = {d['total_cells']:,}  \n"
                f"Missing cells = {d['missing']:,}  \n"
                f"Complete cells = {d['total_cells']:,} − {d['missing']:,} = {d['complete_cells']:,}  \n"
                f"**Completeness = ({d['complete_cells']:,} ÷ {d['total_cells']:,}) × 100 = {d['completeness']:.2f}%**"
            )

            st.markdown(
                f"**2️⃣ Uniqueness**  \n"
                f"Total rows = {d['rows']:,}  \n"
                f"Duplicate rows = {d['duplicates']:,}  \n"
                f"Non-duplicate rows = {d['rows']:,} − {d['duplicates']:,} = {d['unique_rows']:,}  \n"
                f"**Uniqueness = ({d['unique_rows']:,} ÷ {d['rows']:,}) × 100 = {d['uniqueness']:.2f}%**"
            )

            st.markdown(
                f"**3️⃣ Consistency**  \n"
                f"Numeric values checked = {d['consistency_checked']:,}  \n"
                f"Statistical inconsistencies = {d['consistency_issues']:,}  \n"
                f"Valid values = {max(d['consistency_checked'] - d['consistency_issues'], 0):,}  \n"
                f"**Consistency = (Valid ÷ Checked) × 100 = {d['consistency']:.2f}%**"
            )

            st.markdown(
                f"**4️⃣ IQR Outlier Quality**  \n"
                f"Rows checked by IQR = {d['iqr_rows_checked']:,}  \n"
                f"IQR outlier rows = {d['iqr_outliers']:,}  \n"
                f"Non-outlier rows = {max(d['iqr_rows_checked'] - d['iqr_outliers'], 0):,}  \n"
                f"**IQR Quality = (Non-outlier rows ÷ Rows checked) × 100 = {d['iqr_quality']:.2f}%**"
            )

            st.markdown(
                f"**5️⃣ Ensemble Anomaly Quality**  \n"
                f"Rows checked = {d['ensemble_rows_checked']:,}  \n"
                f"Ensemble anomalies = {d['ensemble_anomalies']:,}  \n"
                f"Normal rows = {max(d['ensemble_rows_checked'] - d['ensemble_anomalies'], 0):,}  \n"
                f"**Ensemble Quality = (Normal rows ÷ Rows checked) × 100 = {d['ensemble_quality']:.2f}%**"
            )

            st.markdown("#### 🧮 Final Weighted Calculation")
            st.code(
                f"({d['completeness']:.2f} × 0.30) + "
                f"({d['uniqueness']:.2f} × 0.20) + "
                f"({d['consistency']:.2f} × 0.20) + "
                f"({d['iqr_quality']:.2f} × 0.15) + "
                f"({d['ensemble_quality']:.2f} × 0.15)\n\n"
                f"= {d['overall_quality']:.2f}%",
                language="text"
            )

        show_details("🔴 Before Cleaning", before_details)
        st.divider()
        show_details("🟢 After Cleaning", after_details)

        st.divider()
        st.markdown("### 📈 Cleaning Improvement")
        st.markdown(
            f"**After Score − Before Score**  \n"
            f"{after_score:.2f}% − {before_score:.2f}% = **{improvement:+.2f} percentage points**"
        )

        st.info(
            "💡 This is a Data Quality Score, not ML classification "
            "accuracy. The ensemble anomaly component uses the actual "
            "Isolation Forest + LOF + DBSCAN majority-vote result."
        )



# ============================================================
# MAIN PAGE
# ============================================================

def show(go):

    # ========================================================
    # TITLE
    # ========================================================

    st.title(
        "🧠 AI Cleaning Core"
    )

    st.caption(
        "Detect • Analyse • Repair • Preserve"
    )

    st.divider()

    # ========================================================
    # CHECK DATA
    # ========================================================

    if (
        "original_df" not in st.session_state
        or
        st.session_state.original_df is None
    ):

        st.error(
            "❌ No dataset loaded."
        )

        if st.button(
            "⬅ Back to Upload",
            width="stretch"
        ):

            go("upload")

        return

    # ========================================================
    # ORIGINAL DATA
    # ========================================================

    df = (
        st.session_state
        .original_df
        .copy()
    )

    # ========================================================
    # BEFORE QUALITY
    # ========================================================

    (
        before_score,
        missing_before,
        duplicates_before
    ) = calculate_quality(
        df
    )

    before_details = (
        calculate_quality_details(
            df
        )
    )

    # ========================================================
    # IQR BOUNDS
    # ========================================================

    original_bounds = (
        calculate_iqr_bounds(
            df
        )
    )

    # ========================================================
    # BEFORE IQR OUTLIERS
    # ========================================================

    (
        outliers_before,
        outlier_mask_before
    ) = detect_outliers(
        df,
        original_bounds
    )

    outlier_records_before = (
        df[
            outlier_mask_before
        ]
        .copy()
    )

    # ========================================================
    # BEFORE ENSEMBLE
    # ========================================================

    (
        ensemble_before_count,
        ensemble_before_mask,
        ensemble_before_results,
        ensemble_before_records
    ) = detect_ensemble_anomalies(
        df
    )

    # ========================================================
    # STATISTICAL INCONSISTENCIES
    # ========================================================

    inconsistency_df = (
        detect_statistical_inconsistencies(
            df,
            original_bounds
        )
    )

    if not inconsistency_df.empty:

        inconsistency_count = int(
            inconsistency_df[
                "Issues"
            ].sum()
        )

    else:

        inconsistency_count = 0

    # ========================================================
    # BEFORE CLEANING
    # ========================================================

    st.subheader(
        "🔴 Before Cleaning"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Data Quality Score",
        f"{before_score:.2f}%"
    )

    c2.metric(
        "Missing Values",
        missing_before
    )

    c3.metric(
        "Duplicate Rows",
        duplicates_before
    )

    c4.metric(
        "IQR Outliers",
        outliers_before
    )

    # ========================================================
    # ENSEMBLE ANOMALY DETECTION
    # ========================================================

    st.subheader(
        "🤖 Ensemble Anomaly Detection"
    )

    st.caption(
        "Combines Isolation Forest, LOF, and DBSCAN to detect anomalous records. "
        "A record is a high-confidence ensemble anomaly when at least 2 of the 3 models agree."
    )

    ec1, ec2, ec3, ec4 = st.columns(4)

    isolation_before_count = int(
        (
            ensemble_before_results[
                "Isolation Forest"
            ]
            == "Anomaly"
        )
        .sum()
    )

    lof_before_count = int(
        (
            ensemble_before_results[
                "LOF"
            ]
            == "Anomaly"
        )
        .sum()
    )

    dbscan_before_count = int(
        (
            ensemble_before_results[
                "DBSCAN"
            ]
            == "Anomaly"
        )
        .sum()
    )

    ec1.metric(
        "Isolation Forest",
        isolation_before_count
    )

    ec2.metric(
        "LOF",
        lof_before_count
    )

    ec3.metric(
        "DBSCAN",
        dbscan_before_count
    )

    ec4.metric(
        "Ensemble Anomalies",
        ensemble_before_count
    )

    # ========================================================
    # ENSEMBLE DETAILS
    # ========================================================

    with st.expander(
        "🔎 View Ensemble Detection Details",
        expanded=False
    ):

        st.info(
            "Majority Voting Rule: "
            "2 or more anomaly votes = Ensemble Anomaly."
        )

        display_ensemble = (
            ensemble_before_results
            .copy()
        )

        display_ensemble.insert(
            0,
            "Row",
            display_ensemble.index
        )

        st.dataframe(
            display_ensemble,
            width="stretch"
        )

        if ensemble_before_count > 0:

            st.subheader(
                "⚠️ Ensemble Anomaly Records"
            )

            st.dataframe(
                ensemble_before_records,
                width="stretch"
            )

        else:

            st.success(
                "No high-confidence ensemble anomalies detected."
            )

    # ========================================================
    # DETECTED DATA QUALITY ISSUES
    # ========================================================

    st.subheader(
        "🔍 Detected Data Quality Issues"
    )

    issues = pd.DataFrame({

        "Issue": [

            "Missing Values",

            "Duplicate Records",

            "IQR Outliers",

            "Ensemble Anomalies",

            "Statistical Inconsistencies"
        ],

        "Detected": [

            missing_before,

            duplicates_before,

            outliers_before,

            ensemble_before_count,

            inconsistency_count
        ]
    })

    st.dataframe(
        issues,
        width="stretch",
        hide_index=True
    )

    # ========================================================
    # IQR OUTLIER RECORDS
    # ========================================================

    if outliers_before > 0:

        with st.expander(
            "📈 View Detected IQR Outlier Records",
            expanded=False
        ):

            st.dataframe(
                outlier_records_before,
                width="stretch"
            )

    # ========================================================
    # ORIGINAL DATA
    # ========================================================

    with st.expander(
        "📋 View Original Dataset",
        expanded=False
    ):

        st.dataframe(
            df.head(100),
            width="stretch"
        )

    # ========================================================
    # CLEANING BUTTON
    # ========================================================

    st.divider()

    if st.button(
        "⚡ ACTIVATE AI CLEANING CORE",
        type="primary",
        width="stretch"
    ):

        with st.spinner(
            "AI is analysing and cleaning the dataset..."
        ):

            # =================================================
            # STEP 1
            # MISSING VALUE CLEANING
            # =================================================

            cleaned = (
                clean_missing_values(
                    df
                )
            )

            # =================================================
            # STEP 2
            # IQR OUTLIER TREATMENT
            # =================================================

            cleaned = (
                treat_outliers(
                    cleaned,
                    original_bounds
                )
            )

            # =================================================
            # STEP 3
            # RESTORE INTEGER COLUMNS
            # =================================================

            cleaned = (
                restore_integer_columns(
                    cleaned,
                    df
                )
            )

            # =================================================
            # STEP 4
            # AFTER QUALITY
            # =================================================

            (
                after_score,
                missing_after,
                duplicates_after
            ) = calculate_quality(
                cleaned
            )

            # =================================================
            # STEP 5
            # AFTER IQR OUTLIERS
            # =================================================

            (
                outliers_after,
                outlier_mask_after
            ) = detect_outliers(
                cleaned,
                original_bounds
            )

            outlier_records_after = (
                cleaned[
                    outlier_mask_after
                ]
                .copy()
            )

            # =================================================
            # STEP 6
            # AFTER ENSEMBLE
            # =================================================

            (
                ensemble_after_count,
                ensemble_after_mask,
                ensemble_after_results,
                ensemble_after_records
            ) = detect_ensemble_anomalies(
                cleaned
            )

        # ====================================================
        # SAVE CLEANED DATA
        # ====================================================

        st.session_state.cleaned_df = (
            cleaned
        )

        # ====================================================
        # SAVE QUALITY RESULTS
        # ====================================================

        st.session_state.quality_before = (
            float(
                before_score
            )
        )

        st.session_state.quality_after = (
            float(
                after_score
            )
        )

        # ====================================================
        # SAVE MISSING VALUES
        # ====================================================

        st.session_state.missing_before = (
            int(
                missing_before
            )
        )

        st.session_state.missing_after = (
            int(
                missing_after
            )
        )

        # ====================================================
        # SAVE DUPLICATES
        # ====================================================

        st.session_state.duplicates_before = (
            int(
                duplicates_before
            )
        )

        st.session_state.duplicates_after = (
            int(
                duplicates_after
            )
        )

        # ====================================================
        # SAVE OUTLIERS
        # ====================================================

        st.session_state.outliers_before = (
            int(
                outliers_before
            )
        )

        st.session_state.outliers_after = (
            int(
                outliers_after
            )
        )

        st.session_state.outlier_mask_before = (
            outlier_mask_before
        )

        st.session_state.outlier_mask_after = (
            outlier_mask_after
        )

        st.session_state.outlier_records_before = (
            outlier_records_before
        )

        st.session_state.outlier_records_after = (
            outlier_records_after
        )

        # ====================================================
        # SAVE IQR BOUNDS
        # ====================================================

        st.session_state.original_iqr_bounds = (
            original_bounds
        )

        # ====================================================
        # SAVE INCONSISTENCIES
        # ====================================================

        st.session_state.inconsistency_changes = (
            int(
                inconsistency_count
            )
        )

        # ====================================================
        # SAVE ENSEMBLE RESULTS
        # ====================================================

        st.session_state.ensemble_before_count = (
            int(
                ensemble_before_count
            )
        )

        st.session_state.ensemble_after_count = (
            int(
                ensemble_after_count
            )
        )

        st.session_state.ensemble_before_mask = (
            ensemble_before_mask
        )

        st.session_state.ensemble_after_mask = (
            ensemble_after_mask
        )

        st.session_state.ensemble_before_results = (
            ensemble_before_results
        )

        st.session_state.ensemble_after_results = (
            ensemble_after_results
        )

        st.session_state.ensemble_before_records = (
            ensemble_before_records
        )

        st.session_state.ensemble_after_records = (
            ensemble_after_records
        )

        # ====================================================
        # CLEANING STATUS
        # ====================================================

        st.session_state.cleaning_completed = (
            True
        )

        # ====================================================
        # SUCCESS
        # ====================================================

        st.success(
            "✅ Cleaning and ensemble anomaly analysis "
            "completed successfully."
        )

    # ========================================================
    # AFTER CLEANING
    # ========================================================

    if (
        st.session_state.get(
            "cleaned_df"
        ) is not None
    ):

        cleaned = (
            st.session_state
            .cleaned_df
        )

        saved_after_score = float(
            st.session_state.get(
                "quality_after",
                0.0
            )
        )

        saved_missing_after = int(
            st.session_state.get(
                "missing_after",
                0
            )
        )

        saved_duplicates_after = int(
            st.session_state.get(
                "duplicates_after",
                0
            )
        )

        saved_outliers_after = int(
            st.session_state.get(
                "outliers_after",
                0
            )
        )

        saved_ensemble_after = int(
            st.session_state.get(
                "ensemble_after_count",
                0
            )
        )

        improvement = (
            saved_after_score -
            before_score
        )

        # ====================================================
        # AFTER RESULTS
        # ====================================================

        st.divider()

        st.subheader(
            "🟢 After Cleaning"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Before",
            f"{before_score:.2f}%"
        )

        c2.metric(
            "After",
            f"{saved_after_score:.2f}%"
        )

        c3.metric(
            "Improvement",
            f"{improvement:+.2f}%"
        )

        c4.metric(
            "Remaining IQR Outliers",
            saved_outliers_after
        )

        # ====================================================
        # QUALITY CALCULATION
        # ====================================================

        show_quality_calculation(
            df,
            cleaned
        )

        # ====================================================
        # AFTER ENSEMBLE
        # ====================================================

        st.subheader(
            "🤖 Ensemble Results After Cleaning"
        )

        saved_ensemble_results = (
            st.session_state.get(
                "ensemble_after_results",
                pd.DataFrame()
            )
        )

        if not saved_ensemble_results.empty:

            isolation_after_count = int(
                (
                    saved_ensemble_results[
                        "Isolation Forest"
                    ]
                    == "Anomaly"
                )
                .sum()
            )

            lof_after_count = int(
                (
                    saved_ensemble_results[
                        "LOF"
                    ]
                    == "Anomaly"
                )
                .sum()
            )

            dbscan_after_count = int(
                (
                    saved_ensemble_results[
                        "DBSCAN"
                    ]
                    == "Anomaly"
                )
                .sum()
            )

        else:

            isolation_after_count = 0
            lof_after_count = 0
            dbscan_after_count = 0

        ae1, ae2, ae3, ae4 = st.columns(4)

        ae1.metric(
            "Isolation Forest",
            isolation_after_count
        )

        ae2.metric(
            "LOF",
            lof_after_count
        )

        ae3.metric(
            "DBSCAN",
            dbscan_after_count
        )

        ae4.metric(
            "Ensemble Anomalies",
            saved_ensemble_after
        )

        # ====================================================
        # AFTER ENSEMBLE DETAILS
        # ====================================================

        with st.expander(
            "🔎 View After-Cleaning Ensemble Details",
            expanded=False
        ):

            if not saved_ensemble_results.empty:

                display_after_ensemble = (
                    saved_ensemble_results
                    .copy()
                )

                display_after_ensemble.insert(
                    0,
                    "Row",
                    display_after_ensemble.index
                )

                st.dataframe(
                    display_after_ensemble,
                    width="stretch"
                )

            saved_ensemble_records = (
                st.session_state.get(
                    "ensemble_after_records",
                    pd.DataFrame()
                )
            )

            if not saved_ensemble_records.empty:

                st.subheader(
                    "⚠️ Remaining Ensemble Anomalies"
                )

                st.dataframe(
                    saved_ensemble_records,
                    width="stretch"
                )

            else:

                st.success(
                    "No high-confidence ensemble anomalies remain."
                )

        # ====================================================
        # CLEANED DATA
        # ====================================================

        with st.expander(
            "✨ View Cleaned Dataset",
            expanded=True
        ):

            st.dataframe(
                cleaned.head(100),
                width="stretch"
            )

        # ====================================================
        # CLEANING SUMMARY
        # ====================================================

        st.subheader(
            "🧾 Cleaning Summary"
        )

        summary = pd.DataFrame({

            "Data Quality Check": [

                "Missing Values",

                "Duplicate Records",

                "IQR Outliers",

                "Ensemble Anomalies"
            ],

            "Before": [

                missing_before,

                duplicates_before,

                outliers_before,

                ensemble_before_count
            ],

            "After": [

                saved_missing_after,

                saved_duplicates_after,

                saved_outliers_after,

                saved_ensemble_after
            ]
        })

        st.dataframe(
            summary,
            width="stretch",
            hide_index=True
        )

        # ====================================================
        # IMPORTANT INFORMATION
        # ====================================================

        st.info(
            "ℹ️ Duplicate records are detected but preserved. "
            "Ensemble anomalies are detected and reported "
            "for inspection; they are not automatically deleted."
        )

        # ====================================================
        # NAVIGATION
        # ====================================================

        st.divider()

        if st.button(
            "📊 OPEN DATA INSIGHTS",
            type="primary",
            width="stretch"
        ):

            go("insights")