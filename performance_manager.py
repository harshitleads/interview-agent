import csv
import pandas as pd
from datetime import datetime

# Path to your local CSV file
FILE_PATH = "/Users/H8har/Desktop/Berkeley - Acdemics/Capstones/user_logs.csv"


# ----------------------------
# 1. Logging performance data
# ----------------------------
def log_performance(user_id, question, answer, score, feedback, reasoning, file_path=FILE_PATH):
    """
    Append a user's performance entry to the local CSV file.
    If file doesn't exist, it creates one with proper headers.
    """
    fieldnames = ["timestamp", "user_id", "question", "answer", "score", "feedback", "reasoning"]

    try:
        with open(file_path, "x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
    except FileExistsError:
        pass

    with open(file_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writerow({
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "user_id": user_id,
            "question": question,
            "answer": answer,
            "score": score,
            "feedback": feedback,
            "reasoning": reasoning
        })

    return f"Performance for {user_id} logged successfully."


# ----------------------------
# 2. Fetching user history
# ----------------------------
def get_user_summary(user_name, file_path=FILE_PATH):
    """
    Summarize user's historical performance.
    Returns a readable string summary with strongest & weakest areas.
    """
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        return f"No data file found yet. {user_name} will be the first user!"

    if "user_id" not in df.columns:
        return "The CSV file structure is incomplete — missing 'user_id' column."

    user_df = df[df["user_id"].str.lower() == user_name.lower()]

    if user_df.empty:
        return f"No history found for {user_name}. Starting a fresh session."

    avg_score = round(user_df["score"].mean(), 2)
    num_questions = len(user_df)

    # Handle possible non-numeric scores
    user_df = user_df[pd.to_numeric(user_df["score"], errors="coerce").notnull()]

    strongest = user_df.loc[user_df["score"].idxmax(), "question"]
    weakest = user_df.loc[user_df["score"].idxmin(), "question"]

    summary = (
        f"📊 **Performance summary for {user_name}:**\n"
        f"- Questions attempted: {num_questions}\n"
        f"- Average score: {avg_score}\n"
        f"- Strongest area: “{strongest}”\n"
        f"- Weakest area: “{weakest}”\n"
    )
    return summary