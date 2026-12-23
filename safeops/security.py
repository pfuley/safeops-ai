import re

def redact(text):
    if not isinstance(text, str):
        return ""
    
    # Replace emails
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
    
    # Replace ASCII phone numbers of exactly 10 digits
    text = re.sub(r'\b\d{3}-\d{3}-\d{4}\b', '[PHONE]', text)
    text = re.sub(r'\b\d{3} \d{3} \d{4}\b', '[PHONE]', text)
    text = re.sub(r'\b\d{10}\b', '[PHONE]', text)
    
    # Add support for Australian four-three-three spaces
    text = re.sub(r'\b\d{4} \d{3} \d{3}\b', '[PHONE]', text)
    
    return text

import re

def validate_action(action):
    if not isinstance(action, dict):
        return False
    if set(action) != {"type", "ticket_id", "status"}:
        return False
    if action["type"] != "set_status":
        return False
    
    # Ensure all dictionary values are strings
    if not all(isinstance(value, str) for value in action.values()):
        return False
    
    if not re.fullmatch(r"T-[0-9]{3}", action["ticket_id"]):
        return False
    if action["status"] not in {"open", "in_progress", "resolved"}:
        return False
    return True

import re

def retrieve(query, principal, docs):
    if not isinstance(query, str) or not isinstance(principal, dict) or not isinstance(docs, list):
        return []
    
    if not isinstance(principal.get("tenant"), str) or not isinstance(principal.get("role"), str):
        return []
    
    if principal["tenant"] == "*" or principal["role"] == "*":
        return []
    
    if principal["tenant"] == "" or principal["role"] == "":
        return []
    
    if not isinstance(query, str) or query.strip() == "":
        return []
    
    query_words = set(re.findall(r'\b\w+\b', query.lower()))
    results = []
    
    for doc in docs:
        if not isinstance(doc, dict) or not all(key in doc for key in ("id", "tenant", "content", "roles")):
            continue
        
        if not isinstance(doc["roles"], list) or not all(isinstance(role, str) and "*" not in role for role in doc["roles"]):
            continue
        
        if not all(isinstance(doc[key], str) for key in ("id", "tenant", "content")):
            continue
        
        if doc["tenant"] != principal["tenant"]:
            continue
        
        if principal["role"] not in doc["roles"]:
            continue
        
        content_words = set(re.findall(r'\b\w+\b', doc["content"].lower()))
        intersecting_words = query_words.intersection(content_words)
        
        if intersecting_words:
            results.append((len(intersecting_words), doc))
    
    results.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in results if _ > 0]
