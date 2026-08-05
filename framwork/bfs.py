from collections import deque
def bfs_adjacency_list(relationships):
    dic={}
    for i in relationships:
        a=i["character_a"]
        b=i["character_b"]
        if a not in dic:
            dic[a]=[]
        dic[a].append(b)
        if b not in dic:
            dic[b]=[]
        dic[b].append(a)
    return dic
def bfs_tiered_hints(target_id,dic,max_depth=2):
    if target_id not in dic:
        raise ValueError(f"Target id {target_id} not found in the adjacency list.")
    tiers={}
    for i in range(max_depth):
        tiers[i+1]=[]
    visited=set([target_id])
    queue=deque((neighbor,1) for neighbor in dic[target_id])
    while queue:
        current_id,distance=queue.popleft()
        if distance>max_depth:
            continue
        if current_id in visited:
            continue
        visited.add(current_id)
        tiers[distance].append(current_id)
        for neighbor in dic.get(current_id,[]):
            if neighbor not in visited:
                queue.append((neighbor,distance+1))
    return tiers

    
