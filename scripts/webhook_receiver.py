#!/usr/bin/env python3
"""
Ko-fi Webhook Receiver

A minimal Flask server to receive Ko-fi donation webhooks.
Run with: python webhook_receiver.py

Environment variables:
  KOFI_VERIFICATION_TOKEN - Your Ko-fi webhook verification token
  WEBHOOK_PORT - Port to listen on (default: 5000)
"""

import json
import os
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

VERIFICATION_TOKEN = os.environ.get("KOFI_VERIFICATION_TOKEN", "")
DONATIONS_FILE = "donations.jsonl"


def log_donation(data: dict) -> None:
    """Append donation to JSONL file."""
    with open(DONATIONS_FILE, "a") as f:
        f.write(json.dumps(data) + "\n")


def format_donation(data: dict) -> str:
    """Format donation for display."""
    return (
        f"☕ New {data.get('type', 'Donation')}!\n"
        f"   From: {data.get('from_name', 'Anonymous')}\n"
        f"   Amount: {data.get('currency', 'USD')} {data.get('amount', '?')}\n"
        f"   Message: {data.get('message', '(no message)')}\n"
        f"   Time: {data.get('timestamp', 'unknown')}"
    )


@app.route("/webhook", methods=["POST"])
def webhook():
    """Handle Ko-fi webhook POST requests."""
    try:
        # Ko-fi sends data as form-urlencoded with 'data' field containing JSON
        raw_data = request.form.get("data")
        if not raw_data:
            return jsonify({"error": "No data field"}), 400

        data = json.loads(raw_data)

        # Verify token if configured
        if VERIFICATION_TOKEN:
            if data.get("verification_token") != VERIFICATION_TOKEN:
                return jsonify({"error": "Invalid token"}), 403

        # Log the donation
        log_donation(data)
        print(format_donation(data))

        # Return success
        return jsonify({"status": "ok"}), 200

    except json.JSONDecodeError:
        return jsonify({"error": "Invalid JSON"}), 400
    except Exception as e:
        print(f"Webhook error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})


@app.route("/donations", methods=["GET"])
def list_donations():
    """List recent donations from log file."""
    try:
        donations = []
        if os.path.exists(DONATIONS_FILE):
            with open(DONATIONS_FILE, "r") as f:
                for line in f:
                    if line.strip():
                        donations.append(json.loads(line))
        # Return last 50 donations, newest first
        return jsonify(donations[-50:][::-1])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("WEBHOOK_PORT", 5000))
    print(f"Ko-fi Webhook Receiver starting on port {port}")
    print(f"Webhook URL: http://your-domain:{port}/webhook")
    print(f"Verification token: {'configured' if VERIFICATION_TOKEN else 'NOT SET'}")
    app.run(host="0.0.0.0", port=port, debug=False)
