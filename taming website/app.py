
import os
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATA_SOURCE_ID = os.getenv("NOTION_DATA_SOURCE_ID")
NOTION_VERSION = os.getenv("NOTION_VERSION", "2025-09-03")


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/feedback", methods=["POST"])
def submit_feedback():
    data = request.get_json(silent=True) or {}

    student_name = data.get("student_name", "").strip()
    email = data.get("email", "").strip()
    course = data.get("course", "").strip()
    rating = data.get("rating")
    teaching_quality = data.get("teaching_quality", "").strip()
    comments = data.get("comments", "").strip()

    if not all([student_name, email, course, rating, comments]):
        return jsonify({"error": "Please complete all required fields."}), 400

    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Rating must be between 1 and 5."}), 400

    if not NOTION_TOKEN or not NOTION_DATA_SOURCE_ID:
        return jsonify({"error": "Notion credentials are missing."}), 500

    payload = {
        "parent": {
            "type": "data_source_id",
            "data_source_id": NOTION_DATA_SOURCE_ID
        },
        "properties": {
            "Student Name": {
                "title": [
                    {"text": {"content": student_name}}
                ]
            },
            "Email": {
                "email": email
            },
            "Course": {
                "rich_text": [
                    {"text": {"content": course}}
                ]
            },
            "Rating": {
                "number": rating
            },
            "Teaching Quality": {
                "rich_text": [
                    {"text": {"content": teaching_quality or "Not provided"}}
                ]
            },
            "Suggestions": {
                "rich_text": [
                    {"text": {"content": comments}}
                ]
            }
        }
    }

    headers = {
        "Authorization": f"Bearer {NOTION_TOKEN}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(
            "https://api.notion.com/v1/pages",
            headers=headers,
            json=payload,
            timeout=20
        )

        if response.status_code != 200:
            print("Notion error:", response.text)
            return jsonify({"error": "Notion could not save your feedback. Check database properties and integration permissions."}), 502

        return jsonify({"message": "Feedback submitted successfully!"}), 201

    except requests.RequestException:
        return jsonify({"error": "Unable to connect to Notion."}), 502


if __name__ == "__main__":
    app.run(debug=True)
