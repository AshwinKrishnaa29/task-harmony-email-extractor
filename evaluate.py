import json

FIELDS = [
    "product_line",
    "origin_port_code",
    "origin_port_name",
    "destination_port_code",
    "destination_port_name",
    "incoterm",
    "cargo_weight_kg",
    "cargo_cbm",
    "is_dangerous",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def norm(v):
    if isinstance(v, str):
        return v.strip().lower()
    return v


def main():
    preds = load_json("output.json")
    gt = load_json("data/ground_truth.json")
    gt_map = {x["id"]: x for x in gt}

    total = 0
    correct = 0

    print("\n📊 Accuracy Report\n")

    for f in FIELDS:
        t = c = 0
        for p in preds:
            g = gt_map[p["id"]]
            t += 1
            if norm(p.get(f)) == norm(g.get(f)):
                c += 1
        total += t
        correct += c
        print(f"{f:25}: {(c/t)*100:.2f}%")

    print(f"\n🎯 Overall Accuracy: {(correct/total)*100:.2f}%\n")


if __name__ == "__main__":
    main()
