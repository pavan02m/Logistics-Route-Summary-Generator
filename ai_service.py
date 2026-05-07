import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────
# GOOGLE GEMINI CONFIG
# ─────────────────────────────────────────
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "AIzaSyBvN2nx9R_lhDESEgZ1SlQNhsJXuT7fOSc")
MODEL_NAME     = "gemini-2.5-flash-lite"

genai.configure(api_key=GOOGLE_API_KEY)

# Generation config
generation_config = genai.GenerationConfig(
    temperature     = 0.4,
    max_output_tokens = 1024,
)

# ─────────────────────────────────────────
# GENERATE SHIPMENT SUMMARY
# ─────────────────────────────────────────
def generate_summary(prompt):
    try:
        model    = genai.GenerativeModel(
            model_name        = MODEL_NAME,
            generation_config = generation_config,
            system_instruction = (
                "You are an intelligent logistics assistant. "
                "You generate clear, friendly, and accurate "
                "shipment tracking summaries for customers."
            )
        )
        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        return f"Error generating summary: {str(e)}"


# ─────────────────────────────────────────
# GENERATE CHATBOT RESPONSE
# ─────────────────────────────────────────
def generate_chat_response(shipment, logs, chat_history, user_message):
    try:
        # Build shipment context for system instruction
        timeline = ""
        for i, log in enumerate(logs, 1):
            line = f"{i}. {log['location']} | {log['status']} | {log['timestamp']}"
            if log.get('delay_hours') and int(log['delay_hours']) > 0:
                line += f" | Delayed {log['delay_hours']}hrs — {log['delay_reason']}"
            timeline += line + "\n"

        system_instruction = f"""You are an intelligent logistics assistant chatbot.
You have full access to the shipment details below.
Answer questions clearly and helpfully based on this data.
If asked something outside this shipment, politely redirect.
If user asks in any language (Hindi, Marathi, Telugu etc.) respond in the same language.

Shipment Details:
-----------------
Tracking Number  : {shipment['tracking_number']}
Origin           : {shipment['origin']}
Destination      : {shipment['destination']}
Carrier          : {shipment['carrier_name']} ({shipment['carrier_type']} - {shipment['service_level']})
Current Status   : {shipment['current_status']}
Current Location : {shipment['current_location']}
Is Delayed       : {'Yes' if shipment['is_delayed'] else 'No'}
Delay Hours      : {shipment.get('total_delay_hours', 0)}
Delay Reason     : {shipment.get('delay_reason') or 'None'}
Delay Location   : {shipment.get('delay_location') or 'None'}
Expected Delivery: {shipment['current_expected_delivery']}
Original ETA     : {shipment['original_expected_delivery']}

Route Timeline:
---------------
{timeline}"""

        model = genai.GenerativeModel(
            model_name         = MODEL_NAME,
            generation_config  = genai.GenerationConfig(
                temperature       = 0.5,
                max_output_tokens = 512,
            ),
            system_instruction = system_instruction
        )

        # Build conversation history for Gemini
        gemini_history = []
        for chat in chat_history:
            role = "user" if chat["role"] == "user" else "model"
            gemini_history.append({
                "role"  : role,
                "parts" : [chat["message"]]
            })

        # Start chat with history
        chat_session = model.start_chat(history=gemini_history)
        response     = chat_session.send_message(user_message)
        return response.text.strip()

    except Exception as e:
        return f"Error generating response: {str(e)}"


# ─────────────────────────────────────────
# GENERATE EXCEPTION ALERT
# ─────────────────────────────────────────
def generate_exception_alert(shipment):
    try:
        alert_prompt = f"""
Based on the shipment details below, generate a short 2-line 
exception alert message for the operations team.
Be direct and actionable.

Shipment ID      : {shipment['shipment_id']}
Tracking Number  : {shipment['tracking_number']}
Current Status   : {shipment['current_status']}
Is Delayed       : {'Yes' if shipment['is_delayed'] else 'No'}
Delay Hours      : {shipment['total_delay_hours']}
Delay Reason     : {shipment['delay_reason']}
Delay Location   : {shipment['delay_location']}
Current Location : {shipment['current_location']}

Generate exception alert:
"""
        model = genai.GenerativeModel(
            model_name         = MODEL_NAME,
            generation_config  = genai.GenerationConfig(
                temperature       = 0.3,
                max_output_tokens = 200,
            ),
            system_instruction = "You are a logistics exception alert system. Be direct and concise."
        )
        response = model.generate_content(alert_prompt)
        return response.text.strip()

    except Exception as e:
        return f"Error generating alert: {str(e)}"


# ─────────────────────────────────────────
# TEST CONNECTION
# ─────────────────────────────────────────
if __name__ == "__main__":
    result = generate_summary("Say: Gemini connection successful!")
    print(result)