# performance_logger.py
import csv, os, datetime

LOG_FILE = "performance_log.csv"
HEADERS = ["timestamp", "user", "question", "answer", "score", "feedback", "reasoning"]

def log_performance(question, answer, score, feedback, reasoning, user="demo_user"):
    # create file with headers if missing
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(HEADERS)

    ts = datetime.datetime.now().isoformat(timespec="seconds")
    row = [ts, user, question, answer, score, feedback, reasoning]

    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(row)

    print(f"[✔] Logged entry for '{question[:40]}...'")

# Example run
if __name__ == "__main__":
    log_performance(
        question="Describe a challenging PM decision you made.",
        answer="I prioritized performance improvements over new features.",
        score=8,
        feedback="Good tradeoff reasoning; quantify metrics next time.",
        reasoning="Used data to justify decision, clear communication.",
        user="harshit_demo"
    )