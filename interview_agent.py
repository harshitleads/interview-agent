import csv
import os
import datetime
import hashlib
import ollama
import re
from collections import Counter

# === CONFIG ===
MODEL = "phi3:mini"
CSV_FILE = "user_logs.csv"
CSV_FIELDS = ["Date", "UserID", "Name", "Session", "Score", "Strength", "Weakness", "Summary"]

# === Generate a new interview question ===
def generate_question():
    prompt = (
        "You are a Product Management interview coach. "
        "Generate ONE realistic PM interview question. "
        "Rotate between Product Design, Execution, Metrics, and Strategy topics. "
        "Keep it short and clear, no numbering or explanation."
    )
    try:
        response = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
        return response["message"]["content"].strip()
    except Exception as e:
        print(f"⚠️ Question generation failed: {e}")
        # fallback in case local model fails
        fallback = [
            "Product Design: Design a feature to reduce user churn in a subscription app.",
            "Execution: How would you roll out a feature globally with limited engineering resources?",
            "Metrics: What is the North Star metric for a ride-sharing platform?",
            "Strategy: Should Netflix enter live sports streaming? Why or why not?"
        ]
        import random
        return random.choice(fallback)

# === Ensure CSV exists with the correct headers ===
def init_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()

# === Generate or retrieve user_id ===
def get_user_id(name):
    # Create a short, consistent unique ID (6-char hash)
    return hashlib.md5(name.lower().encode()).hexdigest()[:6]

# === Parse feedback from model output ===
def parse_feedback(feedback_text):
    # Initialize defaults
    score = "0"
    strengths = []
    weaknesses = []
    summary_lines = []

    lines = feedback_text.splitlines()
    for line in lines:
        line_lower = line.lower()
        if "score" in line_lower:
            # Extract numeric score out of 10
            import re
            match = re.search(r'(\d+(\.\d+)?)', line)
            if match:
                score = match.group(1)
        elif "strength" in line_lower:
            # Extract strengths, assume listed after colon or dash
            parts = line.split(":", 1)
            if len(parts) > 1:
                strengths = [s.strip() for s in parts[1].split(",") if s.strip()]
            else:
                # fallback: take after dash
                parts = line.split("-", 1)
                if len(parts) > 1:
                    strengths = [s.strip() for s in parts[1].split(",") if s.strip()]
        elif "weakness" in line_lower or "focus" in line_lower:
            parts = line.split(":", 1)
            if len(parts) > 1:
                weaknesses = [w.strip() for w in parts[1].split(",") if w.strip()]
            else:
                parts = line.split("-", 1)
                if len(parts) > 1:
                    weaknesses = [w.strip() for w in parts[1].split(",") if w.strip()]
        else:
            summary_lines.append(line.strip())

    # If no explicit weaknesses found, look for implicit weakness phrases in all lines
    if not weaknesses:
        implicit_weakness_patterns = [
            r'\bcould\b',
            r'\bshould\b',
            r'\bimprove\b',
            r'needs work',
            r'limitation',
            r'area to work',
        ]
        implicit_weaknesses_found = []
        for line in lines:
            line_lower = line.lower()
            for pattern in implicit_weakness_patterns:
                if re.search(pattern, line_lower):
                    implicit_weaknesses_found.append(line.strip())
                    break
        if implicit_weaknesses_found:
            weaknesses.extend(implicit_weaknesses_found)

    summary = "\n".join([line for line in summary_lines if line])
    # If no summary lines, fallback to full feedback
    if not summary:
        summary = feedback_text.strip()

    # If strengths or weaknesses empty, fallback to 'N/A'
    strengths_text = ", ".join(strengths) if strengths else "N/A"
    weaknesses_text = ", ".join(weaknesses) if weaknesses else "N/A"

    return score, strengths_text, weaknesses_text, summary

# === Save a new session to CSV ===
def save_to_csv(user_id, name, session, score, strength, weakness, summary):
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writerow({
            "Date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "UserID": user_id,
            "Name": name,
            "Session": session,
            "Score": score,
            "Strength": strength,
            "Weakness": weakness,
            "Summary": summary
        })

