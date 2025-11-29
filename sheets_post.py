import requests, datetime

url = "https://script.google.com/macros/s/AKfycbwIpbYmAnWNsgtP2FfzXjT6nAXrREYzas53dHevdp3ywiEsKf2IQCJhFgoEpJAgdXiWfg/exec"
payload = {
    "timestamp": datetime.datetime.utcnow().isoformat(),
    "question": "Test question",
    "answer": "Testing connection via POST",
    "score": 9,
    "feedback": "Webhook appears to be working.",
    "reasoning": "Received successful response from Apps Script endpoint."
}

response = requests.post(url, json=payload)
print("Response:", response.text)