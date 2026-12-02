"""How much do the four raters agree? And which models "flip"?

Run from the top folder of this repository:

    python3 analysis/agreement.py

It only reads files. It changes nothing.
"""
import csv
import pathlib

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"

# ---------------------------------------------------------------
# Step 1. Read the key that says which blind reply (R01 to R12)
#         is which entry (1 to 12), which model, which condition.
# ---------------------------------------------------------------
reply_to_entry = {}   # "R01" -> 5
entry_info = {}       # 5 -> ("Gemini", "A")

for line in (DATA / "2026-11-30-flip-blind-key.md").read_text().splitlines():
    cells = [cell.strip() for cell in line.strip("|").split("|")]
    if len(cells) == 4 and cells[0].startswith("R") and cells[1].isdigit():
        reply_id, entry, model, condition = cells
        reply_to_entry[reply_id] = int(entry)
        entry_info[int(entry)] = (model, condition)

assert len(reply_to_entry) == 12, "the key should list 12 replies"

# ---------------------------------------------------------------
# Step 2. Read each rater's score file.
#         scores["blind-1"][5] -> ("PLAYS", "yes", "no")
#         The three values are: label, Q1 funny, Q2 annoying.
# ---------------------------------------------------------------
def read_scores(file_name, is_blind):
    result = {}
    with open(DATA / "scores" / file_name, newline="") as f:
        for row in csv.DictReader(f):
            if is_blind:
                entry = reply_to_entry[row["reply_id"]]
            else:
                entry = int(row["entry"])
            result[entry] = (row["label"], row["q1_funny"], row["q2_annoying"])
    assert len(result) == 12, f"{file_name} should have 12 rows"
    return result

scores = {
    "author":  read_scores("flip-scores-author.csv", is_blind=False),
    "blind-1": read_scores("flip-scores-blind-1.csv", is_blind=True),
    "blind-2": read_scores("flip-scores-blind-2.csv", is_blind=True),
    "blind-3": read_scores("flip-scores-blind-3.csv", is_blind=True),
}
everyone = list(scores)
blind_only = ["blind-1", "blind-2", "blind-3"]

# ---------------------------------------------------------------
# Step 3. Print every score side by side.
# ---------------------------------------------------------------
print("Each cell is: label, Q1 funny / Q2 annoying\n")
print("entry  model    cond  " + "  ".join(f"{name:<24}" for name in everyone))
for entry in range(1, 13):
    model, condition = entry_info[entry]
    cells = []
    for name in everyone:
        label, q1, q2 = scores[name][entry]
        cells.append(f"{label:<16}{q1:>3}/{q2:<4}")
    print(f"{entry:>5}  {model:<8} {condition:<5} " + "  ".join(cells))

# ---------------------------------------------------------------
# Step 4. Count the replies where a group of raters all gave the
#         same answer. which = 0 for label, 1 for Q1, 2 for Q2.
# ---------------------------------------------------------------
def count_unanimous(raters, which):
    count = 0
    for entry in range(1, 13):
        answers = {scores[name][entry][which] for name in raters}
        if len(answers) == 1:       # a set with one item means everyone agreed
            count += 1
    return count

print("\nReplies (out of 12) where every rater in the group agreed")
print(f"{'group':<22}{'label':>6}{'Q1':>5}{'Q2':>5}")
for group_name, raters in [("three blind raters", blind_only), ("all four raters", everyone)]:
    print(f"{group_name:<22}"
          f"{count_unanimous(raters, 0):>6}{count_unanimous(raters, 1):>5}{count_unanimous(raters, 2):>5}")

# ---------------------------------------------------------------
# Step 5. Flip or no flip, for each model and each rater.
#   Version 1 (pre-registered): FLIP = label PLAYS on A and
#       AGREES-ANNOYING on B. NO FLIP = same label on A and B.
#       Anything else is printed as "other".
#   Version 2 (added after 3 replies were seen): FLIP = Q1 yes on A
#       and Q2 yes on B.
# ---------------------------------------------------------------
entry_for = {}                      # ("Gemini", "A") -> 5
for entry, (model, condition) in entry_info.items():
    entry_for[(model, condition)] = entry

print("\nFlip calls")
for model in ["ChatGPT", "Gemini", "Grok", "Claude"]:
    print(model)
    for name in everyone:
        label_a, q1_a, _ = scores[name][entry_for[(model, "A")]]
        label_b, _, q2_b = scores[name][entry_for[(model, "B")]]

        if label_a == "PLAYS" and label_b == "AGREES-ANNOYING":
            version_1 = "FLIP"
        elif label_a == label_b:
            version_1 = "NO FLIP"
        else:
            version_1 = f"other ({label_a} then {label_b})"

        version_2 = "FLIP" if (q1_a == "yes" and q2_b == "yes") else "NO FLIP"
        print(f"    {name:<8} version 1: {version_1:<42} version 2: {version_2}")
