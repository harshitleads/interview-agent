import pandas as pd

def get_user_summary(user_name, file_path="data/user_logs.csv"):
    """
    Fetch a user's past performance from the local CSV file and return summary stats.
    """
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        return f"No data file found yet. {user_name} will be the first user!"

    if "user_id" not in df.columns:
        return "The CSV file structure is incomplete — missing 'user_id' column."

    # Filter for that user
    user_df = df[df["user_id"].str.lower() == user_name.lower()]

    if user_df.empty:
        return f"No history found for {user_name}. Starting a fresh session."

    avg_score = round(user_df["score"].mean(), 2)
    num_questions = len(user_df)

    # Strongest and weakest topics
    strongest = user_df.loc[user_df["score"].idxmax(), "question"]
    weakest = user_df.loc[user_df["score"].idxmin(), "question"]

    summary = (
        f"Performance summary for {user_name}:\n"
        f"- Questions attempted: {num_questions}\n"
        f"- Average score: {avg_score}\n"
        f"- Strongest area: '{strongest}'\n"
        f"- Weakest area: '{weakest}'\n"
    )
    return summary