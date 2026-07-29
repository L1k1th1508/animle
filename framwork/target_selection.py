import random
repeat_rate=0.4
#this function returns the number of excluded characters
def get_exclusion_count(anime_id,all_characters):
    candidates=[c for c in all_characters if c["anime_source"]==anime_id]
    total=len(candidates)
    exclusion_count=int(total*repeat_rate)
    exclusion_count=min(exclusion_count,total-1)
    return exclusion_count
#this function returns  array of recent history of characters for a given anime_id
def load_recent_history(anime_id,history_store):
    if anime_id not in history_store:
        return []
    return history_store[anime_id]
#this function returns the eligible candidates for a given anime_id after applying exclusion criteria
def get_eligible_candidates(anime_id,all_characters,history_store):
    candidates=[c for c in all_characters if c["anime_source"]==anime_id]
    if  len(candidates)==0:
        raise ValueError(f"No candidates found for anime_id: {anime_id}")
    recent_history=load_recent_history(anime_id,history_store)
    exclusion_count=get_exclusion_count(anime_id,all_characters)
    trimmed_history=recent_history[-exclusion_count:]
    eligible_candidates=[c for c in candidates if c["id"] not in trimmed_history]
    if len(eligible_candidates)==0:
        raise ValueError(f"No eligible candidates found for anime_id: {anime_id} after applying exclusion criteria.")
    
    return eligible_candidates
#this function picks a daily target character for a given anime_id, updates the history_store, and returns the chosen character
def pick_daily_target(anime_id,all_characters,history_store):
    eligible_candidates=get_eligible_candidates(anime_id,all_characters,history_store)
    chosen_character=random.choice(eligible_candidates)
    full_history=load_recent_history(anime_id,history_store)
    full_history.append(chosen_character["id"])
    history_store[anime_id]=full_history
    return chosen_character


    

 
