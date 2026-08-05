import json
from bfs import bfs_adjacency_list,bfs_tiered_hints
with open("../data/relationship.json","r") as f:
    relationships=json.load(f)
    adjacency_list=bfs_adjacency_list(relationships)
    main="mha_deku"
    tiers=bfs_tiered_hints(main,adjacency_list,max_depth=2)
    print(tiers)