# === Fetch and summarize user history ===
def fetch_user_history(user_id):
    if not os.path.exists(CSV_FILE):
        return "No history found yet."
    
    with open(CSV_FILE, "r") as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if r.get("UserID", "").strip().lower() == user_id.strip().lower()]
    
    if not rows:
        return "No previous records found for this user."
    
    # Calculate stats
    scores = []
    strengths_list = []
    weaknesses_list = []
    for r in rows:
        try:
            scores.append(float(r.get("Score", "0")))
        except ValueError:
            pass
        if r.get("Strength", "N/A") != "N/A":
            strengths_list.append(r.get("Strength"))
        if r.get("Weakness", "N/A") != "N/A":
            weaknesses_list.append(r.get("Weakness"))
    total_sessions = len(rows)
    avg_score = sum(scores)/len(scores) if scores else 0
    highest_score = max(scores) if scores else None
    lowest_score = min(scores) if scores else None

    # Normalize confidence score to 0-100 scale
    confidence_score = round((avg_score / 10) * 100)

    # Derive reflection tag from latest summary text by extracting key nouns
    latest_summary = rows[-1].get("Summary", "")
    stopwords = set([
        'the', 'and', 'for', 'with', 'this', 'that', 'from', 'have', 'were', 'would', 'which',
        'about', 'your', 'their', 'there', 'what', 'when', 'how', 'also', 'but', 'not', 'can',
        'should', 'like', 'into', 'than', 'them', 'then', 'only', 'over', 'such'
    ])
    words = re.findall(r'\b[a-zA-Z]{4,}\b', latest_summary.lower())
    filtered_words = [w for w in words if w not in stopwords]
    word_counts = Counter(filtered_words)
    if word_counts:
        most_common = word_counts.most_common(3)
        reflection_tag = " / ".join([w[0].capitalize() for w in most_common])
    else:
        reflection_tag = "General Feedback"

    # Aggregate strengths and weaknesses (unique)
    aggregated_strengths = set()
    for s in strengths_list:
        for part in s.split(","):
            aggregated_strengths.add(part.strip())
    aggregated_weaknesses = set()
    for w in weaknesses_list:
        for part in w.split(","):
            aggregated_weaknesses.add(part.strip())
    aggregated_strengths_text = ", ".join(sorted(aggregated_strengths)) if aggregated_strengths else "N/A"
    aggregated_weaknesses_text = ", ".join(sorted(aggregated_weaknesses)) if aggregated_weaknesses else "N/A"

    stats_text = (
        f"Total Sessions: {total_sessions}\n"
        f"Average Score: {avg_score:.2f}\n"
        f"Highest Score: {highest_score if highest_score is not None else 'N/A'}\n"
        f"Lowest Score: {lowest_score if lowest_score is not None else 'N/A'}\n"
        f"Confidence Score: {confidence_score}\n"
        f"Recommended Focus: {reflection_tag}\n\n"
        f"Overall Strengths: {aggregated_strengths_text}\n"
        f"Overall Weaknesses: {aggregated_weaknesses_text}\n"
    )

    # Prepare progression list for up to last 5 sessions
    progression_lines = []
    last_sessions = rows[-5:]
    for i, session in enumerate(last_sessions, 1):
        score = session.get("Score", "N/A")
        strength = session.get("Strength", "N/A")
        weakness = session.get("Weakness", "N/A")
        progression_lines.append(f"Session {i} → Score: {score} | Strength: {strength} | Focus: {weakness}")

    progression_text = "User Progression (last 5 sessions):\n" + "\n".join(progression_lines) + "\n"

    # If few sessions, skip summarization to save resources
    if total_sessions < 3:
        summary_text = "Not enough sessions to generate a detailed summary."
    else:
        # Check if last row already has a non-empty summary that is not a fallback message
        existing_summary = last_sessions[-1].get("Summary", "").strip()
        fallback_messages = ["Summary generation failed.", ""]

        # Determine if the existing summary corresponds to the latest session
        try:
            last_summary_date_str = last_sessions[-1].get("Date", "")
            last_summary_date = datetime.datetime.strptime(last_summary_date_str, "%Y-%m-%d %H:%M:%S")
        except Exception:
            last_summary_date = None

        try:
            latest_session_date_str = rows[-1].get("Date", "")
            latest_session_date = datetime.datetime.strptime(latest_session_date_str, "%Y-%m-%d %H:%M:%S")
        except Exception:
            latest_session_date = None

        # Regenerate if summary is empty or fallback, or if there are newer sessions after last summary
        if (not existing_summary or existing_summary in fallback_messages or
            last_summary_date is None or latest_session_date is None or
            latest_session_date > last_summary_date):
            summary_prompt = (
                "You are an assistant summarizing the user's learning and performance history. "
                "Summarize these sessions into 3-4 concise insights about the user’s progress, "
                "strengths, and weaknesses based on past sessions:\n\n"
            )
            for r in last_sessions:  # last 5 sessions
                summary_prompt += f"- {r['Date']}: {r['Summary']}\n"
            
            try:
                result = ollama.chat(model=MODEL, messages=[{"role": "user", "content": summary_prompt}])
                summary_text = result["message"]["content"]
            except Exception:
                summary_text = "Summary generation failed."
        else:
            summary_text = existing_summary

    return stats_text + "\n" + progression_text + "\nSummary:\n" + summary_text

