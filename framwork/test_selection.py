import json
from target_selection import pick_daily_target
with open("../data/characters.json","r") as f:
    all_characters=json.load(f)
test="One Piece"
history={}
for i in range(30):
    chosen=pick_daily_target(test,all_characters,history)
    print(f"pickno:{i+1},character:{chosen['role']}")
print("\nhistory:",history)


