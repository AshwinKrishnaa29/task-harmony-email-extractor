import json
import os
import time

from dotenv import load_dotenv
from groq import Groq
from tqdm import tqdm

from schemas import Extraction
from prompts import BASE_PROMPT

# --------------------------------------------------
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# --------------------------------------------------
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_port_tokens(port_data):
    ports = []
    for p in port_data:
        name = p["name"].lower()
        code = p["code"]

        tokens = [name, name.replace("port", "").replace("icd", "").strip()]

        if "chennai" in name:
            tokens += ["chennai", "maa"]
        if "nhava sheva" in name:
            tokens += ["nhava", "mumbai"]
        if "hong kong" in name:
            tokens += ["hong kong", "hongkong"]

        ports.append({"tokens": tokens, "code": code, "name": p["name"]})
    return ports


def extract_ports_with_order(text, ports):
    found = []
    for p in ports:
        for t in p["tokens"]:
            if t and t in text:
                found.append((text.index(t), p))
                break
    found.sort(key=lambda x: x[0])
    return found


def call_llm(subject, body):
    prompt = BASE_PROMPT.format(subject=subject, body=body)
    r = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": "Return only valid JSON"},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    try:
        return json.loads(r.choices[0].message.content)
    except Exception:
        return {}


def detect_dangerous(text):
    t = text.lower()
    if "non-dg" in t or "non hazardous" in t:
        return False
    return any(x in t for x in ["dg", "dangerous", "hazardous", "imdg", "un "])


# --------------------------------------------------
def main():
    emails = load_json("data/emails_input.json")
    ports_ref = load_json("data/port_codes_reference.json")
    ports = build_port_tokens(ports_ref)

    results = []

    for email in tqdm(emails):
        subject = email.get("subject", "")
        body = email.get("body", "")
        text = f"{subject} {body}".lower()

        found_ports = extract_ports_with_order(text, ports)

        origin = found_ports[0][1] if len(found_ports) >= 1 else None
        destination = found_ports[1][1] if len(found_ports) >= 2 else None

        origin_code = origin["code"] if origin else None
        origin_name = origin["name"] if origin else None
        dest_code = destination["code"] if destination else None
        dest_name = destination["name"] if destination else None

        # PRODUCT LINE (NOW CORRECT)
        product_line = None
        if origin_code and origin_code.startswith("IN"):
            product_line = "pl_sea_export_lcl"
        elif dest_code and dest_code.startswith("IN"):
            product_line = "pl_sea_import_lcl"

        llm_data = call_llm(subject, body)

        results.append(
            Extraction(
                id=email["id"],
                product_line=product_line,
                origin_port_code=origin_code,
                origin_port_name=origin_name,
                destination_port_code=dest_code,
                destination_port_name=dest_name,
                incoterm=llm_data.get("incoterm", "FOB"),
                cargo_weight_kg=llm_data.get("cargo_weight_kg"),
                cargo_cbm=llm_data.get("cargo_cbm"),
                is_dangerous=detect_dangerous(text),
            ).model_dump()
        )

        time.sleep(1)

    with open("output.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