# === Interactive history browsing ===
def history_mode(user_id, name):
    if not os.path.exists(CSV_FILE):
        print("\nNo history found yet.")
        return

    with open(CSV_FILE, "r") as f:
        reader = csv.DictReader(f)
        sessions = [r for r in reader if r.get("UserID", "").strip().lower() == user_id.strip().lower()]

    if not sessions:
        print("\nNo detailed sessions to display.")
        return

    # Cache summary and last summary date to avoid unnecessary regeneration
    last_sessions = sessions[-5:]
    existing_summary = last_sessions[-1].get("Summary", "").strip()
    fallback_messages = ["Summary generation failed.", ""]

    try:
        last_summary_date_str = last_sessions[-1].get("Date", "")
        last_summary_date = datetime.datetime.strptime(last_summary_date_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        last_summary_date = None

    try:
        latest_session_date_str = sessions[-1].get("Date", "")
        latest_session_date = datetime.datetime.strptime(latest_session_date_str, "%Y-%m-%d %H:%M:%S")
    except Exception:
        latest_session_date = None

    # Fetch stats once
    stats_text = ""
    try:
        stats_text = fetch_user_history(user_id)
    except Exception:
        stats_text = "Error fetching user history."

    def print_sessions_list(sessions_list):
        print("\n--- Previous Interview Sessions ---")
        for idx, session in enumerate(sessions_list, 1):
            date = session["Date"]
            session_type = session["Session"]
            print(f"{idx}. [{date}] {session_type}")

    # Display summary and sessions list once at entry
    print("\n--- Your Performance Summary ---\n")
    print(stats_text)
    print_sessions_list(sessions)

    while True:
        print("\nEnter the number of a session to view details, 'r' to refresh summary and session list, or 'b' to go back to main menu.")
        choice = input("Your choice: ").strip().lower()

        if choice == 'b':
            return
        if choice == 'r':
            # Refresh sessions and summary
            with open(CSV_FILE, "r") as f:
                reader = csv.DictReader(f)
                sessions = [r for r in reader if r.get("UserID", "").strip().lower() == user_id.strip().lower()]
            last_sessions = sessions[-5:]
            try:
                stats_text = fetch_user_history(user_id)
            except Exception:
                stats_text = "Error fetching user history."
            print("\n--- Your Performance Summary ---\n")
            print(stats_text)
            print_sessions_list(sessions)
            continue
        if not choice.isdigit():
            print("Invalid input. Please enter a valid number, 'r', or 'b'.")
            continue

        idx = int(choice)
        if idx < 1 or idx > len(sessions):
            print("Invalid number. Please select a valid session number.")
            continue

        selected = sessions[idx - 1]
        print("\n--- Session Details ---")
        print(f"Date: {selected['Date']}")
        print(f"Session Type: {selected['Session']}")
        print(f"Score: {selected['Score']}")
        print(f"Strength: {selected['Strength']}")
        print(f"Weakness: {selected['Weakness']}")
        print(f"Feedback Summary:\n{selected['Summary']}")

        while True:
            print("\nEnter 'b' to go back to session list or 'm' to return to main menu.")
            nav = input("Your choice: ").strip().lower()
            if nav == 'b':
                # Back to session list without reprinting summary
                print_sessions_list(sessions)
                break
            elif nav == 'm':
                return
            else:
                print("Invalid input. Please enter 'b' or 'm'.")

# === Generate personalized next prompt based on weakness tag ===
def generate_next_prompt(reflection_tag):
    prompt_map = {
        "Metrics": "Let's go deeper — What is the North Star metric for a marketplace product like Airbnb and why?",
        "Execution": "Next challenge: How would you prioritize rolling out a feature across markets with limited engineering resources?",
        "Strategy": "Should Spotify acquire a podcast analytics company? Defend your reasoning.",
        "Design": "Design a feature that improves habit formation in a fitness app with declining retention.",
    }
    
    # Default fallback if reflection tag isn't mapped
    return prompt_map.get(reflection_tag, 
        "Next question: How would you measure success for a newly launched product feature?")

# === Main agent loop ===
def main():
    init_csv()
    
    name = input("Enter your name: ").strip()
    user_id = get_user_id(name)
    print(f"\nWelcome, {name}! (Your ID: {user_id})")
    
    while True:
        print("\nWhat would you like to do?")
        print("1. Start a new interview session")
        print("2. View your history")
        print("3. Exit")
        choice = input("Enter 1, 2, or 3: ").strip()
        
        if choice == '1':
            print("\n--- New Interview Session ---")
            question = generate_question()
            print(f"\nYour question:\n{question}")
            answer = input("\nEnter your answer (press Enter when done): ").strip()
            if not answer:
                print("No answer given. Returning to main menu.")
                continue

            # Ask Ollama model for evaluation
            prompt = (
                "You are a product management interview coach. "
                "Analyze the following user response and provide a structured response with:\n"
                "Score (out of 10):\nStrengths:\nWeaknesses:\nShort feedback summary.\n\n"
                f"User response: {answer}"
            )
            
            try:
                response = ollama.chat(model=MODEL, messages=[{"role": "user", "content": prompt}])
                result = response["message"]["content"]
                print("\nFeedback:\n", result)
                score, strengths, weaknesses, summary = parse_feedback(result)
            except Exception as e:
                print(f"⚠️ Evaluation failed: {e}")
                score, strengths, weaknesses, summary = "0", "N/A", "N/A", "Evaluation failed."

            # Save output with parsed values
            save_to_csv(user_id, name, "Interview Q&A", score, strengths, weaknesses, summary)
            print(f"\nSession saved for {name} ({user_id}).")
            # suggest next personalized question based on performance patterns
            reflection_tag = weaknesses.split(",")[0] if weaknesses and weaknesses != "N/A" else "General"
            next_question = generate_next_prompt(reflection_tag)
            print(f"\n➡️ Recommended next practice question:\n{next_question}")

            # ---- Offer user the chance to answer the recommended question ----
            follow_up = input("\nWould you like to answer this follow-up question now? (y/n): ").strip().lower()

            if follow_up == "y":
                print(f"\nYour follow-up question:\n{next_question}")
                follow_up_answer = input("\nEnter your answer: ").strip()

                if follow_up_answer:
                    eval_prompt = (
                        "You are a product management interview coach. "
                        "Analyze the following user response and provide a structured response with:\n"
                        "Score (out of 10):\nStrengths:\nWeaknesses:\nShort feedback summary.\n\n"
                        f"User response: {follow_up_answer}"
                    )

                    try:
                        response = ollama.chat(model=MODEL, messages=[{"role": "user", "content": eval_prompt}])
                        follow_result = response["message"]["content"]
                        print("\nFeedback:\n", follow_result)
                        score, strengths, weaknesses, summary = parse_feedback(follow_result)
                    except Exception as e:
                        print(f"⚠️ Evaluation failed: {e}")
                        score, strengths, weaknesses, summary = "0", "N/A", "N/A", "Evaluation failed."

                    save_to_csv(user_id, name, "Follow-Up Q&A", score, strengths, weaknesses, summary)
                    print("\nFollow-up session saved.")
        
        elif choice == '2':
            history_mode(user_id, name)
        
        elif choice == '3':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")

if __name__ == "__main__":
    main()