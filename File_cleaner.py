import re

with open("user_logs_fixed.csv", "r", encoding="utf-8") as f:
    content = f.read()

# Step 1: Remove bad enclosing quotes before timestamp
content = re.sub(r'^"', '', content)
# Step 2: Fix embedded header/first row issue
content = content.replace('reasoning"', 'reasoning\n')
# Step 3: Ensure each entry starts with a timestamp pattern
content = re.sub(r'(?<!\n)(2025-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2})', r'\n\1', content)
# Step 4: Save clean CSV
with open("user_logs_final.csv", "w", encoding="utf-8") as f:
    f.write(content)

print("✅ user_logs_final.csv created successfully.")