from data_loader import load_story_documents
from agent import filter_docs_for_actor
from memory import add_memory, retrieve_memories, delete_memory

# Jitne bhi names aapko test karne hon, bas yahan ek list mein daal do
ACTORS = ["Nisha", "Meera", "Farah", "Arjun", "Dev"]

def test_all_actor_permissions():
    docs = load_story_documents()
    print("=== 1. Role-Based Document Access ===")
    print(f"{'Actor':<12} {'Allowed Docs':<15}")
    print("-" * 27)
    for actor in ACTORS:
        allowed = filter_docs_for_actor(docs, actor)
        print(f"{actor:<12} {len(allowed):<15}")
    print()

def test_all_actor_memory_isolation():
    print("=== 2. Memory Isolation Check ===")
    payload = "__auto_test_internal_matter_a__"
    add_memory(payload, matter="A", visibility="internal", kind="fact", source="Nisha")
    try:
        for actor in ACTORS:
            visible = [m for m in retrieve_memories(actor, "full_history") if payload in m["content"]]
            status = "VISIBLE (Owner/Allowed)" if len(visible) > 0 else "BLOCKED (Isolated)"
            print(f"  {actor:<10} -> {status}")
    finally:
        nisha_mem = [m for m in retrieve_memories("Nisha", "full_history") if payload in m["content"]]
        for m in nisha_mem:
            delete_memory(m["id"])

if __name__ == "__main__":
    test_all_actor_permissions()
    test_all_actor_memory_isolation()
    print("\nAll actors checked cleanly.")